"""Porta única de saída para o modelo.

Todo o resto do Atlas fala com o LLM através de `ModelClient`. Vantagens:
- trocar de modelo, adicionar fallback ou streaming acontece em um só lugar;
- nos testes trocamos esta classe por uma versão falsa (sem rede, sem custo).
"""

from __future__ import annotations

from typing import Any, Callable, Protocol

import anthropic

from .config import Settings

FALLBACK_BETA = "server-side-fallback-2026-07-01"
# Modelos que aceitam o fallback no servidor. O Haiku 5.5 não tem: não mande `fallbacks` para ele.
MODELOS_COM_FALLBACK = {"claude-opus-5-5", "claude-sonnet-5-5", "claude-fable-5-2"}

# Preço por 1 milhão de tokens (USD). Referência: tabela pública de dez/2026 (confira antes de usar).
# A leitura de cache é uma fração da entrada que muda por modelo: 5% no Opus e no Sonnet 5.5,
# 2,5% no Fable 5.2 e 10% no Haiku 5.5. A escrita de cache (5 min) custa 125% da entrada.
# Simplificação: no Haiku, prompts acima de 100 mil tokens têm outra tabela, que não modelamos.
PRECOS: dict[str, dict[str, float]] = {
    "claude-opus-5-5": {"entrada": 4.00, "saida": 20.00, "cache_leitura": 0.20},
    "claude-sonnet-5-5": {"entrada": 2.00, "saida": 10.00, "cache_leitura": 0.10},
    "claude-haiku-5-5": {"entrada": 0.10, "saida": 0.50, "cache_leitura": 0.01},
    "claude-fable-5-2": {"entrada": 8.00, "saida": 40.00, "cache_leitura": 0.20},
    # Modelos que podem responder no lugar do pedido quando há fallback de recusa:
    "claude-opus-5": {"entrada": 5.00, "saida": 25.00, "cache_leitura": 0.50},
    "claude-opus-4-8": {"entrada": 5.00, "saida": 25.00, "cache_leitura": 0.50},
    "claude-sonnet-5": {"entrada": 2.00, "saida": 10.00, "cache_leitura": 0.20},
}
# Modelo desconhecido? Na dúvida, o orçamento assume o preço mais alto da tabela.
_MAIS_CARO = max(PRECOS.values(), key=lambda p: p["saida"])


def custo_usd(modelo: str, usage: Any) -> float:
    """Calcula o custo de uma chamada a partir do objeto `usage` da resposta."""
    preco = PRECOS.get(modelo, _MAIS_CARO)
    milhao = 1_000_000
    entrada = (getattr(usage, "input_tokens", 0) or 0) * preco["entrada"]
    escrita_cache = (getattr(usage, "cache_creation_input_tokens", 0) or 0) * preco["entrada"] * 1.25
    leitura_cache = (getattr(usage, "cache_read_input_tokens", 0) or 0) * preco["cache_leitura"]
    saida = (getattr(usage, "output_tokens", 0) or 0) * preco["saida"]
    return (entrada + escrita_cache + leitura_cache + saida) / milhao


def custo_resposta(resposta: Any, modelo_pedido: str) -> tuple[float, str]:
    """Custo de uma resposta e o modelo que de fato a escreveu.

    Com fallback de recusa, outro modelo pode responder. A lista `usage.iterations`
    traz uma entrada por tentativa, e cada tentativa é cobrada pelo preço do modelo
    que a rodou. O `usage` principal cobre só a última tentativa.
    """
    modelo_real = getattr(resposta, "model", None) or modelo_pedido
    tentativas = getattr(resposta.usage, "iterations", None) or []
    if not tentativas:
        return custo_usd(modelo_real, resposta.usage), modelo_real
    total = 0.0
    for t in tentativas:
        modelo = getattr(t, "model", None) or (modelo_real if t.type == "fallback_message" else modelo_pedido)
        total += custo_usd(modelo, t)   # estimativa: soma todas as tentativas registradas
    return total, modelo_real


class Cliente(Protocol):
    """O que o resto do código espera de um cliente de modelo."""

    def create(self, *, on_text: Callable[[str], None] | None = None, **params: Any) -> Any: ...

    def parse(self, **params: Any) -> Any: ...


class ModelClient:
    """Cliente real, usando o SDK oficial da Anthropic."""

    def __init__(self, settings: Settings, client: anthropic.Anthropic | None = None):
        self.settings = settings
        # O SDK já faz retry com backoff exponencial em 429/5xx (max_retries).
        self.client = client or anthropic.Anthropic(max_retries=3, timeout=120.0)

    def _api(self, params: dict[str, Any]):
        """Escolhe o endpoint. Com fallback ligado (e um modelo que o aceita), usa o beta."""
        if self.settings.fallback_recusa and params.get("model") in MODELOS_COM_FALLBACK:
            params.setdefault("betas", [FALLBACK_BETA])
            params.setdefault("fallbacks", "default")
            return self.client.beta.messages
        return self.client.messages

    def create(self, *, on_text: Callable[[str], None] | None = None, **params: Any) -> Any:
        """Uma chamada ao modelo. Se `on_text` vier, faz streaming do texto."""
        api = self._api(params)
        if on_text is None:
            return api.create(**params)
        with api.stream(**params) as stream:
            for evento in stream:
                if evento.type == "text":
                    on_text(evento.text)
            return stream.get_final_message()

    def parse(self, **params: Any) -> Any:
        """Chamada com saída estruturada (Pydantic). Use `output_format=Modelo`."""
        api = self._api(params)
        return api.parse(**params)


def anotar_uso(span: Any, modelo: str, resposta: Any) -> float:
    """Copia tokens e custo de uma resposta para um span de tracing. Devolve o custo (US$)."""
    usage = getattr(resposta, "usage", None)
    if usage is None:          # clientes falsos dos testes podem não ter `usage`
        return 0.0
    custo, modelo_real = custo_resposta(resposta, modelo)
    span.atributos.update(
        modelo=modelo_real,
        tokens_entrada=usage.input_tokens,
        tokens_saida=usage.output_tokens,
        cache_lido=getattr(usage, "cache_read_input_tokens", 0) or 0,
        cache_criado=getattr(usage, "cache_creation_input_tokens", 0) or 0,   # escrita de cache custa 1,25x
        stop_reason=getattr(resposta, "stop_reason", None),                    # end_turn, tool_use, max_tokens...
        custo_usd=round(custo, 6),
    )
    return custo
