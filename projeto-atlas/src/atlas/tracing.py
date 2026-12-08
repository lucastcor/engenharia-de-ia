"""Rastreamento (tracing): registra cada passo do agente num arquivo JSONL.

Um *trace* é a história completa de uma execução. Ele é feito de *spans*:
cada chamada ao modelo e cada ferramenta vira um span com duração, tokens,
custo e um resumo da entrada/saída. Sem isso, depurar e avaliar agentes é
adivinhação. Em produção, envie os mesmos dados para Langfuse, Phoenix ou
qualquer backend OpenTelemetry.
"""

from __future__ import annotations

import json
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator


@dataclass
class Span:
    tipo: str              # "llm" | "ferramenta" | "execucao"
    nome: str
    trace_id: str
    inicio: float = field(default_factory=time.perf_counter)
    atributos: dict[str, Any] = field(default_factory=dict)
    duracao_ms: float = 0.0


class Tracer:
    def __init__(self, pasta: Path | None = None):
        self.pasta = pasta
        self.spans: list[Span] = []
        self.trace_id = uuid.uuid4().hex[:12]

    def novo_trace(self) -> str:
        self.trace_id = uuid.uuid4().hex[:12]
        return self.trace_id

    @contextmanager
    def span(self, tipo: str, nome: str, **atributos: Any) -> Iterator[Span]:
        s = Span(tipo, nome, self.trace_id, atributos=dict(atributos))
        try:
            yield s
        finally:
            s.duracao_ms = round((time.perf_counter() - s.inicio) * 1000, 1)
            self.spans.append(s)
            self._gravar(s)

    def _gravar(self, s: Span) -> None:
        if self.pasta is None:
            return
        self.pasta.mkdir(parents=True, exist_ok=True)
        agora = datetime.now()   # uma hora só: perto da meia-noite, duas chamadas podem cair em dias diferentes
        registro = {
            "quando": agora.isoformat(timespec="seconds"),
            "trace_id": s.trace_id, "tipo": s.tipo, "nome": s.nome,
            "duracao_ms": s.duracao_ms, **s.atributos,
        }
        with (self.pasta / f"{agora:%Y-%m-%d}.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(registro, ensure_ascii=False, default=str) + "\n")

    def resumo(self, trace_id: str | None = None, todos: bool = False) -> dict[str, Any]:
        """Totais de um trace (o atual, por padrão) ou, com `todos=True`, da sessão inteira."""
        alvo = trace_id or self.trace_id
        spans = self.spans if todos else [s for s in self.spans if s.trace_id == alvo]
        llm = [s for s in spans if s.tipo == "llm"]
        return {
            "trace_id": "todos" if todos else alvo,
            "chamadas_llm": len(llm),
            "chamadas_ferramenta": sum(1 for s in spans if s.tipo == "ferramenta"),
            "tokens_entrada": sum(s.atributos.get("tokens_entrada", 0) for s in llm),
            "tokens_saida": sum(s.atributos.get("tokens_saida", 0) for s in llm),
            "tokens_cache_lidos": sum(s.atributos.get("cache_lido", 0) for s in llm),
            "tokens_cache_criados": sum(s.atributos.get("cache_criado", 0) for s in llm),
            "custo_usd": round(sum(s.atributos.get("custo_usd", 0.0) for s in llm), 6),
            "duracao_ms": round(sum(s.duracao_ms for s in spans if s.tipo != "execucao"), 1),
        }
