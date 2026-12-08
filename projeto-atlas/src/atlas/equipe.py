"""Multiagente no padrão orquestrador-trabalhadores.

1. Um planejador divide a pergunta em subperguntas independentes.
2. Cada subpergunta vai para um subagente com contexto LIMPO e modelo mais barato.
   Eles rodam em paralelo e não se enxergam.
3. Um sintetizador junta as respostas numa resposta final.

Custa bem mais tokens que um agente só. Vale a pena para perguntas amplas
(várias frentes independentes), não para tarefas que exigem contexto compartilhado.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from xml.sax.saxutils import quoteattr

from pydantic import BaseModel, Field

from . import prompts
from .agente import Agente, ResultadoAgente
from .config import Settings
from .llm import Cliente, anotar_uso
from .tools import RegistroDeFerramentas
from .tracing import Tracer


class Plano(BaseModel):
    subperguntas: list[str] = Field(min_length=1, max_length=4)


@dataclass
class ResultadoEquipe:
    resposta: str
    subperguntas: list[str]
    parciais: list[ResultadoAgente]
    custo_usd: float


def pesquisar_em_equipe(
    cliente: Cliente, registro: RegistroDeFerramentas, settings: Settings, pergunta: str,
    tracer: Tracer | None = None,
) -> ResultadoEquipe:
    tracer = tracer or Tracer()
    tracer.novo_trace()
    with tracer.span("llm", "planejador") as span:
        resposta = cliente.parse(
            model=settings.modelo,
            max_tokens=4000,
            system=prompts.carregar("planejador"),
            messages=[{"role": "user", "content": pergunta}],
            output_format=Plano,
        )
        custo = anotar_uso(span, settings.modelo, resposta)
    plano = resposta.parsed_output

    def trabalhar(subpergunta: str) -> ResultadoAgente:
        # Cada trabalhador tem seu próprio agente (contexto isolado, modelo rápido) e seu
        # próprio Tracer: em paralelo, um não pode trocar o trace_id do outro.
        trabalhador = Agente(cliente, registro, settings, modelo=settings.modelo_rapido,
                             tracer=Tracer(tracer.pasta))
        return trabalhador.executar(subpergunta + "\nResponda de forma objetiva, citando as fontes.")

    with ThreadPoolExecutor(max_workers=len(plano.subperguntas)) as pool:
        parciais = list(pool.map(trabalhar, plano.subperguntas))

    achados = "\n\n".join(
        # quoteattr põe as aspas certas e escapa o que precisa: "Qual o café d'Aurora?" não quebra o atributo
        f"<achado subpergunta={quoteattr(sp)}>\n{r.resposta}\n</achado>" for sp, r in zip(plano.subperguntas, parciais)
    )
    with tracer.span("llm", "sintetizador") as span:
        sintese = cliente.create(
            model=settings.modelo,
            max_tokens=8000,
            system=prompts.carregar("sistema"),
            messages=[{"role": "user", "content": (
                f"Pergunta original: {pergunta}\n\nSua equipe trouxe estes achados:\n{achados}\n\n"
                "Escreva a resposta final, coerente e sem repetir. Mantenha as fontes citadas."
            )}],
        )
        custo += anotar_uso(span, settings.modelo, sintese)
    texto = "".join(b.text for b in sintese.content if b.type == "text")
    # Custo total = planejador + sintetizador + todos os trabalhadores.
    custo += sum(r.custo_usd for r in parciais)
    return ResultadoEquipe(texto, plano.subperguntas, parciais, round(custo, 6))
