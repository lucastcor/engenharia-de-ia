from conftest import ClienteFalso, ferramenta, texto

from atlas import painel
from atlas.agente import Agente
from atlas.tools import criar_registro
from atlas.tracing import Tracer


def span(trace, tipo, nome, ms, dia="2026-12-01", **extra):
    return {"quando": f"{dia}T10:00:00", "trace_id": trace, "tipo": tipo, "nome": nome, "duracao_ms": ms, **extra}


REGISTROS = [
    span("t1", "llm", "claude-opus-5-5", 2000, passo=1, custo_usd=0.03, versao_prompt="1.3", tokens_entrada=1000, cache_lido=3000),
    span("t1", "ferramenta", "consultar_vendas", 90, erro=False),
    span("t1", "llm", "claude-opus-5-5", 3000, passo=2, custo_usd=0.04, versao_prompt="1.3", tokens_entrada=1000),
    span("t1", "execucao", "agente", 5200, pergunta="faturamento de março?"),
    span("t2", "llm", "claude-opus-5-5", 9000, dia="2026-12-02", passo=1, custo_usd=0.20, versao_prompt="1.4"),
    span("t2", "ferramenta", "ler_documento", 15, dia="2026-12-02", erro=True),
    span("t2", "execucao", "agente", 31000, dia="2026-12-02", pergunta="resuma tudo"),
    span("t2", "llm", "critico", 800, dia="2026-12-02", custo_usd=0.01),   # entra no custo, não nos passos
    span("t3", "llm", "roteador", 300, custo_usd=0.0001),      # só o roteador: não é uma execução do agente
]


def test_metricas_agrupam_por_execucao_dia_e_versao():
    m = painel.metricas(REGISTROS)
    assert m["geral"]["execucoes"] == 2 and m["geral"]["custo_usd"] == 0.28
    assert m["geral"]["p50_s"] == 5.2 and m["geral"]["p95_s"] == 31.0
    assert m["geral"]["erro_ferramentas"] == 0.5 and m["geral"]["uso_cache"] == 0.6
    assert list(m["por_dia"]) == ["2026-12-01", "2026-12-02"]
    assert m["por_versao_prompt"]["1.4"]["custo_medio_usd"] == 0.21
    assert m["geral"]["passos_medio"] == 1.5                   # (2 + 1) / 2: o crítico não conta
    assert m["por_ferramenta"]["ler_documento"] == {"chamadas": 1, "erros": 1, "p95_ms": 15}
    assert m["mais_lentas"][0]["trace_id"] == "t2"


def test_alertas_apontam_as_metas_quebradas():
    avisos = painel.alertas(painel.metricas(REGISTROS))
    assert len(avisos) == 3 and avisos[0].startswith("Latência p95 em 31.0 s")
    assert painel.alertas(painel.metricas([])) == []


def test_painel_le_os_traces_de_verdade(settings, tmp_path):
    cliente = ClienteFalso([ferramenta(("calcular", {"expressao": "2+2"})), texto("Deu 4.")])
    agente = Agente(cliente, criar_registro(settings), settings, tracer=Tracer(settings.dir_traces))
    agente.executar("Quanto é 2+2?")
    (settings.dir_traces / "quebrado.jsonl").write_text('{"trace_id": "x", "tipo"', encoding="utf-8")

    m = painel.metricas(painel.ler_registros(settings.dir_traces))
    assert m["geral"]["execucoes"] == 1 and m["geral"]["passos_medio"] == 2
    assert m["por_ferramenta"]["calcular"]["chamadas"] == 1

    pagina = painel.gerar_html(m, ["<b>teste</b>"])
    assert "Painel do Atlas" in pagina and "&lt;b&gt;teste&lt;/b&gt;" in pagina   # texto de fora é escapado
