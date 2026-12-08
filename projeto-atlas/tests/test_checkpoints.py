import threading

import pytest
from conftest import ClienteFalso, ferramenta, texto

from atlas.agente import Agente
from atlas.aprovacoes import FilaDeAprovacoes, perguntar_com_aprovacao
from atlas.checkpoints import Checkpoints, ConflitoDeEstado, SessaoDuravel, linha_do_tempo, reexecutar
from atlas.tools import criar_registro
from atlas.tracing import Tracer


def agente_com(settings, respostas):
    cliente = ClienteFalso(respostas)
    return Agente(cliente, criar_registro(settings), settings, tracer=Tracer()), cliente


def test_conversa_sobrevive_a_um_reinicio(settings, tmp_path):
    banco = tmp_path / "estado.db"
    agente, _ = agente_com(settings, [ferramenta(("calcular", {"expressao": "2+2"})), texto("Deu 4.")])
    SessaoDuravel(agente, Checkpoints(banco), "ana/1").perguntar("Quanto é 2+2?")

    # "Reinício": outro agente, outro objeto Checkpoints, o mesmo arquivo.
    agente2, cliente2 = agente_com(settings, [texto("Eu disse 4.")])
    r = SessaoDuravel(agente2, Checkpoints(banco), "ana/1").perguntar("O que você respondeu?")

    enviado = cliente2.chamadas[0]["messages"]
    assert enviado[0] == {"role": "user", "content": "Quanto é 2+2?"}       # o histórico voltou do banco
    assert enviado[1]["content"][0]["type"] == "tool_use"                   # blocos do SDK viraram dicts
    assert r.resposta == "Eu disse 4." and len(Checkpoints(banco).listar("ana/1")) == 2


def test_cada_usuario_tem_o_proprio_estado(settings, tmp_path):
    cps = Checkpoints(tmp_path / "estado.db")
    respostas = {"ana/1": "Oi, Ana.", "bia/1": "Oi, Bia."}
    erros = []

    def conversar(conversa_id):
        try:
            agente, _ = agente_com(settings, [texto(respostas[conversa_id])])
            SessaoDuravel(agente, cps, conversa_id).perguntar(f"sou {conversa_id}")
        except Exception as e:  # noqa: BLE001
            erros.append(e)

    threads = [threading.Thread(target=conversar, args=(c,)) for c in respostas]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not erros
    for conversa_id, resposta in respostas.items():
        [cp] = cps.listar(conversa_id)
        assert cp.pergunta == f"sou {conversa_id}" and cp.mensagens[-1]["content"][0]["text"] == resposta


def test_dois_processos_nao_gravam_o_mesmo_checkpoint(tmp_path):
    cps = Checkpoints(tmp_path / "estado.db")
    cps.salvar("ana/1", 1, [{"role": "user", "content": "oi"}])
    with pytest.raises(ConflitoDeEstado):
        cps.salvar("ana/1", 1, [{"role": "user", "content": "outra"}])


def test_viagem_no_tempo_reexecuta_com_o_estado_antigo(settings, tmp_path):
    cps = Checkpoints(tmp_path / "estado.db")
    agente, _ = agente_com(settings, [
        texto("Anotado: loja Centro."),
        ferramenta(("calcular", {"expressao": "10/0"})), texto("Não consegui calcular."),
    ])
    sessao = SessaoDuravel(agente, cps, "ana/1")
    sessao.perguntar("Vamos falar da loja Centro.")
    sessao.perguntar("Divida 10 por 0.")
    assert any("[ERRO]" in linha for linha in linha_do_tempo(cps.carregar("ana/1").mensagens))

    # Volta ao estado de antes do turno 2 e roda de novo, com outro roteiro de respostas.
    agente_novo, cliente_novo = agente_com(settings, [texto("Divisão por zero não existe.")])
    r = reexecutar(agente_novo, cps, "ana/1", numero=2)

    assert r.resposta == "Divisão por zero não existe."
    assert [m["content"] for m in cliente_novo.chamadas[0]["messages"] if m["role"] == "user"] == [
        "Vamos falar da loja Centro.", "Divida 10 por 0."]
    assert len(cps.listar("ana/1")) == 2            # reexecutar não grava nada

    assert cps.bifurcar("ana/1", 1, "ana/1-teste") == 1
    assert cps.carregar("ana/1-teste").pergunta == "Vamos falar da loja Centro."


def test_aprovacao_pausa_e_retoma(settings, tmp_path):
    cps, fila = Checkpoints(tmp_path / "estado.db"), FilaDeAprovacoes(tmp_path / "estado.db")
    pedido_do_modelo = ferramenta(("salvar_relatorio", {"titulo": "Março 2026", "conteudo": "Tudo certo."}))

    agente, _ = agente_com(settings, [pedido_do_modelo])
    r = perguntar_com_aprovacao(SessaoDuravel(agente, cps, "ana/1"), fila, "Salve o relatório de março.")
    assert r.motivo_parada == "aguardando_aprovacao"
    assert cps.listar("ana/1") == [] and not settings.dir_saidas.exists()   # nada gravado, nada executado

    [pedido] = fila.pendentes("ana/1")
    assert pedido.argumentos["titulo"] == "Março 2026"
    fila.decidir("ana/1", pedido.chave, aprovado=True, por="marina")

    # Horas depois, talvez em outro servidor: a mesma pergunta roda de novo.
    agente2, _ = agente_com(settings, [pedido_do_modelo, texto("Relatório salvo.")])
    r = perguntar_com_aprovacao(SessaoDuravel(agente2, cps, "ana/1"), fila, pedido.pergunta)
    assert r.motivo_parada == "fim" and (settings.dir_saidas / "marco-2026.md").exists()
    assert fila.pendentes() == [] and len(cps.listar("ana/1")) == 1


def test_aprovacao_negada_volta_para_o_modelo(settings, tmp_path):
    cps, fila = Checkpoints(tmp_path / "estado.db"), FilaDeAprovacoes(tmp_path / "estado.db")
    pedido_do_modelo = ferramenta(("salvar_relatorio", {"titulo": "X", "conteudo": "y"}))
    agente, _ = agente_com(settings, [pedido_do_modelo])
    perguntar_com_aprovacao(SessaoDuravel(agente, cps, "ana/1"), fila, "Salve.")
    [pedido] = fila.pendentes()
    fila.decidir("ana/1", pedido.chave, aprovado=False, por="marina")
    with pytest.raises(LookupError):
        fila.decidir("ana/1", pedido.chave, aprovado=True, por="outra pessoa")   # decisão tomada não muda

    agente2, cliente2 = agente_com(settings, [pedido_do_modelo, texto("Não salvei.")])
    r = perguntar_com_aprovacao(SessaoDuravel(agente2, cps, "ana/1"), fila, "Salve.")
    resultado = cliente2.chamadas[1]["messages"][-1]["content"][0]
    assert r.resposta == "Não salvei." and resultado["is_error"] and "NÃO aprovou" in resultado["content"]
