"""Testes do modo gratuito. Sem rede: o servidor é trocado por uma função que responde na hora."""

import json

import anthropic
import httpx2 as httpx   # o SDK da Anthropic usa o httpx2 por baixo
import pytest
from pydantic import BaseModel

from atlas.llm import PRECOS, ModelClient, custo_usd
from atlas.llm_aberto import ClienteAberto, criar_cliente, extrair_json, limpar


def servidor_falso(textos: list[str], recebidos: list[httpx.Request]) -> anthropic.Anthropic:
    """Um SDK de verdade apontado para um "servidor" que devolve os textos da lista, em ordem."""
    fila = list(textos)

    def responder(pedido: httpx.Request) -> httpx.Response:
        recebidos.append(pedido)
        return httpx.Response(200, json={
            "id": "msg_1", "type": "message", "role": "assistant", "model": "qwen3:8b",
            "content": [{"type": "text", "text": fila.pop(0)}], "stop_reason": "end_turn", "stop_sequence": None,
            "usage": {"input_tokens": 1000, "output_tokens": 100},
        })

    return anthropic.Anthropic(base_url="http://localhost:11434", auth_token="ollama",
                               http_client=httpx.Client(transport=httpx.MockTransport(responder)))


def test_limpar_tira_o_que_so_o_claude_entende():
    pedido = {
        "model": "claude-opus-5-5", "max_tokens": 100, "output_config": {"effort": "low"},
        "cache_control": {"type": "ephemeral"}, "betas": ["x"], "fallbacks": "default",
        "system": [{"type": "text", "text": "Você é o Atlas.", "cache_control": {"type": "ephemeral"}},
                   {"type": "text", "text": "<memoria>nada</memoria>"}],
        "tools": [{"name": "calcular", "description": "...", "input_schema": {}, "eager_input_streaming": True}],
        "messages": [{"role": "user", "content": "oi"}],
    }
    limpo = limpar(pedido)
    assert set(limpo) == {"model", "max_tokens", "system", "tools", "messages"}
    assert limpo["system"] == "Você é o Atlas.\n\n<memoria>nada</memoria>"
    assert limpo["tools"] == [{"name": "calcular", "description": "...", "input_schema": {}}]
    assert "output_config" in pedido                      # o pedido original não muda


def test_pedido_vai_para_o_modelo_aberto_e_custa_zero(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-chave-de-verdade")
    recebidos: list[httpx.Request] = []
    cliente = ClienteAberto("http://localhost:11434", "qwen3:8b", client=servidor_falso(["Olá!"], recebidos))

    resposta = cliente.create(model="claude-opus-5-5", max_tokens=100, output_config={"effort": "low"},
                              messages=[{"role": "user", "content": "oi"}])

    corpo = json.loads(recebidos[0].content)
    assert recebidos[0].url == "http://localhost:11434/v1/messages"
    assert corpo["model"] == "qwen3:8b" and "output_config" not in corpo
    assert resposta.content[0].text == "Olá!"
    assert custo_usd(resposta.model, resposta.usage) == 0.0


def test_a_chave_da_anthropic_nunca_vai_para_outro_servidor(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-chave-de-verdade")
    recebidos: list[httpx.Request] = []

    def responder(pedido: httpx.Request) -> httpx.Response:
        recebidos.append(pedido)
        return httpx.Response(404, json={"type": "error", "error": {"type": "not_found_error", "message": "x"}})

    cliente = ClienteAberto("https://servidor-de-terceiros.example", "modelo", chave="chave-do-outro-servidor")
    cliente.client = cliente.client.with_options(http_client=httpx.Client(transport=httpx.MockTransport(responder)),
                                                 max_retries=0)
    with pytest.raises(anthropic.NotFoundError):
        cliente.create(max_tokens=10, messages=[{"role": "user", "content": "oi"}])

    cabecalhos = " ".join(f"{k}={v}" for k, v in recebidos[0].headers.items())
    assert "chave-do-outro-servidor" in cabecalhos and "sk-ant-chave-de-verdade" not in cabecalhos


class Rota(BaseModel):
    categoria: str
    motivo: str


def test_saida_estruturada_pelo_prompt_com_uma_segunda_chance():
    recebidos: list[httpx.Request] = []
    respostas = ['Claro! {"categoria": "pesquisa"}', '```json\n{"categoria": "pesquisa", "motivo": "pede números"}\n```']
    cliente = ClienteAberto("http://localhost:11434", "qwen3:8b", client=servidor_falso(respostas, recebidos))

    r = cliente.parse(model="claude-haiku-5-5", max_tokens=500, system="Classifique a mensagem.",
                      messages=[{"role": "user", "content": "faturamento de março?"}], output_format=Rota)

    assert r.parsed_output == Rota(categoria="pesquisa", motivo="pede números")
    assert r.usage.input_tokens == 1000                     # anotar_uso continua funcionando
    primeiro, segundo = (json.loads(p.content) for p in recebidos)
    assert primeiro["system"].startswith("Classifique a mensagem.") and '"categoria"' in primeiro["system"]
    assert "não passou na validação" in segundo["messages"][-1]["content"]


def test_extrair_json():
    assert extrair_json('Aqui está: {"a": {"b": 1}} Espero ter ajudado.') == '{"a": {"b": 1}}'
    assert extrair_json("sem json") == "sem json"


def test_criar_cliente_escolhe_pelo_ambiente(settings, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-teste")
    monkeypatch.delenv("ATLAS_BASE_URL", raising=False)
    assert isinstance(criar_cliente(settings), ModelClient)

    monkeypatch.setenv("ATLAS_BASE_URL", "http://localhost:11434")
    monkeypatch.delenv("ATLAS_MODELO_ABERTO", raising=False)
    with pytest.raises(RuntimeError, match="ATLAS_MODELO_ABERTO"):
        criar_cliente(settings)

    monkeypatch.setenv("ATLAS_MODELO_ABERTO", "modelo-de-teste")
    cliente = criar_cliente(settings)
    assert isinstance(cliente, ClienteAberto) and cliente.modelo == "modelo-de-teste"
    assert PRECOS.pop("modelo-de-teste") == {"entrada": 0.0, "saida": 0.0, "cache_leitura": 0.0}
