"""Peças compartilhadas pelos testes: um cliente FALSO que imita a API.

Testes de agente não devem depender da rede nem gastar dinheiro. O cliente falso
devolve respostas roteirizadas, montadas com os MESMOS tipos do SDK.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from anthropic.types import Message, TextBlock, ToolUseBlock, Usage

from atlas.config import RAIZ, Settings


def texto(t: str, stop: str = "end_turn") -> Message:
    return Message(id="msg_t", type="message", role="assistant", model="claude-opus-5-5",
                   content=[TextBlock(type="text", text=t)], stop_reason=stop, stop_sequence=None,
                   usage=Usage(input_tokens=1000, output_tokens=100))


def ferramenta(*chamadas: tuple[str, dict[str, Any]], antes: str = "") -> Message:
    blocos: list[Any] = [TextBlock(type="text", text=antes)] if antes else []
    blocos += [ToolUseBlock(type="tool_use", id=f"toolu_{i}", name=n, input=a) for i, (n, a) in enumerate(chamadas)]
    return Message(id="msg_f", type="message", role="assistant", model="claude-opus-5-5",
                   content=blocos, stop_reason="tool_use", stop_sequence=None,
                   usage=Usage(input_tokens=1000, output_tokens=50))


class ClienteFalso:
    """Devolve as respostas da lista, em ordem, e guarda o que recebeu."""

    def __init__(self, respostas: list[Any], parseados: list[Any] | None = None):
        self.respostas = list(respostas)
        self.parseados = list(parseados or [])
        self.chamadas: list[dict[str, Any]] = []

    def create(self, *, on_text=None, **params):
        # Copiamos a lista: o agente continua mexendo nela depois da chamada.
        self.chamadas.append({**params, "messages": list(params.get("messages", []))})
        resposta = self.respostas.pop(0)
        if on_text:
            for bloco in resposta.content:
                if bloco.type == "text":
                    on_text(bloco.text)
        return resposta

    def parse(self, **params):
        self.chamadas.append(params)

        class Parseado:
            parsed_output = self.parseados.pop(0)

        return Parseado()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return replace(
        Settings(),
        dir_dados=RAIZ / "data",
        dir_saidas=tmp_path / "saidas",
        dir_traces=tmp_path / "traces",
        arquivo_memoria=tmp_path / "memoria.json",
        fallback_recusa=False,
    )
