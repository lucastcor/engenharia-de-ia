"""Modo gratuito: o Atlas com um modelo aberto, sem pagar por token.

Alguns servidores aceitam o mesmo formato de mensagens da API da Anthropic. Dois exemplos:
- Ollama, que roda modelos abertos no seu computador (http://localhost:11434);
- OpenRouter, que oferece alguns modelos gratuitos na nuvem (https://openrouter.ai/api).

Como o formato é o mesmo, o SDK também é o mesmo. O que muda está neste arquivo:
- o endereço, a chave e o nome do modelo vêm de três variáveis do .env;
- os parâmetros que só os modelos Claude entendem saem do pedido;
- a saída estruturada é pedida no prompt e conferida com Pydantic;
- o preço por token é zero.

Ligue o modo gratuito no .env:

    ATLAS_BASE_URL=http://localhost:11434
    ATLAS_MODELO_ABERTO=qwen3:8b
"""

from __future__ import annotations

import json
import os
from types import SimpleNamespace
from typing import Any, Callable

import anthropic
from pydantic import ValidationError

from .config import Settings
from .llm import PRECOS, Cliente, ModelClient

# Recursos da API da Anthropic que outros servidores podem não conhecer.
SO_CLAUDE = ("output_config", "cache_control", "betas", "fallbacks")
GRATIS = {"entrada": 0.0, "saida": 0.0, "cache_leitura": 0.0}

INSTRUCAO_JSON = (
    "Responda SOMENTE com um objeto JSON válido que siga o esquema abaixo. "
    "Não escreva nada antes nem depois do JSON.\n<esquema>\n{esquema}\n</esquema>"
)


def _sem_chave(bloco: Any, chave: str) -> Any:
    return {k: v for k, v in bloco.items() if k != chave} if isinstance(bloco, dict) else bloco


def limpar(params: dict[str, Any]) -> dict[str, Any]:
    """Devolve uma cópia do pedido só com o que qualquer servidor compatível entende."""
    limpo = {k: v for k, v in params.items() if k not in SO_CLAUDE}
    sistema = limpo.get("system")
    if isinstance(sistema, list):                       # blocos com cache_control viram um texto só
        limpo["system"] = "\n\n".join(b["text"] for b in sistema)
    if "tools" in limpo:
        limpo["tools"] = [_sem_chave(f, "eager_input_streaming") for f in limpo["tools"]]
    return limpo


def extrair_json(texto: str) -> str:
    """O pedaço do texto que vai da primeira `{` até a última `}`.

    Modelos pequenos costumam embrulhar o JSON em ```json ... ``` ou numa frase.
    """
    inicio, fim = texto.find("{"), texto.rfind("}")
    return texto[inicio:fim + 1] if 0 <= inicio < fim else texto


class ClienteAberto:
    """Cliente para um servidor compatível com a API de mensagens da Anthropic."""

    def __init__(self, base_url: str, modelo: str, chave: str = "ollama", client: anthropic.Anthropic | None = None):
        self.modelo = modelo
        PRECOS[modelo] = GRATIS          # o orçamento e o /custo passam a marcar US$ 0
        # `auth_token` explícito: o SDK NÃO lê ANTHROPIC_API_KEY do ambiente. Assim a sua
        # chave da Anthropic nunca é enviada para outro servidor.
        # Modelo local pode ser lento: o tempo limite é maior que o do cliente pago.
        self.client = client or anthropic.Anthropic(base_url=base_url, auth_token=chave, max_retries=2, timeout=600.0)

    def create(self, *, on_text: Callable[[str], None] | None = None, **params: Any) -> Any:
        params = {**limpar(params), "model": self.modelo}     # todo pedido vai para o modelo aberto
        if on_text is None:
            resposta = self.client.messages.create(**params)
        else:
            with self.client.messages.stream(**params) as stream:
                for evento in stream:
                    if evento.type == "text":
                        on_text(evento.text)
                resposta = stream.get_final_message()
        PRECOS.setdefault(resposta.model, GRATIS)             # o servidor pode devolver outro nome
        return resposta

    def parse(self, **params: Any) -> Any:
        """Saída estruturada sem depender do servidor: pede JSON no prompt e confere com Pydantic."""
        formato = params.pop("output_format")
        esquema = json.dumps(formato.model_json_schema(), ensure_ascii=False)
        sistema = limpar(params).get("system", "")
        params["system"] = (sistema + "\n\n" + INSTRUCAO_JSON.format(esquema=esquema)).strip()
        mensagens = list(params["messages"])
        for tentativa in range(2):
            resposta = self.create(**{**params, "messages": mensagens})
            texto = "".join(b.text for b in resposta.content if b.type == "text")
            try:
                saida = formato.model_validate_json(extrair_json(texto))
            except ValidationError as erro:
                if tentativa == 1:
                    raise
                # Reflexão com feedback externo: o erro do Pydantic volta para o modelo corrigir.
                mensagens += [
                    {"role": "assistant", "content": texto or "(resposta vazia)"},
                    {"role": "user", "content": f"O JSON não passou na validação: {erro.errors(include_url=False)}. "
                                                "Envie só o JSON corrigido."},
                ]
            else:
                return SimpleNamespace(parsed_output=saida, usage=resposta.usage, model=resposta.model,
                                       stop_reason=resposta.stop_reason, content=resposta.content)


def criar_cliente(settings: Settings) -> Cliente:
    """O cliente do Atlas: o pago (Claude) por padrão, o gratuito se `ATLAS_BASE_URL` estiver definido."""
    base_url = os.environ.get("ATLAS_BASE_URL", "").strip()
    if not base_url:
        return ModelClient(settings)
    modelo = os.environ.get("ATLAS_MODELO_ABERTO", "").strip()
    if not modelo:
        raise RuntimeError("ATLAS_BASE_URL está definido, mas falta ATLAS_MODELO_ABERTO (o nome do modelo no servidor).")
    return ClienteAberto(base_url, modelo, os.environ.get("ATLAS_CHAVE_ABERTA", "ollama"))
