"""Fábrica: monta o Atlas ligando todas as peças (injeção de dependências).

Ter um único lugar que "conecta os fios" deixa fácil trocar uma peça
(ex.: um cliente falso nos testes, outro aprovador na API).
"""

from __future__ import annotations

from typing import Callable

from .agente import Agente, Evento
from .config import Settings
from .guardrails import Aprovador
from .llm import Cliente
from .llm_aberto import criar_cliente
from .memoria import MemoriaLongoPrazo
from .tools import criar_registro
from .tracing import Tracer


def criar_atlas(
    settings: Settings | None = None,
    *,
    cliente: Cliente | None = None,
    aprovador: Aprovador | None = None,
    ao_evento: Callable[[Evento], None] | None = None,
    tracer: Tracer | None = None,
) -> Agente:
    settings = settings or Settings.do_ambiente()
    memoria = MemoriaLongoPrazo(settings.arquivo_memoria)
    registro = criar_registro(settings, extras=memoria.ferramentas())
    return Agente(
        cliente or criar_cliente(settings),   # Claude por padrão; modelo aberto se ATLAS_BASE_URL existir
        registro,
        settings,
        aprovador=aprovador,
        tracer=tracer or Tracer(settings.dir_traces),
        memoria=memoria,
        ao_evento=ao_evento,
    )
