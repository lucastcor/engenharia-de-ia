import threading
import time

import pytest
from conftest import ClienteFalso, ferramenta, texto

from atlas import memoria
from atlas.agente import Agente
from atlas.contexto import Sessao, estimar_tokens
from atlas.memoria import MemoriaLongoPrazo
from atlas.tools import criar_registro
from atlas.tracing import Tracer


def test_memoria_salva_busca_e_nao_duplica(tmp_path):
    m = MemoriaLongoPrazo(tmp_path / "m.json")
    assert m.adicionar("Usuário prefere respostas em tópicos", "preferencia") == "Memória salva."
    assert m.adicionar("usuário prefere respostas em tópicos") == "Já estava na memória."
    assert m.buscar("como prefere as respostas?")[0].categoria == "preferencia"
    assert "tópicos" in m.como_bloco()


def test_leitura_espera_a_gravacao_terminar(tmp_path):
    m = MemoriaLongoPrazo(tmp_path / "m.json")
    m.adicionar("Loja Centro abre às 7h", "negocio")
    achadas = []
    with m._trava:                                   # finge que outro pedido está gravando agora
        leitor = threading.Thread(target=lambda: achadas.extend(m.buscar("loja centro")))
        leitor.start()
        time.sleep(0.1)
        assert leitor.is_alive() and achadas == []   # a busca esperou a trava
    leitor.join(timeout=2)
    assert [a.fato for a in achadas] == ["Loja Centro abre às 7h"]


def test_gravacao_que_falha_no_meio_nao_estraga_o_arquivo(tmp_path, monkeypatch):
    m = MemoriaLongoPrazo(tmp_path / "m.json")
    m.adicionar("Loja Centro abre às 7h", "negocio")

    def disco_cheio(origem, destino):
        raise OSError("disco cheio")

    monkeypatch.setattr(memoria.os, "replace", disco_cheio)
    with pytest.raises(OSError):
        m.adicionar("Fato que não chega a ser salvo")
    assert "Loja Centro abre às 7h" in m.como_bloco()    # o arquivo antigo continua inteiro e legível


def test_memoria_entra_no_contexto(settings):
    memoria = MemoriaLongoPrazo(settings.arquivo_memoria)
    memoria.adicionar("Gerente Marina quer valores sem centavos", "preferencia")
    registro = criar_registro(settings, extras=memoria.ferramentas())
    cliente = ClienteFalso([texto("ok")])
    Agente(cliente, registro, settings, memoria=memoria, tracer=Tracer()).executar("oi")
    bloco = cliente.chamadas[0]["system"][1]["text"]
    assert "<memoria_longo_prazo>" in bloco and "sem centavos" in bloco


def test_agente_usa_ferramenta_lembrar(settings):
    memoria = MemoriaLongoPrazo(settings.arquivo_memoria)
    registro = criar_registro(settings, extras=memoria.ferramentas())
    cliente = ClienteFalso([ferramenta(("lembrar", {"fato": "Prefere gráficos", "categoria": "preferencia"})), texto("Anotado!")])
    Agente(cliente, registro, settings, memoria=memoria, tracer=Tracer()).executar("lembre que prefiro gráficos")
    assert "Prefere gráficos" in memoria.como_bloco()


def test_sessao_compacta_quando_historico_cresce(settings):
    # respostas: 1a pergunta, resumo (compactação), 2a pergunta
    cliente = ClienteFalso([texto("x" * 4000), texto("OBJETIVO DO USUÁRIO: testar"), texto("segunda")])
    sessao = Sessao(Agente(cliente, criar_registro(settings), settings, tracer=Tracer()), limite_tokens=500)
    sessao.perguntar("primeira")
    assert estimar_tokens(sessao.mensagens) > 500
    sessao.perguntar("segunda pergunta")
    assert sessao.compactacoes == 1
    primeira = sessao.mensagens[0]["content"]
    assert primeira.startswith("<resumo_da_conversa_anterior>")


def test_memoria_fica_congelada_durante_a_conversa(settings):
    # O prompt de sistema não pode mudar no meio da conversa (cache e thinking dependem disso).
    memoria = MemoriaLongoPrazo(settings.arquivo_memoria)
    registro = criar_registro(settings, extras=memoria.ferramentas())
    cliente = ClienteFalso([ferramenta(("lembrar", {"fato": "Prefere gráficos", "categoria": "preferencia"})),
                            texto("Anotado!"), texto("oi de novo")])
    agente = Agente(cliente, registro, settings, memoria=memoria, tracer=Tracer())
    agente.executar("lembre que prefiro gráficos")
    assert cliente.chamadas[0]["system"] == cliente.chamadas[1]["system"]   # igual, mesmo após `lembrar`
    agente.executar("oi")                                                    # conversa nova: foto nova
    assert "Prefere gráficos" in cliente.chamadas[2]["system"][1]["text"]


def test_dois_objetos_no_mesmo_arquivo_dividem_a_trava(tmp_path):
    # Na API, cada sessão cria a sua MemoriaLongoPrazo, e todas gravam no mesmo arquivo.
    a, b = MemoriaLongoPrazo(tmp_path / "m.json"), MemoriaLongoPrazo(tmp_path / "m.json")
    assert a._trava is b._trava
    assert MemoriaLongoPrazo(tmp_path / "outro.json")._trava is not a._trava


def test_estimativa_conta_o_resultado_de_ferramenta_inteiro():
    grande = [{"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t", "content": "x" * 6000}]}]
    assert estimar_tokens(grande) > 1500      # 6.000 caracteres são uns 1.500 tokens, e não 100
