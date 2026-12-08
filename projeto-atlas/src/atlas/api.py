"""API HTTP do Atlas (FastAPI).

Rodar:  uvicorn atlas.api:app --reload
Docs interativas: http://localhost:8000/docs

Endpoints:
  GET  /saude          -> verificação de vida (para o load balancer)
  POST /chat           -> resposta completa em JSON
  POST /chat/stream    -> eventos em tempo real (Server-Sent Events)
"""

from __future__ import annotations

import json
import queue
import threading
import uuid
from dataclasses import asdict
from typing import Callable, Iterator

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from .agente import Agente, Evento
from .contexto import Sessao
from .fabrica import criar_atlas
from .guardrails import NegarSempre
from .workflows import refinar_relatorio


class PedidoChat(BaseModel):
    mensagem: str = Field(min_length=1, max_length=4000)
    sessao_id: str | None = None
    revisar: bool = Field(False, description="Passa a resposta pelo crítico antes de devolver (só em /chat)")


class RespostaChat(BaseModel):
    sessao_id: str
    resposta: str
    motivo_parada: str
    passos: int
    ferramentas: list[str]
    custo_usd: float
    trace_id: str


def criar_app(fabrica: Callable[..., Agente] = criar_atlas) -> FastAPI:
    app = FastAPI(title="Atlas", version="0.1.0")
    # Em produção use Redis/Postgres: este dicionário some quando o processo reinicia.
    sessoes: dict[str, Sessao] = {}
    ocupadas: set[str] = set()   # sessões respondendo um pedido agora
    trava = threading.Lock()

    def reservar_sessao(sessao_id: str | None, ao_evento=None) -> tuple[str, Sessao]:
        """Acha (ou cria) a sessão e a reserva: cada sessão atende um pedido por vez."""
        with trava:
            if sessao_id is None:
                sid = uuid.uuid4().hex   # só o servidor cria ids: ninguém escolhe nem adivinha o id de outra pessoa
                # Sem humano no servidor: ações que exigem aprovação são negadas.
                sessoes[sid] = Sessao(fabrica(aprovador=NegarSempre()))
            elif sessao_id in sessoes:
                sid = sessao_id
            else:
                raise HTTPException(404, "Sessão não encontrada. Envie sem sessao_id para começar uma conversa nova.")
            if sid in ocupadas:
                raise HTTPException(409, "Esta sessão ainda está respondendo o pedido anterior. Tente de novo em instantes.")
            ocupadas.add(sid)
            sessao = sessoes[sid]
        sessao.agente.ao_evento = ao_evento   # seguro: ninguém mais usa esta sessão até liberar_sessao
        return sid, sessao

    def liberar_sessao(sid: str) -> None:
        sessoes[sid].agente.ao_evento = None
        with trava:
            ocupadas.discard(sid)

    @app.get("/saude")
    def saude() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/chat", response_model=RespostaChat)
    def chat(pedido: PedidoChat) -> RespostaChat:
        sid, sessao = reservar_sessao(pedido.sessao_id)
        try:
            r = sessao.perguntar(pedido.mensagem)
            resposta = r.resposta
            if pedido.revisar and r.motivo_parada == "fim":
                agente = sessao.agente
                resposta, _ = refinar_relatorio(agente.cliente, agente.settings, pedido.mensagem, resposta,
                                                tracer=agente.tracer)
            # O tracer soma tudo o que rodou neste trace (agente + crítico, se houve).
            custo = sessao.agente.tracer.resumo(r.trace_id)["custo_usd"]
        finally:
            liberar_sessao(sid)   # com erro ou sem erro, a sessão volta a aceitar pedidos
        return RespostaChat(
            sessao_id=sid, resposta=resposta, motivo_parada=r.motivo_parada, passos=r.passos,
            ferramentas=r.ferramentas_usadas, custo_usd=custo, trace_id=r.trace_id,
        )

    @app.post("/chat/stream")
    def chat_stream(pedido: PedidoChat) -> StreamingResponse:
        fila: queue.Queue[dict | None] = queue.Queue()
        sid, sessao = reservar_sessao(pedido.sessao_id, ao_evento=lambda e: fila.put(asdict(e)))

        def trabalhar() -> None:
            try:
                r = sessao.perguntar(pedido.mensagem)
                fila.put(asdict(Evento("fim", {"sessao_id": sid, "motivo_parada": r.motivo_parada,
                                                "custo_usd": r.custo_usd, "trace_id": r.trace_id})))
            except Exception as e:  # noqa: BLE001 - o cliente precisa saber que falhou
                fila.put(asdict(Evento("erro", {"mensagem": f"{type(e).__name__}: {e}"})))
            finally:
                liberar_sessao(sid)
                fila.put(None)

        threading.Thread(target=trabalhar, daemon=True).start()

        def eventos() -> Iterator[str]:
            while (evento := fila.get()) is not None:
                yield f"data: {json.dumps(evento, ensure_ascii=False, default=str)}\n\n"

        return StreamingResponse(eventos(), media_type="text/event-stream")

    return app


app = criar_app()
