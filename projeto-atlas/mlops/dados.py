"""Dados: carregar, validar e transformar as vendas em atributos para o modelo.

O problema: prever quantas UNIDADES cada loja vai vender em um dia, para o gerente
decidir compras e escala de equipe. Cada linha de treino é um par (dia, loja).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

CSV_PADRAO = Path(__file__).resolve().parents[1] / "data" / "vendas.csv"
COLUNAS = ["data", "loja", "produto", "categoria", "quantidade", "preco_unitario"]
LOJAS = ["Loja Centro", "Loja Jardins", "Loja Praia"]
# O que o modelo recebe. Tudo aqui é conhecido ANTES do dia que se quer prever.
ATRIBUTOS = ["loja_id", "dia_semana", "lag_7", "media_7", "media_28"]
ALVO = "unidades"


def carregar(caminho: Path = CSV_PADRAO) -> pd.DataFrame:
    return pd.read_csv(caminho, parse_dates=["data"])


def validar(df: pd.DataFrame) -> list[str]:
    """Confere o contrato dos dados. Devolve a lista de problemas (vazia = pode seguir)."""
    faltando = [c for c in COLUNAS if c not in df.columns]
    if faltando:
        return [f"colunas ausentes: {faltando}"]          # sem as colunas, as outras checagens nem rodam
    problemas = []
    if len(df) < 1000:
        problemas.append(f"poucas linhas: {len(df)}")
    if df[COLUNAS].isna().any().any():
        problemas.append("há valores vazios")
    if (df["quantidade"] <= 0).any() or (df["quantidade"] > 500).any():
        problemas.append("quantidade fora da faixa 1–500")
    if (df["preco_unitario"] <= 0).any():
        problemas.append("preço menor ou igual a zero")
    desconhecidas = sorted(set(df["loja"]) - set(LOJAS))
    if desconhecidas:
        problemas.append(f"lojas desconhecidas: {desconhecidas}")
    # Cada loja precisa ter todos os dias: o lag_7 desloca 7 LINHAS dentro de cada loja,
    # e um dia faltando numa loja só faria ele pegar a venda do dia errado.
    esperados = (df["data"].max() - df["data"].min()).days + 1
    pares = df[df["loja"].isin(LOJAS)][["data", "loja"]].drop_duplicates().shape[0]
    if pares < esperados * len(LOJAS):
        problemas.append(f"faltam {esperados * len(LOJAS) - pares} pares (dia, loja) no período")
    return problemas


def montar_atributos(df: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por (dia, loja), com o alvo e os atributos.

    `lag_7` é a venda do mesmo dia da semana anterior. `media_7` e `media_28` são médias
    dos dias ANTERIORES (o `shift(1)` tira o próprio dia da conta). Usar o dia que se quer
    prever para calcular um atributo seria vazamento de dados: o modelo "colaria" a resposta.
    """
    diario = (df.groupby(["data", "loja"], as_index=False)["quantidade"].sum()
                .rename(columns={"quantidade": ALVO})
                .sort_values(["loja", "data"], ignore_index=True))
    diario["loja_id"] = diario["loja"].map({nome: n for n, nome in enumerate(LOJAS)})
    diario["dia_semana"] = diario["data"].dt.weekday            # 0 = segunda ... 6 = domingo
    por_loja = diario.groupby("loja")[ALVO]
    diario["lag_7"] = por_loja.shift(7)
    diario["media_7"] = por_loja.transform(lambda s: s.shift(1).rolling(7).mean())
    diario["media_28"] = por_loja.transform(lambda s: s.shift(1).rolling(28).mean())
    return diario.dropna(ignore_index=True)                     # os primeiros 28 dias não têm histórico


def separar(atributos: pd.DataFrame, validacao_de: str = "2026-05-01",
            teste_de: str = "2026-06-01") -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Treino, validação e teste em ordem de TEMPO: o modelo nunca treina com o futuro."""
    treino = atributos[atributos["data"] < validacao_de]
    validacao = atributos[(atributos["data"] >= validacao_de) & (atributos["data"] < teste_de)]
    teste = atributos[atributos["data"] >= teste_de]
    return treino, validacao, teste
