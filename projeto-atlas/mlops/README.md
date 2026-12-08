# Previsão de demanda do Café Aurora (mini-projeto de MLOps)

O Atlas usa um modelo pronto. Aqui o modelo é **seu**: você treina, versiona, testa, publica
e vigia. É o projeto do módulo 16 do curso. Tudo roda no seu computador, sem conta em nuvem
e sem custo.

**O problema:** prever quantas unidades cada loja vende em cada dia, com as vendas de
`../data/vendas.csv`.

## Rodando

Este é um projeto separado do Atlas, com as próprias dependências. Rode de dentro de `mlops/`:

```bash
uv sync
```

| O quê | Comando |
|---|---|
| Testes (offline, segundos) | `uv run pytest -q` |
| Treinar e registrar no MLflow | `uv run python treinar.py` |
| Outra configuração, para comparar | `uv run python treinar.py --arvores 300 --profundidade 6` |
| Ver os experimentos no navegador | `uv run mlflow ui --backend-store-uri sqlite:///mlflow.db` |
| Laudo de qualidade do modelo | `uv run python qualidade.py` |
| Medir drift dos dados | `uv run python monitorar.py` |
| API de previsão | `uv run uvicorn servir:app --port 8002` |
| Pipeline de treino contínuo | `uv run python pipeline.py` |
| O mesmo pipeline, orquestrado pelo Prefect | `uv run --extra extras python pipeline_prefect.py` |

## Arquivos

| Arquivo | Etapa do ciclo MLOps |
|---|---|
| `dados.py` | ingestão, validação e atributos (a mesma função serve o treino e a API) |
| `treinar.py` | treino, rastreamento de experimentos e registro de modelos (MLflow) |
| `qualidade.py` | testes de qualidade, erro por loja (Fairlearn) e importância dos atributos |
| `monitorar.py` | drift dos dados (PSI à mão; relatório opcional com o Evidently) |
| `servir.py` | API de previsão com FastAPI |
| `pipeline.py` | treino contínuo: valida, treina, testa e decide se aprova |
| `pipeline_prefect.py` | o mesmo pipeline como um fluxo do Prefect, com novas tentativas e agendamento |
| `tests/` | testes de tudo acima |
