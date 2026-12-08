"""Workflows: caminhos definidos por código, com o LLM em pontos específicos.

- Roteamento (routing): um modelo barato classifica a mensagem e escolhe o caminho.
- Avaliador-otimizador (reflexão): um gera, outro critica, o primeiro revisa.

Workflows são mais previsíveis e baratos que agentes. Use agente só onde o
caminho não pode ser previsto.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from . import prompts
from .config import Settings
from .llm import Cliente, anotar_uso
from .tracing import Tracer


class Rota(BaseModel):
    categoria: Literal["conversa", "pesquisa"]
    motivo: str = Field(description="Uma frase explicando a escolha")


def rotear(cliente: Cliente, settings: Settings, mensagem: str, tracer: Tracer | None = None) -> Rota:
    with (tracer or Tracer()).span("llm", "roteador") as span:
        resposta = cliente.parse(
            model=settings.modelo_rapido,
            max_tokens=2000,
            output_config={"effort": "low"},
            system=prompts.carregar("roteador"),
            messages=[{"role": "user", "content": mensagem}],
            output_format=Rota,
        )
        anotar_uso(span, settings.modelo_rapido, resposta)   # entra no /custo
        span.atributos["motivo"] = resposta.parsed_output.motivo   # por que escolheu
    return resposta.parsed_output


def responder_conversa(cliente: Cliente, settings: Settings, mensagem: str, tracer: Tracer | None = None) -> str:
    """Caminho barato: sem ferramentas, modelo pequeno."""
    with (tracer or Tracer()).span("llm", "conversa") as span:
        resposta = cliente.create(
            model=settings.modelo_rapido,
            max_tokens=2000,
            output_config={"effort": "low"},
            system="Você é o Atlas, assistente simpático do Café Aurora. Responda em até 2 frases.",
            messages=[{"role": "user", "content": mensagem}],
        )
        anotar_uso(span, settings.modelo_rapido, resposta)
    return "".join(b.text for b in resposta.content if b.type == "text")


class Revisao(BaseModel):
    aprovado: bool
    problemas: list[str] = Field(default_factory=list, description="Problemas concretos; vazio se aprovado")


def refinar_relatorio(
    cliente: Cliente, settings: Settings, pergunta: str, rascunho: str, max_rodadas: int = 2,
    tracer: Tracer | None = None,
) -> tuple[str, list[Revisao]]:
    """Padrão avaliador-otimizador. Devolve a versão final e o histórico de críticas.

    Revisa no máximo `max_rodadas` vezes e critica toda versão, inclusive a última:
    a última crítica do histórico sempre fala da versão devolvida.
    """
    tracer = tracer or Tracer()
    historico: list[Revisao] = []
    for rodada in range(max_rodadas + 1):
        with tracer.span("llm", "critico") as span:
            resposta = cliente.parse(
                model=settings.modelo_juiz,
                max_tokens=4000,
                output_config={"effort": "medium"},
                system=prompts.carregar("critico"),
                messages=[{"role": "user", "content": f"<pergunta>{pergunta}</pergunta>\n<rascunho>{rascunho}</rascunho>"}],
                output_format=Revisao,
            )
            anotar_uso(span, settings.modelo_juiz, resposta)
        critica = resposta.parsed_output
        historico.append(critica)
        if critica.aprovado or rodada == max_rodadas:   # aprovado, ou acabaram as revisões
            break
        lista = "\n".join(f"- {p}" for p in critica.problemas)
        with tracer.span("llm", "revisor") as span:
            revisado = cliente.create(
                model=settings.modelo,
                max_tokens=8000,
                messages=[{
                    "role": "user",
                    "content": (
                        f"Revise o relatório corrigindo SÓ estes problemas:\n{lista}\n\n"
                        f"<pergunta>{pergunta}</pergunta>\n<relatorio>{rascunho}</relatorio>\n"
                        "Devolva apenas o relatório revisado."
                    ),
                }],
            )
            anotar_uso(span, settings.modelo, revisado)
        rascunho = "".join(b.text for b in revisado.content if b.type == "text")
    return rascunho, historico
