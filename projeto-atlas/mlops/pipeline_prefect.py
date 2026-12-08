"""O mesmo pipeline de `pipeline.py`, orquestrado pelo Prefect.

    uv run --extra extras python pipeline_prefect.py

O Prefect é open source e roda no seu computador. `@task` transforma uma função numa
etapa com registro e nova tentativa; `@flow` transforma a função que chama as etapas
num fluxo que pode ser agendado e acompanhado num painel (`uv run --extra extras prefect server start`).
"""

from __future__ import annotations

from pathlib import Path

from prefect import flow, task

import dados
import pipeline


@task(retries=2, retry_delay_seconds=5)        # ler dados pode falhar por motivo passageiro: tenta de novo
def carregar_e_validar(csv: Path):
    return pipeline.carregar_e_validar(csv)


@task
def treinar_candidato(bruto):
    return pipeline.treinar_candidato(bruto)


@task
def aprovar(modelo, teste, mae_do_campeao: float | None):
    return pipeline.aprovar(modelo, teste, mae_do_campeao)


@flow(name="treino-continuo", log_prints=True)
def treino_continuo(csv: Path = dados.CSV_PADRAO, mae_do_campeao: float | None = None) -> bool:
    bruto = carregar_e_validar(csv)
    modelo, teste = treinar_candidato(bruto)
    aprovado, mae, motivos = aprovar(modelo, teste, mae_do_campeao)
    print(f"aprovado: {aprovado} | MAE no teste: {mae:.1f} | motivos: {motivos}")
    return aprovado


if __name__ == "__main__":
    treino_continuo()
    # Para rodar todo dia às 5h, troque a linha acima por:
    # treino_continuo.serve(name="diario", cron="0 5 * * *")
