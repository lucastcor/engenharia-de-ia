"""API de previsão: o modelo atrás de um endpoint HTTP.

    uv run uvicorn servir:app --port 8002          # http://localhost:8002/docs

A API não recalcula os atributos por conta própria: usa `dados.montar_atributos`, a
MESMA função do treino. Duas versões da conta (uma no treino, outra na API) é a causa
clássica de "funcionava no notebook" (em inglês, training-serving skew).
"""

from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import dados


class Pedido(BaseModel):
    loja: str
    dia: date


class Previsao(BaseModel):
    loja: str
    dia: date
    unidades_previstas: float
    versao_do_modelo: str


def criar_app(modelo: Any, historico: pd.DataFrame, versao: str = "local") -> FastAPI:
    """`historico` são as vendas brutas, de onde saem os atributos do dia pedido."""
    app = FastAPI(title="Previsão de demanda do Café Aurora", version="0.1.0")
    atributos = dados.montar_atributos(historico)

    @app.get("/saude")
    def saude() -> dict[str, str]:
        return {"status": "ok", "versao_do_modelo": versao}

    @app.post("/prever", response_model=Previsao)
    def prever(pedido: Pedido) -> Previsao:
        if pedido.loja not in dados.LOJAS:
            raise HTTPException(404, f"Loja desconhecida. Use uma de: {dados.LOJAS}")
        linha = atributos[(atributos["loja"] == pedido.loja) & (atributos["data"] == pd.Timestamp(pedido.dia))]
        if linha.empty:
            raise HTTPException(422, "Sem histórico suficiente para esse dia (são precisos 28 dias anteriores).")
        unidades = float(modelo.predict(linha[dados.ATRIBUTOS])[0])
        return Previsao(loja=pedido.loja, dia=pedido.dia, unidades_previstas=round(unidades, 1), versao_do_modelo=versao)

    return app


def _app_padrao() -> FastAPI:
    """Carrega o modelo marcado como "campeao" no registro. Sem registro, treina um na hora."""
    import treinar

    historico = dados.carregar()
    try:
        treinar.configurar_mlflow()
        return criar_app(treinar.carregar_campeao(), historico, versao="campeao")
    except Exception:  # noqa: BLE001 - registro vazio ou sem apelido: modo demonstração
        treino, _, _ = dados.separar(dados.montar_atributos(historico))
        return criar_app(treinar.treinar_modelo(treino), historico, versao="treinado-agora")


def __getattr__(nome: str) -> Any:
    # `uvicorn servir:app` pede o atributo `app`; só então o modelo é carregado.
    if nome == "app":
        return _app_padrao()
    raise AttributeError(nome)
