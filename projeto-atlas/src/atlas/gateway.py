"""Um gateway de LLM em miniatura, com FastAPI.

O gateway fica entre as aplicações da empresa e o provedor do modelo. Cada aplicação
recebe uma chave DO GATEWAY (nunca a do provedor) e pede um modelo por apelido, como
"rapido" ou "capaz". O gateway:

- confere a chave e a que modelos aquele time tem direito;
- barra o time que estourou a cota do dia;
- responde do cache semântico quando pode;
- tenta os modelos do apelido em ordem (fallback);
- anota tokens e custo de tudo, por time e por dia.

Em produção, use um gateway pronto (o módulo 14 cita alguns). Este existe para você
ver que as cinco funções cabem em 150 linhas.
"""

from __future__ import annotations

import threading
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from typing import Any, Callable

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from .cache_semantico import CacheSemantico
from .llm import Cliente, custo_resposta


@dataclass(frozen=True)
class Time:
    nome: str
    cota_usd_dia: float
    apelidos: tuple[str, ...]          # a quais apelidos de modelo o time tem acesso


class PedidoGateway(BaseModel):
    modelo: str = Field(description="Um apelido do gateway, como 'rapido' ou 'capaz'")
    mensagens: list[dict[str, Any]] = Field(min_length=1)
    sistema: str | None = None
    max_tokens: int = Field(1000, ge=1, le=16000)


class RespostaGateway(BaseModel):
    texto: str
    modelo: str                        # quem respondeu de fato (ou "cache")
    tokens_entrada: int
    tokens_saida: int
    custo_usd: float
    do_cache: bool


def criar_gateway(
    cliente: Cliente,
    times: dict[str, Time],                    # chave do gateway -> time
    rotas: dict[str, list[str]],               # apelido -> modelos, na ordem de tentativa
    cache: CacheSemantico | None = None,
    hoje: Callable[[], date] = date.today,
) -> FastAPI:
    app = FastAPI(title="Gateway de LLM", version="0.1.0")
    trava = threading.Lock()
    # uso[time][dia] = totais. Em produção isso mora num banco, não na memória do processo.
    uso: dict[str, dict[str, dict[str, float]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))

    def anotar(time_: Time, **valores: float) -> None:
        with trava:
            totais = uso[time_.nome][hoje().isoformat()]
            for nome, valor in valores.items():
                totais[nome] += valor

    @app.post("/v1/mensagens", response_model=RespostaGateway)
    def mensagens(pedido: PedidoGateway, x_chave_gateway: str = Header()) -> RespostaGateway:
        time_ = times.get(x_chave_gateway)
        if time_ is None:
            raise HTTPException(401, "Chave do gateway desconhecida.")
        if pedido.modelo not in time_.apelidos or pedido.modelo not in rotas:
            raise HTTPException(403, f"O time {time_.nome} não tem acesso ao modelo '{pedido.modelo}'.")
        with trava:
            gasto = uso[time_.nome][hoje().isoformat()]["custo_usd"]
        if gasto >= time_.cota_usd_dia:
            raise HTTPException(429, f"Cota diária de US$ {time_.cota_usd_dia:.2f} do time {time_.nome} esgotada.")

        # Cache: só para perguntas soltas (uma mensagem de texto). No meio de uma conversa,
        # a mesma frase pode pedir respostas diferentes.
        pergunta = pedido.mensagens[0].get("content") if len(pedido.mensagens) == 1 else None
        escopo = f"{time_.nome}|{pedido.modelo}|{pedido.sistema or ''}"     # um time não lê o cache do outro
        if cache is not None and isinstance(pergunta, str):
            guardada = cache.buscar(pergunta, escopo)
            if guardada is not None:
                anotar(time_, pedidos=1, respostas_do_cache=1)
                return RespostaGateway(texto=guardada, modelo="cache", tokens_entrada=0, tokens_saida=0,
                                       custo_usd=0.0, do_cache=True)

        params: dict[str, Any] = {"max_tokens": pedido.max_tokens, "messages": pedido.mensagens}
        if pedido.sistema:
            params["system"] = pedido.sistema
        falhas = []
        for modelo in rotas[pedido.modelo]:                     # fallback: tenta o próximo se este falhar
            try:
                resposta = cliente.create(model=modelo, **params)
            except Exception as e:  # noqa: BLE001 - qualquer falha do provedor leva ao próximo modelo
                falhas.append(f"{modelo}: {type(e).__name__}")
                continue
            texto = "".join(b.text for b in resposta.content if b.type == "text")
            custo, modelo_real = custo_resposta(resposta, modelo)
            anotar(time_, pedidos=1, tokens_entrada=resposta.usage.input_tokens,
                   tokens_saida=resposta.usage.output_tokens, custo_usd=custo, fallbacks=len(falhas))
            if cache is not None and isinstance(pergunta, str) and not falhas and resposta.stop_reason == "end_turn":
                cache.guardar(pergunta, texto, escopo)
            return RespostaGateway(texto=texto, modelo=modelo_real, tokens_entrada=resposta.usage.input_tokens,
                                   tokens_saida=resposta.usage.output_tokens, custo_usd=round(custo, 6), do_cache=False)
        anotar(time_, pedidos=1, erros=1)
        raise HTTPException(502, "Nenhum modelo respondeu: " + "; ".join(falhas))

    @app.get("/v1/uso")
    def consultar_uso(x_chave_gateway: str = Header()) -> dict[str, dict[str, float]]:
        """O consumo do time dono da chave, por dia."""
        time_ = times.get(x_chave_gateway)
        if time_ is None:
            raise HTTPException(401, "Chave do gateway desconhecida.")
        with trava:
            return {dia: {k: round(v, 6) for k, v in totais.items()} for dia, totais in uso[time_.nome].items()}

    return app
