import json
import threading

from conftest import ClienteFalso, texto
from fastapi.testclient import TestClient

from atlas.agente import Agente
from atlas.api import criar_app
from atlas.tools import criar_registro
from atlas.tracing import Tracer
from atlas.equipe import Plano, pesquisar_em_equipe
from atlas.workflows import Revisao, Rota, refinar_relatorio, rotear


def test_api_chat_e_stream(settings):
    def fabrica(aprovador=None):
        return Agente(ClienteFalso([texto("Olá! Sou o Atlas.")]), criar_registro(settings), settings,
                      aprovador=aprovador, tracer=Tracer())

    api = TestClient(criar_app(fabrica))
    assert api.get("/saude").json() == {"status": "ok"}
    r = api.post("/chat", json={"mensagem": "oi"}).json()
    assert r["resposta"] == "Olá! Sou o Atlas." and r["motivo_parada"] == "fim"

    with api.stream("POST", "/chat/stream", json={"mensagem": "oi"}) as resp:
        eventos = [json.loads(linha[6:]) for linha in resp.iter_lines() if linha.startswith("data: ")]
    assert eventos[0]["tipo"] == "texto" and eventos[-1]["tipo"] == "fim"


def test_api_valida_entrada(settings):
    api = TestClient(criar_app(lambda aprovador=None: None))
    assert api.post("/chat", json={"mensagem": ""}).status_code == 422


def test_roteador(settings):
    cliente = ClienteFalso([], parseados=[Rota(categoria="conversa", motivo="cumprimento")])
    assert rotear(cliente, settings, "bom dia!").categoria == "conversa"
    assert cliente.chamadas[0]["model"] == settings.modelo_rapido


def test_reflexao_revisa_ate_aprovar(settings):
    cliente = ClienteFalso(
        [texto("Relatório v2 com fonte [vendas].")],
        parseados=[Revisao(aprovado=False, problemas=["número sem fonte"]), Revisao(aprovado=True)],
    )
    final, historico = refinar_relatorio(cliente, settings, "faturamento?", "Relatório v1")
    assert final == "Relatório v2 com fonte [vendas]."
    assert [h.aprovado for h in historico] == [False, True]


def test_api_revisar_passa_pelo_critico(settings):
    cliente = ClienteFalso([texto("Março: R$ 178 mil."), texto("Março: R$ 178.415,00 [vendas].")],
                           parseados=[Revisao(aprovado=False, problemas=["número sem fonte"]), Revisao(aprovado=True)])

    def fabrica(aprovador=None):
        return Agente(cliente, criar_registro(settings), settings, aprovador=aprovador, tracer=Tracer())

    r = TestClient(criar_app(fabrica)).post("/chat", json={"mensagem": "março?", "revisar": True}).json()
    assert r["resposta"] == "Março: R$ 178.415,00 [vendas]."
    assert r["custo_usd"] > 0.006   # agente + revisor (Opus) entram no custo


def test_equipe_soma_todos_os_custos(settings):
    # 2 trabalhadores + sintetizador. O plano vem do parse falso, que não tem usage.
    cliente = ClienteFalso([texto("achado 1"), texto("achado 2"), texto("Resposta final.")],
                           parseados=[Plano(subperguntas=["vendas?", "metas?"])])
    tracer = Tracer()
    r = pesquisar_em_equipe(cliente, criar_registro(settings), settings, "compare", tracer)
    sintetizador = (1000 * 4.00 + 100 * 20.00) / 1e6      # 1000 tokens de entrada, 100 de saída, Opus
    trabalhadores = sum(p.custo_usd for p in r.parciais)
    assert r.resposta == "Resposta final."
    assert trabalhadores > 0
    assert abs(r.custo_usd - (trabalhadores + sintetizador)) < 1e-9
    # Os trabalhadores usam tracers próprios: o trace da equipe só tem planejador e sintetizador.
    assert [s.nome for s in tracer.spans] == ["planejador", "sintetizador"]


def test_api_continua_a_sessao_e_recusa_id_desconhecido(settings):
    cliente = ClienteFalso([texto("Oi!"), texto("De novo.")])

    def fabrica(aprovador=None):
        return Agente(cliente, criar_registro(settings), settings, aprovador=aprovador, tracer=Tracer())

    api = TestClient(criar_app(fabrica))
    sid = api.post("/chat", json={"mensagem": "oi"}).json()["sessao_id"]
    assert api.post("/chat", json={"mensagem": "de novo", "sessao_id": sid}).json()["resposta"] == "De novo."
    assert api.post("/chat", json={"mensagem": "oi", "sessao_id": "admin"}).status_code == 404   # só o servidor cria ids


def test_api_uma_pergunta_por_vez_em_cada_sessao(settings):
    entrou, liberar = threading.Event(), threading.Event()

    class ClienteLento(ClienteFalso):
        def create(self, **params):
            if self.chamadas:                 # a segunda pergunta da sessão fica presa até o teste liberar
                entrou.set()
                liberar.wait(timeout=5)
            return super().create(**params)

    cliente = ClienteLento([texto("Oi!"), texto("Resposta lenta.")])

    def fabrica(aprovador=None):
        return Agente(cliente, criar_registro(settings), settings, aprovador=aprovador, tracer=Tracer())

    api = TestClient(criar_app(fabrica))
    sid = api.post("/chat", json={"mensagem": "oi"}).json()["sessao_id"]
    respostas = []
    lenta = threading.Thread(target=lambda: respostas.append(api.post("/chat", json={"mensagem": "demora", "sessao_id": sid})))
    lenta.start()
    assert entrou.wait(timeout=5)
    assert api.post("/chat", json={"mensagem": "e agora?", "sessao_id": sid}).status_code == 409
    liberar.set()
    lenta.join(timeout=5)
    assert respostas[0].json()["resposta"] == "Resposta lenta."


def test_reflexao_critica_tambem_a_ultima_versao(settings):
    reprovado = Revisao(aprovado=False, problemas=["número sem fonte"])
    cliente = ClienteFalso([texto("v2"), texto("v3")], parseados=[reprovado, reprovado, reprovado])
    final, historico = refinar_relatorio(cliente, settings, "faturamento?", "v1", max_rodadas=2)
    assert final == "v3"
    assert len(historico) == 3                # v1, v2 e v3 passaram pelo crítico
    assert "<rascunho>v3</rascunho>" in cliente.chamadas[-1]["messages"][0]["content"]


def test_equipe_aceita_subpergunta_com_apostrofo(settings):
    cliente = ClienteFalso([texto("achado 1"), texto("Resposta final.")],
                           parseados=[Plano(subperguntas=["Qual o café d'Aurora?"])])
    pesquisar_em_equipe(cliente, criar_registro(settings), settings, "café", Tracer())
    prompt = cliente.chamadas[-1]["messages"][0]["content"]
    assert "<achado subpergunta=\"Qual o café d'Aurora?\">" in prompt
