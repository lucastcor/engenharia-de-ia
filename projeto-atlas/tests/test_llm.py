"""Testes da porta de saída para o modelo (sem rede: o SDK é trocado por um objeto falso)."""

from dataclasses import replace
from types import SimpleNamespace

from atlas.llm import FALLBACK_BETA, ModelClient, custo_resposta, custo_usd


class Endpoint:
    def __init__(self, nome):
        self.nome, self.recebido = nome, None

    def create(self, **params):
        self.recebido = params
        return self.nome


def cliente_com_fallback(settings):
    sdk = SimpleNamespace(messages=Endpoint("normal"), beta=SimpleNamespace(messages=Endpoint("beta")))
    return ModelClient(replace(settings, fallback_recusa=True), client=sdk), sdk


def test_fallback_so_nos_modelos_que_aceitam(settings):
    cliente, sdk = cliente_com_fallback(settings)
    assert cliente.create(model="claude-opus-5-5", messages=[]) == "beta"
    assert sdk.beta.messages.recebido["fallbacks"] == "default"
    assert sdk.beta.messages.recebido["betas"] == [FALLBACK_BETA]
    # O Haiku 5.5 não tem fallback no servidor: vai pelo endpoint normal, sem `fallbacks`.
    assert cliente.create(model="claude-haiku-5-5", messages=[]) == "normal"
    assert "fallbacks" not in sdk.messages.recebido


def uso(entrada, saida, **extra):
    return SimpleNamespace(input_tokens=entrada, output_tokens=saida, cache_read_input_tokens=0,
                           cache_creation_input_tokens=0, **extra)


def test_custo_sem_fallback_usa_o_modelo_da_resposta():
    resposta = SimpleNamespace(model="claude-opus-5-5", usage=uso(1000, 100))
    custo, modelo = custo_resposta(resposta, "claude-opus-5-5")
    assert modelo == "claude-opus-5-5" and custo == custo_usd("claude-opus-5-5", resposta.usage)


def test_custo_com_fallback_soma_cada_tentativa_pelo_seu_preco():
    recusada = SimpleNamespace(type="message", model="claude-opus-5-5", **vars(uso(1000, 0)))
    reserva = SimpleNamespace(type="fallback_message", model="claude-opus-5", **vars(uso(1000, 100)))
    resposta = SimpleNamespace(model="claude-opus-5", usage=uso(1000, 100, iterations=[recusada, reserva]))
    custo, modelo = custo_resposta(resposta, "claude-opus-5-5")
    assert modelo == "claude-opus-5"
    assert custo == custo_usd("claude-opus-5-5", recusada) + custo_usd("claude-opus-5", reserva)
