"""Treino com rastreamento de experimentos (MLflow) e registro de modelos.

    uv run python treinar.py                        # treina com os valores padrão
    uv run python treinar.py --arvores 300 --profundidade 6
    uv run mlflow ui --backend-store-uri sqlite:///mlflow.db    # compara as execuções no navegador

Cada execução grava: os parâmetros, as métricas, a impressão digital dos dados e o
modelo. Nada de "qual era mesmo a configuração que deu certo?".
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import mlflow
import pandas as pd
from mlflow import MlflowClient
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

import dados

AQUI = Path(__file__).resolve().parent
NOME_DO_MODELO = "demanda-cafe-aurora"


def configurar_mlflow(pasta: Path = AQUI) -> None:
    """Tudo fica em arquivos locais: um banco SQLite e a pasta mlruns/. Nenhuma conta, nenhum custo."""
    mlflow.set_tracking_uri(f"sqlite:///{pasta / 'mlflow.db'}")
    mlflow.set_experiment("demanda")


def treinar_modelo(treino: pd.DataFrame, arvores: int = 200, profundidade: int = 3) -> RandomForestRegressor:
    modelo = RandomForestRegressor(n_estimators=arvores, max_depth=profundidade, random_state=42)
    return modelo.fit(treino[dados.ATRIBUTOS], treino[dados.ALVO])


def erro_medio(modelo: RandomForestRegressor, tabela: pd.DataFrame) -> float:
    """MAE: em média, por quantas unidades a previsão erra."""
    return float(mean_absolute_error(tabela[dados.ALVO], modelo.predict(tabela[dados.ATRIBUTOS])))


def erro_da_regra_simples(tabela: pd.DataFrame) -> float:
    """O baseline: "vai vender o mesmo que no mesmo dia da semana passada". Sem modelo nenhum."""
    return float(mean_absolute_error(tabela[dados.ALVO], tabela["lag_7"]))


def main(argv: list[str] | None = None) -> str:
    parser = argparse.ArgumentParser(description="Treina o modelo de demanda e registra no MLflow")
    parser.add_argument("--arvores", type=int, default=200)
    parser.add_argument("--profundidade", type=int, default=3)
    parser.add_argument("--csv", type=Path, default=dados.CSV_PADRAO)
    args = parser.parse_args(argv)

    bruto = dados.carregar(args.csv)
    problemas = dados.validar(bruto)
    if problemas:
        raise SystemExit(f"Dados reprovados na validação: {problemas}")
    treino, validacao, _ = dados.separar(dados.montar_atributos(bruto))

    configurar_mlflow()
    with mlflow.start_run() as execucao:
        mlflow.log_params({"arvores": args.arvores, "profundidade": args.profundidade,
                           "linhas_de_treino": len(treino),
                           "dados_sha256": hashlib.sha256(args.csv.read_bytes()).hexdigest()[:12]})
        modelo = treinar_modelo(treino, args.arvores, args.profundidade)
        metricas = {"mae_validacao": erro_medio(modelo, validacao),
                    "mae_regra_simples": erro_da_regra_simples(validacao)}
        mlflow.log_metrics(metricas)
        registro = mlflow.sklearn.log_model(
            modelo, name="modelo", registered_model_name=NOME_DO_MODELO,
            input_example=validacao[dados.ATRIBUTOS].head(3),
            # O MLflow salva o modelo num formato que só carrega tipos declarados como confiáveis.
            skops_trusted_types=["sklearn.tree._tree.Tree"],
        )
    print(f"execução {execucao.info.run_id[:8]} | MAE validação {metricas['mae_validacao']:.1f} "
          f"| regra simples {metricas['mae_regra_simples']:.1f} | versão registrada: {registro.registered_model_version}")
    return execucao.info.run_id


def promover(versao: int | str, apelido: str = "campeao") -> None:
    """Aponta o apelido para uma versão. Quem serve o modelo carrega `models:/nome@campeao`."""
    MlflowClient().set_registered_model_alias(NOME_DO_MODELO, apelido, str(versao))


def carregar_campeao(apelido: str = "campeao"):
    return mlflow.sklearn.load_model(f"models:/{NOME_DO_MODELO}@{apelido}")


if __name__ == "__main__":
    main()
