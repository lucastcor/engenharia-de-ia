"""Testes de qualidade do modelo: o portão entre "treinou" e "pode ir para produção".

Um modelo pode ter um bom erro médio e ainda assim ser ruim: pior que uma regra
simples, bom numa loja e péssimo em outra, ou com previsões sem sentido. Cada função
aqui responde a uma dessas perguntas, e `testes_de_qualidade` junta todas num laudo.

    uv run python qualidade.py        # laudo do modelo treinado agora, com os dados de teste
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from fairlearn.metrics import MetricFrame
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error

import dados


@dataclass
class Teste:
    nome: str
    passou: bool
    detalhe: str


def erro_por_grupo(modelo, tabela: pd.DataFrame, grupo: str = "loja") -> MetricFrame:
    """O MAE separado por grupo (por padrão, por loja), com o Fairlearn.

    `resultado.overall` é o erro geral, `resultado.by_group` o erro de cada grupo e
    `resultado.ratio()` a razão entre o menor e o maior (1 = todos iguais).
    """
    return MetricFrame(metrics=mean_absolute_error, y_true=tabela[dados.ALVO],
                       y_pred=modelo.predict(tabela[dados.ATRIBUTOS]), sensitive_features=tabela[grupo])


def erro_relativo_por_grupo(modelo, tabela: pd.DataFrame, grupo: str = "loja") -> pd.Series:
    """MAE de cada grupo dividido pela venda média do grupo: lojas de tamanhos diferentes ficam comparáveis."""
    return erro_por_grupo(modelo, tabela, grupo).by_group / tabela.groupby(grupo)[dados.ALVO].mean()


def importancia_dos_atributos(modelo, tabela: pd.DataFrame) -> pd.Series:
    """Quanto o erro piora quando embaralhamos cada atributo. Quanto maior, mais o modelo depende dele."""
    r = permutation_importance(modelo, tabela[dados.ATRIBUTOS], tabela[dados.ALVO],
                               scoring="neg_mean_absolute_error", n_repeats=10, random_state=42)
    return pd.Series(r.importances_mean, index=dados.ATRIBUTOS).sort_values(ascending=False)


def testes_de_qualidade(modelo, teste: pd.DataFrame, max_desigualdade: float = 1.6) -> list[Teste]:
    previsto = modelo.predict(teste[dados.ATRIBUTOS])
    mae = float(mean_absolute_error(teste[dados.ALVO], previsto))
    simples = float(mean_absolute_error(teste[dados.ALVO], teste["lag_7"]))
    relativo = erro_relativo_por_grupo(modelo, teste)
    desigualdade = float(relativo.max() / relativo.min())

    # Teste de comportamento: o modelo aprendeu que domingo vende menos (~40% a menos em toda loja)?
    # Compara, loja por loja, a previsão típica dos domingos com a dos outros dias.
    com_previsao = teste.assign(previsto=previsto, domingo=teste["dia_semana"] == 6)
    tipica = com_previsao.groupby(["loja", "domingo"])["previsto"].median().unstack()
    razao = float((tipica[True] / tipica[False]).max())          # a loja em que o domingo ficou mais "alto"

    return [
        Teste("bate a regra simples", mae < simples, f"MAE {mae:.1f} contra {simples:.1f} da regra"),
        Teste("erro parecido entre as lojas", desigualdade <= max_desigualdade,
              f"pior/melhor = {desigualdade:.2f} (limite {max_desigualdade}): " +
              ", ".join(f"{loja} {valor:.1%}" for loja, valor in relativo.items())),
        Teste("previsões dentro do possível", bool((previsto > 0).all() and (previsto < 500).all()),
              f"de {previsto.min():.0f} a {previsto.max():.0f} unidades"),
        Teste("domingo vende menos", razao < 0.8, f"no pior caso, a previsão de domingo é {razao:.0%} da dos outros dias"),
    ]


def main() -> int:
    import treinar

    treino, _, teste = dados.separar(dados.montar_atributos(dados.carregar()))
    modelo = treinar.treinar_modelo(treino)
    laudo = testes_de_qualidade(modelo, teste)
    for t in laudo:
        print(f"[{'ok' if t.passou else 'FALHOU'}] {t.nome}: {t.detalhe}")
    print("\nImportância dos atributos (quanto o MAE piora sem cada um):")
    print(importancia_dos_atributos(modelo, teste).round(2).to_string())
    return 0 if all(t.passou for t in laudo) else 1


if __name__ == "__main__":
    raise SystemExit(main())
