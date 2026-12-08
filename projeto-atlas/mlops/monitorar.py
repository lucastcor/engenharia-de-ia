"""Monitoramento: os dados de hoje ainda se parecem com os do treino?

Um modelo não quebra com erro na tela. Ele continua respondendo enquanto o mundo muda
(uma loja nova, um verão mais quente, um produto que saiu do cardápio) e as previsões
pioram em silêncio. Isso é drift. Este módulo mede o drift com o PSI, escrito à mão
para você ver a conta. Ferramentas como o Evidently fazem o mesmo com relatório pronto.

    uv run python monitorar.py        # compara o período de treino com o mês mais recente
"""

from __future__ import annotations

import math

import pandas as pd

import dados


def psi(referencia: pd.Series, atual: pd.Series, faixas: int = 10) -> float:
    """Population Stability Index: quanto a distribuição de `atual` se afastou da `referencia`.

    Corta a referência em faixas com a mesma quantidade de valores, vê que fração de cada
    conjunto cai em cada faixa e soma (atual - ref) × ln(atual / ref).
    Regra de bolso: abaixo de 0,1 está estável; de 0,1 a 0,25, atenção; acima de 0,25, mudou.
    """
    cortes = sorted(set(referencia.quantile([i / faixas for i in range(1, faixas)])))
    limites = [-math.inf, *cortes, math.inf]
    total = 0.0
    for baixo, alto in zip(limites, limites[1:]):
        ref = ((referencia > baixo) & (referencia <= alto)).mean()
        atu = ((atual > baixo) & (atual <= alto)).mean()
        ref, atu = max(ref, 1e-4), max(atu, 1e-4)        # evita ln(0) numa faixa vazia
        total += (atu - ref) * math.log(atu / ref)
    return float(total)


def drift_por_coluna(referencia: pd.DataFrame, atual: pd.DataFrame, colunas: list[str],
                     limite: float = 0.25) -> pd.DataFrame:
    """Uma linha por coluna, com o PSI e se passou do limite."""
    linhas = [{"coluna": c, "psi": round(psi(referencia[c], atual[c]), 3)} for c in colunas]
    tabela = pd.DataFrame(linhas)
    tabela["drift"] = tabela["psi"] > limite
    return tabela.sort_values("psi", ascending=False, ignore_index=True)


def relatorio_evidently(referencia: pd.DataFrame, atual: pd.DataFrame, saida: str = "drift.html") -> None:
    """O mesmo diagnóstico, com gráficos, feito pelo Evidently (vem no grupo de extras: `uv sync --extra extras`)."""
    from evidently import Report
    from evidently.presets import DataDriftPreset

    Report([DataDriftPreset()]).run(reference_data=referencia, current_data=atual).save_html(saida)


def main() -> int:
    atributos = dados.montar_atributos(dados.carregar())
    treino, _, teste = dados.separar(atributos)
    colunas = ["lag_7", "media_7", "media_28", dados.ALVO]
    print("Rede inteira, treino × mês mais recente:")
    print(drift_por_coluna(treino, teste, colunas).to_string(index=False))
    # O PSI diz QUE mudou. Para saber ONDE, olhe os grupos: aqui, a venda média de cada loja.
    print("\nVenda média por dia, treino -> mês mais recente:")
    antes, depois = treino.groupby("loja")[dados.ALVO].mean(), teste.groupby("loja")[dados.ALVO].mean()
    for loja in dados.LOJAS:
        print(f"  {loja}: {antes[loja]:.0f} -> {depois[loja]:.0f} ({depois[loja] / antes[loja] - 1:+.0%})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
