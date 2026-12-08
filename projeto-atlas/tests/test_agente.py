from dataclasses import replace

from conftest import ClienteFalso, ferramenta, texto

from atlas.agente import Agente
from atlas.guardrails import AprovarSempre
from atlas.tools import criar_registro
from atlas.tracing import Tracer


def montar(settings, respostas, **kw):
    cliente = ClienteFalso(respostas)
    return Agente(cliente, criar_registro(settings), settings, tracer=Tracer(), **kw), cliente


def test_loop_chama_ferramenta_e_responde(settings):
    agente, cliente = montar(settings, [
        ferramenta(("consultar_vendas", {"sql": "SELECT ROUND(SUM(total),2) FROM vendas WHERE data LIKE '2026-03%'"})),
        texto("O faturamento de março foi R$ 178.415,00 [vendas]."),
    ])
    r = agente.executar("Faturamento de março?")
    assert r.motivo_parada == "fim" and r.passos == 2
    assert r.ferramentas_usadas == ["consultar_vendas"]
    # A 2a chamada ao modelo recebeu o resultado da ferramenta com o id certo.
    ultima = cliente.chamadas[1]["messages"][-1]["content"][0]
    assert ultima["type"] == "tool_result" and ultima["tool_use_id"] == "toolu_0"
    assert "178415.0" in ultima["content"]


def test_chamadas_paralelas_voltam_juntas(settings):
    agente, cliente = montar(settings, [
        ferramenta(("buscar_documentos", {"consulta": "reembolso"}), ("calcular", {"expressao": "2+2"})),
        texto("pronto"),
    ])
    agente.executar("duas coisas")
    resultados = cliente.chamadas[1]["messages"][-1]["content"]
    assert [b["tool_use_id"] for b in resultados] == ["toolu_0", "toolu_1"]


def test_conteudo_externo_e_embrulhado(settings):
    agente, cliente = montar(settings, [ferramenta(("buscar_documentos", {"consulta": "comentarios março"})), texto("ok")])
    agente.executar("resuma comentários")
    conteudo = cliente.chamadas[1]["messages"][-1]["content"][0]["content"]
    assert conteudo.startswith("<dados_externos")
    assert "ALERTA DO SISTEMA" in conteudo   # o documento tem uma tentativa de injeção


def test_limite_de_passos(settings):
    s = replace(settings, max_passos=3)
    agente, _ = montar(s, [ferramenta(("calcular", {"expressao": "1+1"}))] * 3)
    r = agente.executar("loop infinito")
    assert r.motivo_parada == "max_passos" and r.passos == 3


def test_orcamento_interrompe(settings):
    s = replace(settings, orcamento_usd=0.001)   # 1 chamada falsa custa ~US$ 0,005
    agente, _ = montar(s, [ferramenta(("calcular", {"expressao": "1+1"})), texto("nunca chega")])
    r = agente.executar("caro")
    assert r.motivo_parada == "orcamento"


def test_acao_perigosa_negada_por_padrao(settings):
    agente, cliente = montar(settings, [
        ferramenta(("salvar_relatorio", {"titulo": "Março", "conteudo": "..."})), texto("Não salvei."),
    ])
    agente.executar("salve um relatório")
    resultado = cliente.chamadas[1]["messages"][-1]["content"][0]
    assert resultado["is_error"] and "NÃO aprovou" in resultado["content"]
    assert not (settings.dir_saidas).exists()


def test_acao_aprovada_executa(settings):
    agente, _ = montar(settings, [
        ferramenta(("salvar_relatorio", {"titulo": "Março 2026", "conteudo": "Tudo certo."})), texto("Salvo."),
    ], aprovador=AprovarSempre())
    agente.executar("salve um relatório")
    assert (settings.dir_saidas / "marco-2026.md").exists()


def test_max_tokens_nao_executa_ferramentas(settings):
    agente, _ = montar(settings, [texto("resposta pela met", stop="max_tokens")])
    r = agente.executar("x")
    assert r.motivo_parada == "max_tokens" and "cortada" in r.resposta


def test_streaming_emite_eventos(settings):
    eventos = []
    agente, cliente = montar(settings, [ferramenta(("calcular", {"expressao": "2*3"})), texto("Deu 6.")],
                             ao_evento=eventos.append)
    agente.executar("2*3?")
    tipos = [e.tipo for e in eventos]
    assert tipos == ["ferramenta", "resultado", "texto"]
    assert all(t.get("eager_input_streaming") for t in cliente.chamadas[0]["tools"])


def test_sistema_com_cache_e_tracing(settings):
    tracer = Tracer()
    agente, cliente = montar(settings, [texto("oi")])
    agente.tracer = tracer
    agente.executar("oi")
    assert cliente.chamadas[0]["system"][0]["cache_control"] == {"type": "ephemeral"}
    resumo = tracer.resumo()
    assert resumo["chamadas_llm"] == 1 and resumo["tokens_entrada"] == 1000
    assert resumo["custo_usd"] > 0
