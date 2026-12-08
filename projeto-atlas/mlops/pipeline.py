"""Treino contínuo: o pipeline que retreina, testa e só então aprova o modelo.

    uv run python pipeline.py

Aqui as etapas são funções comuns, fáceis de testar. O arquivo `pipeline_prefect.py`
embrulha as mesmas funções num orquestrador (Prefect), que acrescenta agendamento,
novas tentativas e um painel. A lógica do pipeline não depende do orquestrador.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

import dados
import qualidade
import treinar


def carregar_e_validar(csv: Path) -> pd.DataFrame:
    bruto = dados.carregar(csv)
    problemas = dados.validar(bruto)
    if problemas:
        raise ValueError(f"Dados reprovados: {problemas}")      # dado ruim não vira modelo
    return bruto


def treinar_candidato(bruto: pd.DataFrame):
    treino, _, teste = dados.separar(dados.montar_atributos(bruto))
    return treinar.treinar_modelo(treino), teste


def aprovar(modelo, teste: pd.DataFrame, mae_do_campeao: float | None) -> tuple[bool, float, list[str]]:
    """O portão: passa nos testes de qualidade E não é pior que o modelo que já está em produção."""
    motivos = [f"{t.nome}: {t.detalhe}" for t in qualidade.testes_de_qualidade(modelo, teste) if not t.passou]
    mae = treinar.erro_medio(modelo, teste)
    if mae_do_campeao is not None and mae > mae_do_campeao:
        motivos.append(f"pior que o campeão: MAE {mae:.1f} contra {mae_do_campeao:.1f}")
    return not motivos, mae, motivos


def treino_continuo(csv: Path = dados.CSV_PADRAO, mae_do_campeao: float | None = None) -> dict:
    bruto = carregar_e_validar(csv)
    modelo, teste = treinar_candidato(bruto)
    aprovado, mae, motivos = aprovar(modelo, teste, mae_do_campeao)
    return {"aprovado": aprovado, "mae": round(mae, 2), "motivos": motivos, "modelo": modelo}


if __name__ == "__main__":
    resultado = treino_continuo()
    print({k: v for k, v in resultado.items() if k != "modelo"})
