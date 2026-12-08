---
id: m16
titulo: MLOps: quando o modelo é seu
curto: MLOps
linha: operacoes
resumo: O Atlas usa um modelo pronto. Aqui você treina o seu, com os dados de vendas do Café Aurora, e aprende o ciclo completo de operação. Dados versionados e validados, experimentos e registro de modelos, testes de qualidade, explicação, equidade, API de previsão, drift e treino contínuo.
objetivos:
- Desenhar o ciclo MLOps de ponta a ponta e dizer o que cada etapa protege
- Validar e versionar dados, e explicar para que serve uma feature store
- Rastrear experimentos e gerenciar versões de modelos com o MLflow
- Escrever testes de qualidade de modelo e medir o erro por grupo com o Fairlearn
- Explicar uma previsão com SHAP e detectar drift com o PSI e o Evidently
- Montar um pipeline de treino contínuo com portão de qualidade
---

@@ licao ciclo-mlops | O ciclo MLOps de ponta a ponta | 14 min

Até aqui, o modelo sempre veio pronto: você escolheu um nome, como `claude-opus-5-5`, e cuidou do que fica em volta dele. Mas muita coisa numa empresa ainda é resolvida por modelos pequenos que **você** treina, com os **seus** dados: prever a demanda de amanhã, detectar uma fraude, recomendar um produto. Esses modelos são baratos, rápidos e, para problemas com números e tabelas, costumam ser melhores que um LLM.

[[MLOps]] é o conjunto de práticas para manter esses modelos funcionando em produção. O [módulo 14](#m14-l01) comparou MLOps e [[LLMOps]] numa tabela. Este módulo abre a coluna da esquerda: o que muda quando o modelo é seu.

## O que muda quando você treina o modelo

Quando o modelo é de um provedor, ele só muda quando você troca o nome dele. Quando é seu, ele é o resultado de três coisas, e qualquer uma pode mudar:

:::flow
Código {azul} | como os dados viram atributos e como o modelo é treinado
Dados {verde} | as vendas de janeiro a junho; amanhã haverá mais
Modelo {laranja} | o arquivo que sai do treino: código + dados + parâmetros
:::

Em software comum, versionar o código basta. Aqui, o mesmo código com dados diferentes dá outro modelo. Por isso o MLOps versiona os três, e a pergunta "o que está rodando em produção?" tem uma resposta em três partes: qual código, quais dados, qual modelo.

Há uma segunda diferença, mais traiçoeira. Um programa quebra com um erro na tela. Um modelo **não quebra**: ele continua respondendo enquanto o mundo muda, e as respostas vão piorando em silêncio. Boa parte do MLOps existe para transformar essa piora silenciosa em um alarme.

## O ciclo

:::flow loop o que a produção mostra volta como dados para o próximo treino
Dados | ingerir, validar e versionar
Atributos | transformar os dados no que o modelo recebe
Treino | experimentar e registrar cada tentativa
Testes | o modelo novo é bom, e é bom para todos?
Registro | guardar a versão aprovada com nome e número
Serviço | o modelo atrás de uma API
Monitorar | os dados e os erros continuam parecidos?
:::

Cada etapa protege contra um problema que já derrubou muito projeto:

| Etapa | Sem ela, o que acontece | Lição |
|---|---|---|
| Validar os dados | uma coluna vem vazia e o modelo aprende lixo | [2](#m16-l02) |
| Versionar os dados | ninguém consegue repetir o treino do mês passado | [2](#m16-l02) |
| Rastrear experimentos | "qual era a configuração que deu certo?" | [3](#m16-l03) |
| Registrar modelos | produção roda um arquivo `modelo_final_v2_agora_vai.pkl` | [3](#m16-l03) |
| Testar o modelo | o erro médio é bom, mas uma loja inteira é mal atendida | [4](#m16-l04) |
| Servir com contrato | a API calcula um atributo de um jeito e o treino de outro | [5](#m16-l05) |
| Monitorar drift | o modelo piora por três meses antes de alguém notar | [5](#m16-l05) |
| Retreinar com portão | um modelo pior substitui um melhor, automaticamente | [6](#m16-l06) |

:::analogia
Pense numa padaria que fornece pão para o Café Aurora. A receita é o código. A farinha é o dado. O pão é o modelo. Trocar o fornecedor de farinha muda o pão sem que ninguém mexa na receita. Uma padaria séria anota o lote da farinha, prova o pão antes de entregar e percebe quando os clientes começam a deixar pão no prato.
:::

## O mini-projeto: prever a demanda de cada loja

O Atlas responde perguntas sobre o passado ("quanto vendemos em março?"). O gerente também precisa do futuro: **quantas unidades a loja vai vender amanhã?** Disso dependem a compra de leite e a escala da equipe. É um problema de números em tabela, com histórico: trabalho para um modelo clássico, não para um LLM.

O mini-projeto fica na pasta `mlops/`, dentro de `projeto-atlas/`, e usa o mesmo `data/vendas.csv` do Atlas:

:::tree
projeto-atlas/
  data/vendas.csv         # as 4.887 vendas de janeiro a junho de 2026
  mlops/
    pyproject.toml        # dependências próprias (bibliotecas de ML são pesadas)
    dados.py              # carregar, validar e montar os atributos
    treinar.py            # treino, experimentos e registro (MLflow)
    qualidade.py          # testes do modelo, erro por loja, importância
    monitorar.py          # drift dos dados (PSI)
    servir.py             # API de previsão (FastAPI)
    pipeline.py           # treino contínuo com portão
    pipeline_prefect.py   # o mesmo pipeline num orquestrador
    tests/test_mlops.py   # testes de tudo isso
:::

É um projeto à parte do Atlas, com o próprio `pyproject.toml`, porque as bibliotecas de aprendizado de máquina são grandes e o agente não precisa delas. Para instalar e conferir:

```bash
cd mlops
uv sync
uv run pytest -q
```

Você deve ver `10 passed`. Nada aqui chama um LLM, pede chave ou conta em nuvem: tudo roda no seu computador, com ferramentas abertas.

## As ferramentas, e o que cada uma resolve

O ecossistema de MLOps tem muitas ferramentas, e os nomes mudam mais rápido que as ideias. Guarde a coluna do meio:

| Ferramenta aberta | O problema que resolve | No mini-projeto |
|---|---|---|
| [[DVC]] | versionar arquivos de dados grandes junto com o git | comandos na lição 2 |
| Feast | servir os mesmos [[atributo|atributos]] no treino e em produção ([[feature store]]) | exemplo na lição 2 |
| [[MLflow]] | [[rastreamento de experimentos]] e [[registro de modelos]] | `treinar.py` |
| Deepchecks | baterias prontas de testes de dados e de modelo | as mesmas ideias, à mão, em `qualidade.py` |
| [[SHAP]] | explicar cada previsão | lição 4 |
| Fairlearn | medir o erro por grupo e comparar | `qualidade.py` |
| Evidently | relatórios de [[drift]] | `monitorar.py` |
| Prefect | orquestrar o [[pipeline]] de treino | `pipeline_prefect.py` |
| [[GitHub Actions]] | rodar testes e treinos a cada mudança | lição 6 |
| [[Docker]] | empacotar a API do modelo | lição 5 |

### E na nuvem?

Os provedores de nuvem vendem o mesmo ciclo como serviço gerenciado. A Amazon chama o conjunto de SageMaker, e o mapa de equivalência é quase um para um:

| Etapa | Ferramenta aberta | Serviço equivalente no AWS SageMaker |
|---|---|---|
| Atributos | Feast | SageMaker Feature Store |
| Experimentos e registro | MLflow | MLflow gerenciado e Model Registry |
| Pipeline de treino | Prefect | SageMaker Pipelines |
| Explicação e equidade | SHAP e Fairlearn | SageMaker Clarify |
| Serviço do modelo | FastAPI em contêiner | endpoints do SageMaker (em tempo real, sem servidor ou em lote) |
| Monitoramento | Evidently | SageMaker Model Monitor |

O Google (Vertex AI) e a Microsoft (Azure Machine Learning) têm ofertas parecidas. A recomendação do curso é aprender o ciclo com as ferramentas abertas, no seu computador e sem custo. Quem entende o ciclo aprende o serviço gerenciado em uma tarde, porque as peças são as mesmas. O contrário não vale: quem só decorou os botões de um console se perde quando o problema é do ciclo.

:::fonte
Google Cloud, *MLOps: Continuous delivery and automation pipelines in machine learning*, o texto que popularizou os níveis de maturidade (manual, pipeline automatizado, CI/CD completo): [cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning](https://cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning). Sculley e outros, *Hidden Technical Debt in Machine Learning Systems* (2015), sobre por que o código do modelo é a menor parte de um sistema de ML. Documentação do [Amazon SageMaker](https://docs.aws.amazon.com/sagemaker/).
:::

## Erros comuns

- **Começar pela ferramenta.** Instalar cinco plataformas antes de ter um modelo que bate uma regra simples. Comece com um script, um teste e um [[baseline]].
- **Usar um modelo treinado onde um LLM basta, e vice-versa.** Perguntas em texto livre são trabalho para o Atlas. Prever um número a partir de uma tabela com histórico é trabalho para um modelo clássico, que custa uma fração de centavo por milhão de previsões.
- **Tratar o modelo como entrega final.** O modelo é a parte que mais muda. O que você entrega de verdade é o pipeline que o produz e o vigia.

:::quiz
? Por que versionar só o código não basta em um projeto de aprendizado de máquina?
- Porque o git não aceita arquivos Python grandes.
+ Porque o modelo é resultado de código, dados e parâmetros: o mesmo código com outros dados produz outro modelo.
- Porque os modelos mudam sozinhos depois de publicados.
> Para repetir um treino ou explicar o que está em produção, você precisa saber a versão do código, dos dados e do modelo.

? O que torna a falha de um modelo em produção diferente da falha de um programa comum?
- O modelo mostra uma mensagem de erro mais difícil de ler.
+ O modelo continua respondendo enquanto os dados mudam, e a qualidade cai sem nenhum erro aparecer.
- O modelo só falha quando o servidor reinicia.
> É por isso que monitorar os dados e os erros faz parte do sistema: sem medir, a piora só aparece quando alguém reclama.

? Para prever quantas unidades uma loja vai vender amanhã, a partir do histórico de vendas, qual é a escolha mais adequada?
- Perguntar a um LLM grande, com o CSV inteiro no prompt.
+ Um modelo clássico treinado com o histórico, comparado com uma regra simples.
- Um sistema multiagente com um agente por loja.
> É um problema de números em tabela. Um modelo pequeno treinado com os seus dados é mais barato, mais rápido e fácil de testar.
:::

@@ licao dados-versionados | Dados: validar, versionar e servir atributos | 16 min

Um modelo aprende o que os dados mostram, inclusive os erros. Se a coluna de quantidades vier com valores negativos por causa de um estorno mal lançado, o modelo aprende que lojas às vezes vendem "menos três cafés". Nenhum algoritmo conserta isso depois. A defesa fica **antes** do treino: conferir os dados e saber exatamente quais dados foram usados.

## Um contrato para os dados

A validação funciona como um contrato: o que o arquivo precisa ter para que o resto do [[pipeline]] aceite trabalhar com ele.

::arquivo mlops/dados.py#validar

:::funcao def validar(df: pd.DataFrame) -> list[str]
Para que serve: Confere se a tabela de vendas respeita o contrato antes de virar treino.
Recebe: `df`, a tabela de vendas como um `DataFrame` do pandas (uma tabela em memória, com linhas e colunas com nome).
Devolve: uma lista de problemas, em texto. Lista vazia quer dizer "pode seguir".
Usa:
- `df[coluna]` pega uma coluna; `(df["quantidade"] <= 0)` devolve uma coluna de `True` e `False`, e `.any()` diz se há algum `True`.
- `df.isna()` marca as células vazias.
- `set(df["loja"]) - set(LOJAS)` é a diferença entre conjuntos: as lojas que apareceram e não estão na lista conhecida.
- `df["data"].dt.normalize().nunique()` conta quantos dias diferentes existem.
Cuidado: se faltar uma coluna, a função devolve só esse problema e para. As outras checagens dariam erro ao procurar a coluna que não existe.
Exemplo:
```python
import dados
dados.validar(dados.carregar())   # []
```
:::

Repare nos seis tipos de checagem, que servem para quase qualquer tabela:

| Checagem | Pergunta | No código |
|---|---|---|
| Esquema | as colunas esperadas existem? | `colunas ausentes` |
| Volume | veio uma quantidade plausível de linhas? | `poucas linhas` |
| Completude | há células vazias? | `há valores vazios` |
| Faixa | os números estão dentro do possível? | `quantidade fora da faixa` |
| Domínio | as categorias são as conhecidas? | `lojas desconhecidas` |
| Continuidade | falta algum dia, em alguma loja, no período? | `faltam N pares (dia, loja)` |

O teste do projeto estraga os dados de três jeitos e confere que a validação aponta os três:

::arquivo mlops/tests/test_mlops.py#test_validacao_aponta_cada_problema

:::biblioteca pandas (instalada pelo uv sync, dentro de mlops/)
Tabelas de dados em memória. O tipo principal é o `DataFrame`: linhas, colunas com nome e operações que valem para a coluna inteira de uma vez.

| Chamada | Recebe | Devolve |
|---|---|---|
| `pd.read_csv(caminho, parse_dates=["data"])` | o caminho do CSV e as colunas que são datas | um `DataFrame` |
| `df["coluna"]` | o nome de uma coluna | a coluna (uma `Series`) |
| `df[df["loja"] == "Loja Centro"]` | uma coluna de `True`/`False` | só as linhas em que a condição vale |
| `df.groupby(["data", "loja"])["quantidade"].sum()` | as colunas que formam os grupos | a soma de cada grupo |
| `serie.shift(7)` | quantas linhas deslocar | a mesma coluna "atrasada" 7 linhas |
| `serie.rolling(7).mean()` | o tamanho da janela | a média móvel das últimas 7 linhas |
:::

## De vendas a atributos

O modelo não recebe o CSV. Recebe [[atributo|atributos]]: colunas calculadas que ajudam a prever o [[alvo]]. Aqui, cada linha é um par (dia, loja), o alvo é `unidades` e os atributos são cinco:

::arquivo mlops/dados.py#montar_atributos

| Atributo | O que é | Por que ajuda |
|---|---|---|
| `loja_id` | 0, 1 ou 2 | cada loja tem um tamanho |
| `dia_semana` | 0 (segunda) a 6 (domingo) | domingo vende cerca de 40% menos |
| `lag_7` | a venda do mesmo dia na semana anterior | o melhor palpite simples |
| `media_7` | a média dos 7 dias anteriores | o ritmo recente |
| `media_28` | a média dos 28 dias anteriores | o nível da loja no mês |

:::atencao Vazamento do alvo
Olhe o `shift(1)` antes de cada média. Ele tira o **próprio dia** da conta. Sem ele, a média de 7 dias incluiria a venda que o modelo deveria prever, e o modelo "colaria" a resposta. No treino, o erro ficaria ótimo. Em produção, a venda de amanhã ainda não existe, e o modelo desabaria. Isso é [[vazamento do alvo]], o erro mais comum e mais caro de quem começa. A regra: todo atributo precisa ser conhecido **antes** do momento da previsão.
:::

O mesmo cuidado vale para separar os dados. Em problemas com tempo, não se embaralham as linhas: o modelo treina com o passado e é testado no futuro, como vai acontecer de verdade.

::arquivo mlops/dados.py#separar

No Café Aurora, isso dá 276 linhas de treino (de 29 de janeiro a 30 de abril), 93 de validação (maio) e 90 de teste (junho). Quase todo o mês de janeiro some, porque os primeiros 28 dias não têm histórico para a `media_28`.

## Versionar os dados com o DVC

O `vendas.csv` de hoje não é o de amanhã. Para repetir um treino, você precisa do arquivo **daquele dia**. O git não foi feito para isso: arquivos de dados grandes incham o repositório. O [[DVC]] resolve com uma divisão de trabalho: o git guarda um arquivo pequeno com a [[impressão digital]] do dado, e o dado fica num armazenamento à parte.

:::steps
--- Instale e inicie
De dentro de um repositório git:

```bash
uv tool install dvc
dvc init
```
--- Coloque o arquivo sob controle
```bash
dvc add data/vendas.csv
```

O DVC cria `data/vendas.csv.dvc`, um arquivo de texto com a impressão digital, e põe o CSV no `.gitignore`:

```yaml title="data/vendas.csv.dvc"
outs:
- md5: d2e272128ece4d0ec7e9d391dd9cba1d
  size: 286472
  hash: md5
  path: vendas.csv
```

É **esse** arquivo pequeno que vai para o git. Cada commit passa a apontar para uma versão exata dos dados.
--- Diga onde os dados ficam
Um "remoto" é o lugar onde os arquivos de verdade são guardados. Pode ser uma pasta, um disco de rede ou um bucket na nuvem:

```bash
dvc remote add -d local /caminho/para/uma/pasta
dvc push
```
--- Volte no tempo
Para recuperar os dados de um commit antigo, volte o arquivo `.dvc` com o git e peça ao DVC o conteúdo correspondente:

```bash
git checkout HASH_DO_COMMIT -- data/vendas.csv.dvc
dvc checkout
```

`dvc status` diz se o arquivo na pasta é diferente do que o `.dvc` registra.
:::

O `treinar.py` do mini-projeto usa a mesma ideia sem depender do DVC: grava, em cada treino, os 12 primeiros caracteres da impressão digital do CSV (`dados_sha256`). Se dois treinos têm o mesmo código e impressões diferentes, você já sabe por que os resultados mudaram.

## Feature store: os mesmos atributos no treino e na produção

Com um modelo e três lojas, a função `montar_atributos` basta. O problema aparece em escala, de dois jeitos:

1. **Duas contas para o mesmo atributo.** O time de dados calcula `media_7` em SQL para o treino. O time da API calcula em Python para servir. As duas contas divergem num detalhe (um inclui o dia, o outro não), e o modelo recebe em produção números que nunca viu. Isso é a [[diferença entre treino e produção]].
2. **Viagem no tempo errada.** Para treinar com o exemplo de 15 de março, você precisa do valor que o atributo tinha **em 15 de março**, e não do valor de hoje.

Uma [[feature store]] resolve os dois: os atributos são definidos uma vez, e ela entrega a versão histórica para o treino e a versão mais recente para a API. Com o Feast, a definição é um arquivo Python:

```python title="definicoes.py (exemplo com o Feast)"
from datetime import timedelta

from feast import Entity, FeatureView, Field, FileSource
from feast.types import Float32, Int64

loja = Entity(name="loja", join_keys=["loja_id"])                     # de quem são os atributos
fonte = FileSource(path="atributos.parquet", timestamp_field="data")  # onde estão, e a coluna de tempo

demanda_por_loja = FeatureView(
    name="demanda_por_loja",
    entities=[loja],
    ttl=timedelta(days=0),            # 0 = os valores não vencem
    schema=[Field(name="lag_7", dtype=Float32), Field(name="media_7", dtype=Float32),
            Field(name="media_28", dtype=Float32), Field(name="dia_semana", dtype=Int64)],
    source=fonte,
)
```

Depois de `feast init` (que cria o `feature_store.yaml` da pasta) e `feast apply`, que registra as definições, há duas formas de leitura:

```python title="as duas leituras de uma feature store"
from datetime import datetime

import pandas as pd
from feast import FeatureStore

store = FeatureStore(repo_path=".")
atributos = ["demanda_por_loja:lag_7", "demanda_por_loja:media_28"]

# Treino: "como estavam os atributos da loja 0 em 15 de março?"
pedidos = pd.DataFrame({"loja_id": [0], "event_timestamp": [datetime(2026, 3, 15)]})
print(store.get_historical_features(entity_df=pedidos, features=atributos).to_df())
#    loja_id           event_timestamp  lag_7    media_28
# 0        0 2026-03-15 00:00:00+00:00  108.0  171.821429

# Produção: copia os valores mais recentes para o banco rápido e lê na hora do pedido.
store.materialize(start_date=datetime(2026, 6, 1), end_date=datetime(2026, 7, 1))
print(store.get_online_features(features=atributos, entity_rows=[{"loja_id": 0}]).to_dict())
# {'loja_id': [0], 'media_28': [162.7857208251953], 'lag_7': [163.0]}
```

O arquivo `atributos.parquet` é a tabela que `montar_atributos` devolve, salva com `to_parquet`. O exemplo foi rodado com o Feast 0.69. Ele não faz parte do mini-projeto, porque para um modelo só a feature store seria mais uma peça para manter sem ganho. No mini-projeto, a mesma garantia vem de um jeito simples: o treino e a API chamam **a mesma função**, `dados.montar_atributos`.

## Erros comuns

- **Validar só no treino.** O dado ruim também chega em produção. A mesma validação deve rodar onde os dados entram.
- **Embaralhar dados com tempo.** Separar treino e teste ao acaso deixa o modelo treinar com junho e ser "testado" em maio. O erro medido fica otimista.
- **Versionar o dado copiando a pasta.** `vendas_final.csv`, `vendas_final2.csv`... Em um mês ninguém sabe qual treinou o quê.
- **Adotar uma feature store cedo demais.** Ela se paga quando vários modelos dividem atributos ou quando há leitura em tempo real. Antes disso, uma função compartilhada resolve.

:::exercicio Uma checagem nova no contrato
Os dados do Café Aurora cobrem de 1º de janeiro a 30 de junho de 2026. Escreva `datas_fora_do_periodo(df, inicio, fim)`:

- **Recebe** um `DataFrame` com a coluna `data` e duas datas em texto, como `"2026-01-01"` e `"2026-06-30"`.
- **Devolve** quantas linhas têm data antes do `inicio` ou depois do `fim` (`int`).

Para conferir, de dentro de `mlops/`: com os dados reais, `datas_fora_do_periodo(dados.carregar(), "2026-01-01", "2026-06-30")` dá `0`, e com o fim em `"2026-05-31"` dá `810` (as vendas de junho).
??? Dica
Comparar uma coluna de datas com um texto funciona: `df["data"] < "2026-01-01"` devolve uma coluna de `True`/`False`. O `|` junta duas condições ("ou"), cada uma entre parênteses, e `.sum()` conta os `True`.
??? Solução
```python
import pandas as pd

import dados


def datas_fora_do_periodo(df: pd.DataFrame, inicio: str, fim: str) -> int:
    fora = (df["data"] < inicio) | (df["data"] > fim)   # True onde a data está fora
    return int(fora.sum())                              # True conta como 1


bruto = dados.carregar()
print(datas_fora_do_periodo(bruto, "2026-01-01", "2026-06-30"))   # 0
print(datas_fora_do_periodo(bruto, "2026-01-01", "2026-05-31"))   # 810
```
Salve como `checagem.py` dentro de `mlops/` e rode com `uv run python checagem.py`.
:::

:::quiz
? O que o `shift(1)` evita no cálculo de `media_7`?
- Que a média fique com casas decimais demais.
+ Que a venda do próprio dia, que é o que se quer prever, entre na conta do atributo.
- Que o pandas use memória demais.
> Sem o deslocamento, o atributo carregaria a resposta. O modelo iria bem no treino e mal em produção, onde a venda de amanhã ainda não existe.

? O que vai para o git quando você usa o DVC?
- O arquivo de dados inteiro, comprimido.
+ Um arquivo pequeno com a impressão digital do dado; o dado fica num armazenamento à parte.
- Nada: o DVC substitui o git.
> O git versiona o ponteiro, e o DVC guarda e recupera o conteúdo. Cada commit aponta para uma versão exata dos dados.

? Que problema uma feature store resolve?
- O treino ficar lento por falta de GPU.
+ O treino e a produção calcularem o mesmo atributo de jeitos diferentes, e o treino usar valores que não existiam na data do exemplo.
- O modelo ocupar muito espaço em disco.
> Definir o atributo uma vez e ler dele as duas versões, a histórica e a atual, elimina as duas fontes de divergência.
:::

@@ licao experimentos-registro | Experimentos e registro de modelos com o MLflow | 15 min

Treinar um modelo é fazer tentativas: mais árvores, menos profundidade, outro atributo. Depois de vinte tentativas, a pergunta "qual foi a melhor, e com que configuração?" não tem resposta, a menos que alguém tenha anotado. O [[rastreamento de experimentos]] é essa anotação feita de forma automática. E o [[registro de modelos]] responde à pergunta seguinte: das versões que existem, **qual** está valendo?

## Primeiro, a régua

Antes de treinar qualquer coisa, defina o [[baseline]]: a solução mais simples que alguém usaria sem modelo. Para a demanda, é "amanhã vende o mesmo que no mesmo dia da semana passada", o atributo `lag_7` usado direto como previsão.

::arquivo mlops/treinar.py#erro_da_regra_simples

A medida é o [[MAE]]: em média, por quantas unidades a previsão erra. A regra simples erra 15,5 unidades por dia em maio. Esse é o número a bater. Um modelo que erra 15 não vale a manutenção; um que erra 5 muda a operação.

## O treino

::arquivo mlops/treinar.py#treinar_modelo

O modelo é uma **floresta aleatória**: centenas de árvores de decisão, cada uma treinada com uma amostra dos dados, e a previsão é a média delas. É um bom primeiro modelo para tabelas: funciona sem ajuste fino e erra de forma comportada.

:::biblioteca scikit-learn (instalada pelo uv sync, dentro de mlops/)
A biblioteca clássica de aprendizado de máquina em Python. Todo modelo tem a mesma forma de uso: `fit` aprende, `predict` prevê.

| Chamada | Recebe | Devolve |
|---|---|---|
| `RandomForestRegressor(n_estimators=200, max_depth=3, random_state=42)` | quantas árvores, a profundidade máxima de cada uma e a semente do sorteio | um modelo ainda não treinado |
| `modelo.fit(X, y)` | a tabela de atributos e a coluna do alvo | o próprio modelo, agora treinado |
| `modelo.predict(X)` | uma tabela de atributos | uma previsão por linha |
| `mean_absolute_error(y_real, y_previsto)` | os valores reais e os previstos | o MAE (`float`) |

O `random_state` fixa o sorteio interno: com a mesma semente e os mesmos dados, o modelo sai igual. Sem ele, dois treinos idênticos dariam números um pouco diferentes, e você não saberia se uma melhora veio da sua mudança ou da sorte.
:::

## Anotar cada tentativa

::arquivo mlops/treinar.py#main

O bloco `with mlflow.start_run()` abre uma **execução**. Tudo o que for registrado ali dentro fica ligado a ela:

| Chamada | O que guarda | Por quê |
|---|---|---|
| `mlflow.log_params({...})` | as escolhas: árvores, profundidade, linhas de treino, impressão digital dos dados | para repetir a tentativa |
| `mlflow.log_metrics({...})` | os resultados: MAE do modelo e da regra simples | para comparar tentativas |
| `mlflow.sklearn.log_model(...)` | o modelo treinado e um exemplo de entrada | para usar depois sem treinar de novo |

Rode duas vezes, com configurações diferentes:

```bash
uv run python treinar.py
uv run python treinar.py --arvores 300 --profundidade 6
```

```texto
execução e4fc009b | MAE validação 12.9 | regra simples 15.5 | versão registrada: 1
execução b31d3116 | MAE validação 14.0 | regra simples 15.5 | versão registrada: 2
```

O modelo mais raso (profundidade 3) foi **melhor** que o mais fundo (12,9 contra 14,0). A segunda execução mudou duas coisas, mas com 200 árvores e profundidade 6 o erro fica em 14,1: a diferença vem da profundidade. Com apenas 276 linhas de treino, árvores fundas decoram detalhes que não se repetem. Sem o registro lado a lado, você poderia ter ficado com a segunda tentativa só por ser a mais recente.

Para ver tudo no navegador:

```bash
uv run mlflow ui --backend-store-uri sqlite:///mlflow.db
```

A página lista as execuções, deixa ordenar por métrica e comparar duas lado a lado. Tudo fica em dois lugares, dentro de `mlops/`: o arquivo `mlflow.db`, um banco [[SQLite]] com parâmetros e métricas, e a pasta `mlruns/`, com os modelos. Nada vai para a nuvem.

:::atencao Tipos confiáveis
Repare no parâmetro `skops_trusted_types` do `log_model`. Abrir um arquivo de modelo pode executar código, então as versões atuais do MLflow salvam os modelos do scikit-learn num formato que só carrega os tipos que você declarou como confiáveis. A lista do mini-projeto tem um item, a estrutura interna das árvores. A regra geral vale para qualquer modelo: **só carregue arquivos de modelo de origem que você confia**. Um modelo baixado de um lugar qualquer merece o mesmo cuidado que um programa baixado de um lugar qualquer.
:::

## O registro: versões e apelidos

O `registered_model_name="demanda-cafe-aurora"` faz cada treino virar uma **versão** numerada no registro. Falta dizer qual delas vale. Para isso servem os apelidos:

::arquivo mlops/treinar.py#promover

::arquivo mlops/treinar.py#carregar_campeao

:::flow
Versão 1 | profundidade 3, MAE 12,9
Versão 2 | profundidade 6, MAE 14,0
Apelido "campeao" | aponta para a versão 1
API de previsão | carrega models:/demanda-cafe-aurora@campeao
:::

A API nunca pede "a versão 1". Pede "o campeão". Trocar o modelo em produção passa a ser mover um apelido, e voltar atrás é mover o apelido de volta e reiniciar a API, que carrega o campeão ao subir: o [[rollback]] leva segundos e não exige nova imagem nem mudança de código.

:::funcao def promover(versao: int | str, apelido: str = "campeao") -> None
Para que serve: Faz um apelido do registro apontar para uma versão do modelo.
Recebe: `versao`, o número da versão (o que o `treinar.py` imprime), e `apelido`, o nome que as aplicações usam.
Devolve: nada.
Efeitos: grava a mudança no registro (`mlflow.db`). A próxima vez que alguém carregar `models:/demanda-cafe-aurora@campeao`, recebe a versão nova.
Exemplo:
```python
import treinar
treinar.configurar_mlflow()
treinar.promover(1)
modelo = treinar.carregar_campeao()
```
:::

Um ciclo de vida comum usa dois apelidos. O modelo novo entra como `desafiante`, recebe uma parte do tráfego ou roda "em sombra" (prevê, mas a previsão não é usada, só comparada), e vira `campeao` quando prova que é melhor. É a [[implantação canário]] do módulo 14, aplicada a modelos.

:::fonte
Documentação do MLflow: [mlflow.org/docs/latest](https://mlflow.org/docs/latest/), seções *Tracking* e *Model Registry*. Os exemplos deste módulo foram rodados com o MLflow 3.18 e o scikit-learn 1.9.
:::

## Erros comuns

- **Comparar tentativas com dados diferentes.** Se o CSV mudou entre dois treinos, a diferença de MAE pode ser dos dados. Por isso a impressão digital vai junto nos parâmetros.
- **Escolher o modelo pelo erro no teste.** O conjunto de teste (junho) é a prova final e deve ser usado uma vez. Para escolher entre tentativas, use a validação (maio). Quem escolhe olhando o teste acaba com um número otimista.
- **Guardar só o melhor.** As tentativas ruins também ensinam: mostram o que já foi tentado e evitam que alguém repita o mesmo caminho.
- **Promover à mão, sem critério.** A promoção deve ser consequência de um teste que passou. É o assunto das duas próximas lições.

:::exercicio Ache a melhor execução
Depois de rodar o `treinar.py` pelo menos duas vezes, escreva `melhor_execucao()`:

- **Recebe** nada.
- **Devolve** um `dict` com `run_id` (os 8 primeiros caracteres), `profundidade` e `mae_validacao` da execução com o menor MAE de validação.

Para conferir: com as duas execuções desta lição, o resultado é a de profundidade 3, com MAE perto de 12,9.
??? Dica
`mlflow.search_runs(order_by=["metrics.mae_validacao ASC"])` devolve um `DataFrame` com uma linha por execução, já ordenado. As colunas se chamam `run_id`, `params.profundidade` e `metrics.mae_validacao`. `tabela.iloc[0]` é a primeira linha.
??? Solução
```python
import mlflow

import treinar


def melhor_execucao() -> dict:
    treinar.configurar_mlflow()                       # aponta para o mlflow.db desta pasta
    tabela = mlflow.search_runs(order_by=["metrics.mae_validacao ASC"])
    melhor = tabela.iloc[0]                           # a primeira linha: o menor erro
    return {
        "run_id": melhor["run_id"][:8],
        "profundidade": melhor["params.profundidade"],
        "mae_validacao": round(float(melhor["metrics.mae_validacao"]), 1),
    }


print(melhor_execucao())
```
Os parâmetros voltam como texto (`"3"`), porque o MLflow guarda todos assim.
:::

:::quiz
? Para que serve o baseline?
- Para deixar o treino mais rápido.
+ Para ser a régua: um modelo só vale a pena se for melhor que a solução mais simples.
- Para substituir o conjunto de teste.
> Sem a régua, um MAE de 12,9 não diz nada. Com ela, você sabe que o modelo erra 2,6 unidades a menos por dia que a regra simples.

? No mini-projeto, o modelo de profundidade 6 foi pior na validação que o de profundidade 3. Qual é a explicação mais provável?
- O MLflow registrou as métricas na ordem errada.
+ Com poucas linhas de treino, árvores mais fundas decoram detalhes que não se repetem em dados novos.
- Modelos mais fundos são sempre piores.
> Um modelo mais complexo não é um modelo melhor. A validação existe para medir isso em dados que o modelo não viu.

? Por que a API carrega `models:/demanda-cafe-aurora@campeao` em vez de uma versão fixa?
- Porque o MLflow não permite carregar versões por número.
+ Porque trocar ou reverter o modelo em produção vira mover um apelido e reiniciar a API, sem mexer no código nem construir uma imagem nova.
- Porque apelidos carregam mais rápido.
> O apelido separa "qual versão existe" de "qual versão vale". É o mesmo raciocínio de fixar o modelo de um provedor num lugar só.
:::

@@ licao qualidade-explicacao-equidade | Testes de qualidade, explicação e equidade | 16 min

O MAE de validação diz que o modelo bate a regra simples **em média**. A média esconde muita coisa. O modelo pode ser ótimo em duas lojas e ruim na terceira. Pode prever vendas negativas. Pode acertar pelos motivos errados. Esta lição mostra três perguntas que um modelo precisa responder antes de ir para produção: ele é bom o bastante, é bom para todos, e por que ele prevê o que prevê?

## Testes de qualidade do modelo

Em software, um teste confere que `soma(2, 2)` dá 4. Um modelo não tem resposta exata, então os testes conferem **propriedades**. O mini-projeto tem quatro:

::arquivo mlops/qualidade.py#testes_de_qualidade

| Teste | Tipo | O que pega |
|---|---|---|
| bate a regra simples | desempenho mínimo | um modelo que não justifica a manutenção |
| erro parecido entre as lojas | desempenho por fatia | um bom erro médio que esconde uma loja mal atendida |
| previsões dentro do possível | sanidade da saída | vendas negativas ou absurdas |
| domingo vende menos | comportamento esperado | um modelo que não aprendeu um padrão que todo gerente conhece |

Rode o laudo com os dados de junho, que o modelo nunca viu:

```bash
uv run python qualidade.py
```

```texto
[ok] bate a regra simples: MAE 11.7 contra 15.2 da regra
[ok] erro parecido entre as lojas: pior/melhor = 1.37 (limite 1.6): Loja Centro 8.5%, Loja Jardins 6.7%, Loja Praia 6.2%
[ok] previsões dentro do possível: de 74 a 221 unidades
[ok] domingo vende menos: no pior caso, a previsão de domingo é 62% da dos outros dias
```

O programa termina com [[código de saída]] 0 quando todos passam e 1 quando algum falha. É a mesma ideia do [[portão]] de avaliações do módulo 11: um número que um pipeline entende.

:::nota2026
Bibliotecas como o Deepchecks trazem dezenas de testes desse tipo prontos (integridade dos dados, diferença entre treino e teste, desempenho por fatia), com relatório. Vale conhecer, mas confira a compatibilidade antes de adotar: em dezembro de 2026, o Deepchecks 0.19 não funcionava com o scikit-learn 1.9, que é o que o mini-projeto usa. Por isso os testes aqui são escritos à mão. Você perde o relatório bonito e ganha testes que entende linha por linha.
:::

## É bom para todos? Medir por grupo

O erro geral em junho é 11,7 unidades. Separado por loja, a história é outra:

::arquivo mlops/qualidade.py#erro_por_grupo

```python title="erro por loja (de dentro de mlops/)"
import dados
import qualidade
import treinar

treino, _, teste = dados.separar(dados.montar_atributos(dados.carregar()))
modelo = treinar.treinar_modelo(treino)
resultado = qualidade.erro_por_grupo(modelo, teste)

print(round(resultado.overall, 2))            # 11.71
print(resultado.by_group.round(2).to_dict())
# {'Loja Centro': 13.96, 'Loja Jardins': 14.0, 'Loja Praia': 7.18}
print(round(resultado.ratio(), 3))            # 0.513
```

O `MetricFrame`, do Fairlearn, calcula qualquer métrica separada por grupo. O `ratio()` é a razão entre o menor e o maior valor: 1 quer dizer "todos iguais", e 0,513 parece um alerta. Mas olhe de novo: a Loja Praia vende bem menos que as outras (115 unidades por dia, contra 163 e 208). Um erro de 7 unidades numa loja que vende 115 por dia pesa tanto quanto um erro de 14 numa que vende 208. Por isso o teste do mini-projeto divide o erro pela venda média de cada loja:

::arquivo mlops/qualidade.py#erro_relativo_por_grupo

Em termos relativos, as três lojas ficam entre 6,2% e 8,5%. A diferença existe (a Loja Centro é a mais difícil de prever), mas é pequena. A lição vale para qualquer métrica por grupo: **compare o que é comparável**.

### Quando os grupos são pessoas

Com lojas, um erro desigual é um problema de operação. Quando o modelo decide sobre **pessoas** (quem recebe crédito, quem é chamado para uma entrevista, quem ganha um cupom), o erro desigual vira um problema de justiça, e em muitos países, de lei. Essa área se chama [[equidade]] (em inglês, *fairness*). O método é o mesmo que você acabou de usar, com outras métricas:

| Métrica | Pergunta | Exemplo com um modelo que aprova cupons |
|---|---|---|
| Paridade demográfica | os grupos recebem a decisão favorável na mesma proporção? | 30% dos clientes de cada bairro recebem cupom? |
| Igualdade de oportunidade | entre os que mereciam, a taxa de acerto é igual? | dos clientes que usariam o cupom, o modelo acha a mesma fração em cada bairro? |
| Chances equalizadas | os acertos **e** os alarmes falsos são iguais entre os grupos? | entre os clientes que não usariam o cupom, a fração que recebe um também é igual em cada bairro? |

Três avisos de quem trabalha com isso:

- **As métricas competem.** Em geral não dá para igualar todas ao mesmo tempo. Escolher qual importa é uma decisão do negócio e do jurídico, tomada antes de treinar.
- **Tirar a coluna não resolve.** Um modelo sem a coluna "bairro" ainda pode discriminar por CEP, por loja preferida ou por horário de compra, que carregam a mesma informação.
- **Medir é um hábito, não um evento.** A proporção entre os grupos muda com o tempo. O que foi equilibrado no lançamento pode não estar um ano depois.

O Fairlearn tem funções prontas para essas métricas (`demographic_parity_difference`, `equalized_odds_difference`) e o mesmo `MetricFrame` serve para todas.

## Por que o modelo prevê isso? Explicabilidade

Um modelo que acerta sem que ninguém saiba por quê é difícil de depurar e difícil de defender. A [[explicabilidade]] tem dois níveis.

**O modelo como um todo: quais atributos importam?** A técnica mais simples é embaralhar um atributo de cada vez e ver quanto o erro piora:

::arquivo mlops/qualidade.py#importancia_dos_atributos

```texto
Importância dos atributos (quanto o MAE piora com cada um embaralhado):
lag_7         35.50
media_28       1.99
loja_id        1.90
media_7        1.68
dia_semana     0.03
```

O resultado surpreende e ensina. O modelo vive do `lag_7`: com ele embaralhado, o erro sobe 35 unidades. E quase ignora o `dia_semana`, que parecia tão importante. Faz sentido: a venda do mesmo dia na semana passada **já carrega** o efeito do domingo. O atributo não é inútil no mundo, só é redundante para este modelo. Sem essa conta, você poderia gastar uma semana criando variações do dia da semana que não mudariam nada.

**Uma previsão específica: por que 181 unidades?** Para isso serve o [[SHAP]]. Ele parte de um valor médio e diz quanto cada atributo somou ou tirou até chegar à previsão daquele caso:

```python title="explicando uma previsão com o SHAP (de dentro de mlops/)"
import shap

import dados
import treinar

treino, _, teste = dados.separar(dados.montar_atributos(dados.carregar()))
modelo = treinar.treinar_modelo(treino)

caso = teste[dados.ATRIBUTOS].head(1)           # Loja Centro, segunda-feira, 1º de junho
explicador = shap.TreeExplainer(modelo)
contribuicoes = explicador.shap_values(caso)[0]

print("ponto de partida:", round(float(explicador.expected_value[0]), 1))
for nome, valor in zip(dados.ATRIBUTOS, contribuicoes):
    print(f"  {nome:<11} {valor:+.1f}")
print("previsão:", round(float(modelo.predict(caso)[0]), 1))
```

```texto
ponto de partida: 161.5
  loja_id     -4.6
  dia_semana  +0.3
  lag_7       +33.5
  media_7     -5.0
  media_28    -4.6
previsão: 181.0
```

Leia como um extrato: o modelo parte de 161,5 (a previsão média) e o `lag_7` de 156, um valor típico de dia útil (os domingos puxam a média do treino para baixo), soma 33,5. A loja e as médias recentes tiram cerca de 14. O total fecha em 181. A loja vendeu 167 naquele dia: o modelo errou para cima, e a explicação mostra onde olhar: a contribuição do `lag_7` foi grande demais para este caso.

Para rodar esse exemplo, instale os extras do mini-projeto: `uv sync --extra extras`.

:::atencao Explicação não é causa
O SHAP diz o que pesou **para o modelo**, e não o que causa as vendas. "O `lag_7` somou 33 unidades" não quer dizer que vender mais na semana passada faz vender mais hoje. Use a explicação para depurar o modelo e para conversar com quem é afetado por ele. Não use para tirar conclusões sobre o mundo.
:::

:::fonte
Fairlearn: [fairlearn.org](https://fairlearn.org), guia do usuário, seções *Assessment* e *Mitigation*. SHAP: Lundberg e Lee, *A Unified Approach to Interpreting Model Predictions* (2017), e a documentação em [shap.readthedocs.io](https://shap.readthedocs.io). Os exemplos foram rodados com o Fairlearn 0.15 e o SHAP 0.54.
:::

## Erros comuns

- **Aprovar pelo erro médio.** Sempre abra o erro por fatias que importam para o negócio: loja, produto, região, faixa de valor.
- **Comparar grupos de tamanhos diferentes com erro absoluto.** Foi o falso alarme desta lição. Use erro relativo, ou uma métrica que já seja uma proporção.
- **Tratar a explicação como prova.** Dois atributos muito parecidos dividem a importância entre si, e cada um parece menos importante do que é.
- **Deixar a equidade para depois do lançamento.** A escolha da métrica e dos grupos muda o que você coleta e como treina. Tem que vir antes.

:::exercicio O erro por dia da semana
O laudo mede o erro por loja. Use a mesma função para medir por **dia da semana** e descubra em que dia o modelo erra mais. Escreva `pior_dia(modelo, teste)`:

- **Recebe** o modelo treinado e a tabela de teste.
- **Devolve** uma tupla `(dia, mae)`: o número do dia da semana (0 = segunda ... 6 = domingo) com o maior MAE, e esse MAE arredondado a 1 casa.

Para conferir: com o modelo padrão e os dados de junho, o resultado é `(4, 15.8)`: a sexta-feira.
??? Dica
`qualidade.erro_por_grupo(modelo, teste, grupo="dia_semana")` devolve um `MetricFrame`. O `by_group` é uma coluna com um MAE por dia: `.idxmax()` dá o índice do maior valor e `.max()` dá o valor.
??? Solução
```python
import dados
import qualidade
import treinar


def pior_dia(modelo, teste) -> tuple[int, float]:
    por_dia = qualidade.erro_por_grupo(modelo, teste, grupo="dia_semana").by_group
    return int(por_dia.idxmax()), round(float(por_dia.max()), 1)


treino, _, teste = dados.separar(dados.montar_atributos(dados.carregar()))
modelo = treinar.treinar_modelo(treino)
print(pior_dia(modelo, teste))   # (4, 15.8)
```
O domingo, que parecia o dia difícil, não é o pior: o erro dele (10,2 unidades) fica abaixo do de quarta e do de sexta.
:::

:::quiz
? O erro médio do modelo é bom. Por que ainda vale medir o erro por loja?
- Porque o erro médio é calculado errado pelo scikit-learn.
+ Porque a média pode esconder um grupo em que o modelo vai mal.
- Porque medir por loja deixa o modelo mais rápido.
> Um modelo pode ser ótimo em duas lojas e ruim na terceira, e o número geral continuar bom. Só a medida por fatia mostra isso.

? O modelo quase ignora o atributo `dia_semana`, embora domingo venda muito menos. Por quê?
- Porque o scikit-learn não aceita atributos de 0 a 6.
+ Porque o `lag_7`, a venda do mesmo dia na semana anterior, já carrega essa informação.
- Porque domingos foram removidos do treino.
> Importância mede o que o modelo usa, dado o que ele já tem. Um atributo redundante com outro parece inútil, mesmo descrevendo algo real.

? Um modelo que decide quem recebe um cupom não usa a coluna "bairro". Isso garante que ele trata os bairros de forma igual?
- Sim: sem a coluna, o modelo não tem como distinguir os bairros.
+ Não: outras colunas, como CEP ou loja preferida, podem carregar a mesma informação.
- Sim, desde que o modelo tenha poucos atributos.
> Remover a coluna sensível não remove a informação. Para saber se há tratamento desigual, é preciso medir os resultados por grupo.
:::

@@ licao servir-monitorar | Servir o modelo e vigiar o drift | 16 min

Um modelo aprovado ainda é só um arquivo. Para ser útil, alguém precisa conseguir pedir uma previsão a ele: o sistema de compras, a escala da equipe, ou o próprio Atlas. E, a partir do momento em que ele entra em produção, começa a envelhecer. Esta lição cobre as duas metades: colocar o modelo atrás de uma API, e perceber quando o mundo mudou.

## A API de previsão

A API usa o [[FastAPI]], como a do Atlas no módulo 14. A forma é a mesma: um modelo Pydantic para o pedido, uma rota, uma resposta.

::arquivo mlops/servir.py#criar_app

:::funcao def criar_app(modelo: Any, historico: pd.DataFrame, versao: str = "local") -> FastAPI
Para que serve: Monta a API de previsão em volta de um modelo já treinado.
Recebe:
- `modelo`: qualquer objeto com o método `predict`.
- `historico`: as vendas brutas, de onde saem os atributos do dia pedido.
- `versao`: um texto que identifica o modelo. Volta em toda resposta.
Devolve: o app do FastAPI, com `GET /saude` e `POST /prever`.
Levanta: nas rotas, `HTTPException(404)` para uma loja que não existe e `HTTPException(422)` para um dia sem histórico suficiente.
Cuidado: os atributos vêm de `dados.montar_atributos`, a **mesma** função do treino. É isso que evita a [[diferença entre treino e produção]].
:::

Três decisões desse arquivo valem para qualquer modelo servido:

- **O pedido é o que quem chama sabe.** O sistema de compras sabe a loja e o dia. Não sabe o que é `lag_7`. A API calcula os atributos, com a mesma função do treino.
- **A versão do modelo volta em toda resposta.** Quando alguém reclamar de uma previsão, você sabe qual modelo a fez. É o mesmo raciocínio do `versao_prompt` nos traces do Atlas.
- **O modelo entra como parâmetro.** O teste passa um modelo treinado na hora; a produção passa o campeão do registro. É a [[injeção de dependências]] do módulo 9.

Suba a API e peça uma previsão:

```bash
uv run uvicorn servir:app --port 8002
```

```bash
curl -X POST http://localhost:8002/prever -H "Content-Type: application/json" -d '{"loja": "Loja Centro", "dia": "2026-06-30"}'
```

```json
{"loja": "Loja Centro", "dia": "2026-06-30", "unidades_previstas": 180.8, "versao_do_modelo": "treinado-agora"}
```

Repare no limite desta versão didática: a API só responde para dias que já estão no histórico, porque os atributos saem de `montar_atributos`, que monta uma linha por dia com venda registrada. Para prever um dia que ainda não aconteceu, acrescente ao histórico uma linha vazia daquele dia antes de calcular os atributos; os `shift` garantem que o valor do próprio dia não entra na conta.

Se você promoveu uma versão na lição 3, a resposta traz `"versao_do_modelo": "campeao"`. Sem registro, a API treina um modelo ao subir, para a demonstração funcionar de primeira.

### Em contêiner

Empacotar essa API segue a receita do [módulo 14](#m14-l03): uma imagem com o Python, as dependências, o código e o modelo. Um esboço, para rodar de dentro de `projeto-atlas/`:

```dockerfile title="mlops/Dockerfile (esboço)"
FROM python:3.13-slim
RUN useradd --create-home app
WORKDIR /app

# 1) Dependências primeiro: esta camada só é refeita quando a lista muda.
RUN pip install --no-cache-dir "pandas>=2.2,<3" "scikit-learn>=1.5" "mlflow>=3.18" "fairlearn>=0.12" fastapi uvicorn

# 2) Código e dados. O caminho relativo entre mlops/ e data/ é o mesmo do projeto.
COPY mlops/*.py ./mlops/
COPY data/vendas.csv ./data/vendas.csv
RUN chown -R app:app /app

USER app
WORKDIR /app/mlops
EXPOSE 8002
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8002/saude')"
CMD ["uvicorn", "servir:app", "--host", "0.0.0.0", "--port", "8002"]
```

Há uma decisão de arquitetura escondida aqui: **onde mora o modelo?**

| Opção | Como funciona | Bom para |
|---|---|---|
| Dentro da imagem | o arquivo do modelo é copiado no build; trocar de modelo é publicar outra imagem | rastreabilidade simples: uma imagem, um modelo |
| Carregado do registro | a imagem sobe e pede "o campeão" ao registro | trocar e reverter sem nova imagem (basta reiniciar) |

## Tempo real, lote e custo

Nem toda previsão precisa de uma API ligada o dia todo. A escolha do formato é a maior alavanca de custo de um modelo servido:

| Formato | Como funciona | Quando usar | Custo |
|---|---|---|---|
| Lote | um programa agendado prevê tudo de uma vez e grava numa tabela | a previsão é usada horas depois (a compra de amanhã) | o mais barato: a máquina liga, trabalha e desliga |
| Tempo real | uma API responde a cada pedido em milissegundos | alguém espera a resposta (uma tela, outro sistema) | paga pela máquina ligada, mesmo sem pedidos |
| Sem servidor | a plataforma liga uma máquina quando chega um pedido e desliga depois | tráfego baixo ou irregular | paga por uso; o primeiro pedido depois de um tempo parado demora mais |

A previsão de demanda do Café Aurora é usada uma vez por dia, de manhã. O formato certo é **lote**: um agendamento que roda às 5h, prevê as três lojas e grava o resultado. A API desta lição existe para você ver como se faz; em produção, ela seria um desperdício.

Outras alavancas, da mais simples à mais trabalhosa:

- **Dimensionar pela medida.** Um modelo de 200 árvores rasas responde em milissegundos num processador comum. GPU, aqui, seria dinheiro jogado fora.
- **Escalar com o tráfego**, e reduzir a zero quando ninguém usa.
- **Guardar previsões repetidas.** A previsão de uma loja para um dia não muda ao longo do dia: calcule uma vez.
- **Treinar em máquinas com desconto.** Treino pode ser interrompido e retomado, então aceita máquinas mais baratas que podem ser retiradas a qualquer momento.

## O modelo envelhece: drift

O modelo aprendeu o Café Aurora do fim de janeiro a abril. Se uma loja muda de endereço, um concorrente abre na esquina ou o verão chega mais cedo, os dados passam a ser outros. Isso é [[drift]]. Há dois sinais para vigiar:

| Sinal | O que mede | Quando você fica sabendo |
|---|---|---|
| Drift dos dados | a distribuição dos atributos mudou em relação ao treino? | na hora: basta olhar o que está chegando |
| Queda de desempenho | o erro subiu? | só quando a resposta certa chega (a venda de amanhã, amanhã) |

O segundo é o que importa de verdade, mas chega atrasado, e em alguns problemas demora meses (um empréstimo só "dá errado" muito depois). O primeiro é um aviso antecipado.

### PSI: medir a mudança de uma coluna

O [[PSI]] compara a distribuição de uma coluna em dois períodos. A conta cabe em quinze linhas:

::arquivo mlops/monitorar.py#psi

:::funcao def psi(referencia: pd.Series, atual: pd.Series, faixas: int = 10) -> float
Para que serve: Mede quanto os valores de `atual` se distribuem de forma diferente dos de `referencia`.
Recebe: duas colunas de números (por exemplo, `lag_7` no treino e `lag_7` no último mês) e em quantas faixas cortar.
Devolve: um `float`, zero ou maior. Zero quer dizer distribuições iguais.
Usa:
- `referencia.quantile([0.1, 0.2, ...])`, que acha os valores que cortam a referência em faixas com a mesma quantidade de linhas.
- `((coluna > baixo) & (coluna <= alto)).mean()`, a fração das linhas que cai numa faixa.
- `math.log`, o logaritmo natural (módulo 8).
Cuidado: com poucas linhas, o PSI exagera. Uma faixa que deveria ter 10% dos valores e ficou vazia por acaso já pesa muito. Use janelas com centenas de linhas.
Exemplo:
```python
monitorar.psi(treino["lag_7"], treino["lag_7"])          # 0.0
monitorar.psi(treino["lag_7"], treino["lag_7"] * 1.5)    # maior que 0,25: tudo ficou 50% maior
```
:::

Rode o monitor, que compara o período de treino com junho:

```bash
uv run python monitorar.py
```

```texto
Rede inteira, treino × mês mais recente:
  coluna   psi  drift
media_28 6.880   True
 media_7 1.556   True
   lag_7 0.144  False
unidades 0.143  False

Venda média por dia, treino -> mês mais recente:
  Loja Centro: 170 -> 163 (-4%)
  Loja Jardins: 203 -> 208 (+3%)
  Loja Praia: 112 -> 115 (+3%)
```

Leia em duas etapas. O PSI diz **que** algo mudou: as médias móveis saíram do lugar. A tabela de baixo diz **onde**: a Loja Centro está vendendo 4% menos, e as outras duas, 3% mais. As médias de 28 dias variam muito pouco dentro de cada loja, então um deslocamento pequeno já as tira das faixas originais, e o PSI dispara. É um sensor muito sensível: o alarme é verdadeiro, mas o tamanho do número não diz o tamanho do problema.

E o modelo, piorou? Em junho o erro foi 11,7, até menor que o de maio. O drift é um motivo para **olhar**, e não uma prova de que o modelo quebrou. A decisão de retreinar junta os dois sinais.

### O mesmo, com relatório: Evidently

O Evidently faz essa comparação para todas as colunas de uma vez, escolhe um teste estatístico para cada tipo de coluna e gera uma página com gráficos:

::arquivo mlops/monitorar.py#relatorio_evidently

```python title="gerando o relatório (de dentro de mlops/, com os extras instalados)"
import dados
import monitorar

treino, _, teste = dados.separar(dados.montar_atributos(dados.carregar()))
colunas = ["lag_7", "media_7", "media_28", "unidades"]
monitorar.relatorio_evidently(treino[colunas], teste[colunas], "drift.html")
```

Abra o `drift.html` no navegador. Para as colunas numéricas, o teste padrão do Evidently (Kolmogorov-Smirnov, para colunas numéricas) chega à mesma conclusão do PSI: `media_28` e `media_7` mudaram, e `lag_7` e `unidades` não. Para `media_28`, o [[p-valor]] é 0,0000003: se as duas amostras viessem da mesma distribuição, uma diferença desse tamanho seria raríssima. Junho tem só 90 linhas, menos que o recomendado na ficha do PSI: mais um motivo para ler esses números como alerta, e não como medida.

:::atencao Versões que precisam combinar
O Evidently 0.7 ainda não funciona com o pandas 3. Por isso o `pyproject.toml` do mini-projeto fixa `pandas>=2.2,<3`. Esse tipo de detalhe é o dia a dia de MLOps: as bibliotecas evoluem em ritmos diferentes, e um ambiente que instala "a versão mais nova de tudo" quebra de um dia para o outro. Fixar versões e ter testes que rodam em segundos é o que permite atualizar sem medo.
:::

:::fonte
Documentação do Evidently: [docs.evidentlyai.com](https://docs.evidentlyai.com), seção sobre *data drift* e os testes estatísticos escolhidos por padrão. O exemplo foi rodado com o Evidently 0.7.23 e o pandas 2.3.
:::

## Erros comuns

- **Monitorar só se a API está no ar.** O [[health check]] diz que o processo responde. Não diz se as respostas prestam.
- **Alarme em toda coluna.** Com 50 atributos e um limite frouxo, algum sempre dispara, e o time para de olhar. Vigie os atributos mais importantes (a lição 4 mostrou quais são) e a saída do modelo.
- **Retreinar a cada alarme.** Drift pode ser sazonal e passar sozinho. Retreinar com dados de uma semana atípica pode piorar o modelo.
- **API ligada para um uso em lote.** Se a previsão é lida uma vez por dia, um agendamento custa uma fração.

:::exercicio Um alarme de desempenho
O drift é o aviso antecipado. Escreva o sinal principal: `erro_subiu(mae_referencia, erros_recentes, tolerancia=1.2)`.

- **Recebe** o MAE medido quando o modelo foi aprovado (`float`), a lista dos erros absolutos dos últimos dias (`list[float]`) e a tolerância.
- **Devolve** `True` se a média dos erros recentes passar de `mae_referencia × tolerancia`. Com menos de 7 erros recentes, devolve `False`: é pouco para concluir.

Para conferir: `erro_subiu(11.7, [10, 12, 11, 13, 12, 11, 10])` dá `False`; `erro_subiu(11.7, [18, 20, 15, 17, 19, 16, 21])` dá `True`; `erro_subiu(11.7, [40, 50])` dá `False`.
??? Dica
São duas condições. `len(erros_recentes) < 7` resolve a primeira. A média é `sum(lista) / len(lista)`.
??? Solução
```python
def erro_subiu(mae_referencia: float, erros_recentes: list[float], tolerancia: float = 1.2) -> bool:
    if len(erros_recentes) < 7:            # menos de uma semana: ainda não dá para dizer
        return False
    media = sum(erros_recentes) / len(erros_recentes)
    return media > mae_referencia * tolerancia


print(erro_subiu(11.7, [10, 12, 11, 13, 12, 11, 10]))   # False
print(erro_subiu(11.7, [18, 20, 15, 17, 19, 16, 21]))   # True
print(erro_subiu(11.7, [40, 50]))                       # False
```
A exigência de 7 dias é a defesa contra o alarme falso de um dia atípico, como um feriado.
:::

:::quiz
? Por que a API de previsão calcula os atributos com a mesma função usada no treino?
- Para a API responder mais rápido.
+ Para o modelo receber em produção exatamente o tipo de número que viu no treino.
- Porque o FastAPI exige essa função.
> Duas implementações da mesma conta acabam divergindo num detalhe, e o modelo passa a receber valores que nunca viu daquele jeito.

? A previsão de demanda é lida uma vez por dia, de manhã. Qual formato de serviço é o mais econômico?
- Uma API em tempo real com várias máquinas sempre ligadas.
+ Um processamento em lote agendado, que prevê tudo e grava o resultado.
- Uma máquina com GPU dedicada.
> Se ninguém espera a resposta na hora, a máquina não precisa ficar ligada. Ela liga, prevê e desliga.

? O PSI de um atributo disparou, mas o erro do modelo continua igual. O que fazer?
- Retreinar imediatamente com os dados da última semana.
+ Investigar onde a mudança aconteceu e acompanhar o erro; drift é um motivo para olhar, e não uma prova de que o modelo piorou.
- Desligar o monitoramento desse atributo.
> O drift é o aviso antecipado. A decisão de retreinar junta os dois sinais: os dados mudaram, e o erro começou a subir.
:::

@@ licao treino-continuo | Treinamento contínuo e CI/CD para modelos | 14 min

O modelo vai precisar ser retreinado. Daqui a um mês haverá mais dados, daqui a um ano o cardápio terá mudado. Se retreinar depender de alguém lembrar a ordem dos comandos, vai acontecer tarde, ou errado. [[Treinamento contínuo]] é transformar a sequência "validar, treinar, testar, decidir" em um [[pipeline]] que roda sozinho, com uma regra clara: **o modelo novo só entra se for aprovado**.

## O pipeline

:::flow
Gatilho | uma agenda, um alarme de drift ou dados novos
Validar | o contrato dos dados (lição 2)
Treinar | o candidato (no mini-projeto, com as datas de corte fixas de `dados.separar`; num pipeline real, elas andam com o calendário)
Testar | o laudo de qualidade (lição 4)
Comparar | o candidato é pelo menos tão bom quanto o campeão?
Promover | o apelido "campeao" passa a apontar para ele
:::

No mini-projeto, as caixas do meio (validar, treinar, testar e comparar) são funções comuns. O gatilho fica com o orquestrador, e a promoção é um passo seu: depois de `aprovado: True`, registre com `treinar.main()` e chame `treinar.promover(versao)`.

::arquivo mlops/pipeline.py#aprovar

::arquivo mlops/pipeline.py#treino_continuo

:::funcao def aprovar(modelo, teste: pd.DataFrame, mae_do_campeao: float | None) -> tuple[bool, float, list[str]]
Para que serve: O portão do pipeline. Decide se o modelo candidato pode substituir o que está em produção.
Recebe:
- `modelo`: o candidato, recém-treinado.
- `teste`: os dados que nem ele nem o campeão viram no treino.
- `mae_do_campeao`: o erro do modelo em produção nesses mesmos dados, ou `None` se ainda não existe campeão.
Devolve: uma tupla `(aprovado, mae, motivos)`. `motivos` lista cada razão para reprovar; lista vazia quer dizer aprovado.
Usa: `qualidade.testes_de_qualidade` (os quatro testes da lição 4) e `treinar.erro_medio`.
Cuidado: são duas barreiras. Um candidato pode passar nos testes e ainda ser pior que o campeão; nesse caso, o campeão fica. E, como o portão olha esses dados a cada retreino, eles deixam de ser uma prova final "virgem"; em produção, use sempre a janela mais recente, que nenhum modelo viu.
:::

Rode:

```bash
uv run python pipeline.py
```

```texto
{'aprovado': True, 'mae': 11.71, 'motivos': []}
```

O teste do projeto confere os três caminhos: o candidato aprovado, o candidato reprovado por ser pior que o campeão, e o pipeline que para porque os dados vieram estragados:

::arquivo mlops/tests/test_mlops.py#test_pipeline_aprova_e_reprova

:::conceito Por que o portão importa mais que o treino
Retreinar automaticamente sem portão é perigoso: basta uma semana de dados ruins para um modelo pior substituir um bom, sem ninguém ver. Com o portão, o pior caso de um treino automático é "nada mudou". É a mesma lógica do portão de avaliações do Atlas: automatizar a mudança só é seguro quando a verificação também é automática.
:::

## Um orquestrador: Prefect

O `pipeline.py` roda quando você manda. Em produção, alguém precisa disparar na hora certa, tentar de novo se a leitura dos dados falhar por um motivo passageiro, guardar o registro de cada execução e avisar quando algo quebra. Esse é o trabalho de um **orquestrador**. O mini-projeto usa o Prefect, que é aberto e roda no seu computador:

::arquivo mlops/pipeline_prefect.py

O arquivo não tem lógica nova. Cada função do `pipeline.py` ganha um decorator:

| Decorator | O que acrescenta |
|---|---|
| `@task` | a função vira uma etapa com registro de início, fim e resultado |
| `@task(retries=2, retry_delay_seconds=5)` | se a etapa falhar, tenta mais duas vezes, com 5 segundos de espera |
| `@flow(name=..., log_prints=True)` | a função que chama as etapas vira um fluxo, e os `print` entram no registro |

Rode com os extras instalados:

```bash
uv sync --extra extras
uv run python pipeline_prefect.py
```

```texto
Flow run 'adamant-waxbill' - Beginning flow run 'adamant-waxbill' for flow 'treino-continuo'
Task run 'carregar_e_validar-341' - Finished in state Completed()
Task run 'treinar_candidato-8c8' - Finished in state Completed()
Task run 'aprovar-e82' - Finished in state Completed()
Flow run 'adamant-waxbill' - aprovado: True | MAE no teste: 11.7 | motivos: []
Flow run 'adamant-waxbill' - Finished in state Completed()
```

O nome da execução é sorteado, então o seu será outro. Para agendar, a última linha do arquivo mostra o caminho: `treino_continuo.serve(name="diario", cron="0 5 * * *")` deixa o fluxo rodando todo dia às 5h, com a expressão [[cron]] que você viu no módulo 14.

:::dica A lógica não depende do orquestrador
Repare que o `pipeline.py` não importa o Prefect, e é ele que os testes exercitam. O orquestrador é uma casca fina por cima. Se amanhã o time trocar o Prefect por outro (Airflow, Dagster, SageMaker Pipelines), as funções e os testes continuam iguais. É o mesmo desenho do Atlas, em que o agente não sabe se está num terminal ou numa API.
:::

## CI/CD: três esteiras

Em software, a integração contínua testa o código. Em aprendizado de máquina há três coisas mudando, e cada uma pede a sua esteira:

| Esteira | Dispara quando | O que roda | O que entrega |
|---|---|---|---|
| CI do código | um [[pull request]] mexe em `mlops/` | `uv run pytest -q` | código que passou nos testes |
| Treino contínuo | agenda, alarme ou dados novos | o pipeline desta lição | um modelo aprovado (o registro e a promoção vêm em seguida) |
| Entrega do modelo | um modelo é promovido | publicação aos poucos, com monitoramento | o modelo em produção |

A primeira é um workflow do [[GitHub Actions]] igual ao do Atlas, com outro caminho e outra pasta:

```yaml title=".github/workflows/mlops.yml (exemplo)"
name: mlops
on:
  pull_request:
    paths: ["mlops/**", "data/vendas.csv", "data/vendas.csv.dvc"]   # código OU dados: os dois mudam o modelo
  schedule:
    - cron: "0 5 * * 1"                      # toda segunda às 5h (UTC): o treino da semana

jobs:
  testes:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: mlops             # todos os comandos rodam dentro de mlops/
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v6
      - run: uv sync
      - run: uv run pytest -q

  treino:
    needs: testes                            # só treina se o código passou nos testes
    if: github.event_name == 'schedule'
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: mlops
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v6
      - run: uv sync
      - run: uv run python pipeline.py
```

Dois detalhes que só existem em projetos com dados. O `paths` inclui o **arquivo de dados**: uma mudança nele é tão capaz de quebrar o modelo quanto uma mudança no código. E a esteira de treino roda por **agenda**, e não a cada commit, porque o que a dispara é o tempo passando.

Para um modelo pequeno como este, uma máquina do GitHub basta. Treinos longos ou com GPU saem do CI e vão para um orquestrador ou para um serviço gerenciado. No AWS SageMaker, por exemplo, o equivalente é um *pipeline* com passos de processamento, treino, avaliação e uma **condição**, que só registra o modelo no *Model Registry* se a métrica passar do limite. As caixas são as mesmas do desenho no começo desta lição.

## Os níveis de maturidade

Não é preciso construir tudo de uma vez. O caminho costuma ter três degraus:

| Nível | Como é | Quando basta |
|---|---|---|
| 0 · Manual | alguém roda um notebook e copia o arquivo do modelo | um protótipo, um modelo que quase não muda |
| 1 · Pipeline automatizado | o treino é um pipeline com validação e portão; a promoção ainda tem uma aprovação humana | a maioria dos times |
| 2 · CI/CD completo | código, dados e modelo têm esteiras automáticas, com publicação aos poucos e monitoramento | muitos modelos, que mudam com frequência |

O mini-projeto tem as peças do nível 1 (validação, portão e orquestrador), mas o registro e a promoção ainda são passos manuais. Subir de nível custa manutenção, e só se paga quando a dor do nível atual é real.

:::fonte
Documentação do Prefect: [docs.prefect.io](https://docs.prefect.io). Os exemplos foram rodados com o Prefect 3.9. Sobre os níveis de maturidade, o texto do Google Cloud citado na primeira lição.
:::

## Erros comuns

- **Treino automático sem portão.** O pior erro desta lista: automatiza a piora.
- **Retreinar sempre com todos os dados.** Dados de três anos atrás podem atrapalhar mais que ajudar. Qual janela usar é uma decisão a testar, como qualquer outro parâmetro.
- **Testar o candidato e o campeão em dados diferentes.** A comparação só vale no mesmo conjunto, que nenhum dos dois viu no treino.
- **Pipeline que ninguém consegue rodar no próprio computador.** Se só funciona na nuvem, depurar leva dias. As funções puras do `pipeline.py` rodam em qualquer lugar.

:::quiz
? O que o portão do pipeline garante em um treino automático?
- Que o treino termine mais rápido.
+ Que um modelo pior nunca substitua, sozinho, o que está em produção.
- Que os dados nunca mudem.
> Com o portão, o pior resultado de um treino automático é "nada mudou". Sem ele, uma semana de dados ruins pode trocar um modelo bom por um pior.

? Por que o workflow de CI do mini-projeto também dispara quando `data/vendas.csv` muda?
- Porque o GitHub exige que arquivos CSV sejam testados.
+ Porque o modelo depende dos dados tanto quanto do código: uma mudança nos dados pode quebrá-lo.
- Para economizar minutos de CI.
> Em aprendizado de máquina, dado é parte do sistema. O que muda o comportamento precisa passar pelos testes.

? No mini-projeto, o `pipeline.py` não importa o Prefect. Qual é a vantagem?
- O pipeline roda mais rápido sem o Prefect.
+ A lógica pode ser testada como funções comuns e não fica presa a um orquestrador específico.
- O Prefect não funciona com o pytest.
> O orquestrador acrescenta agenda, novas tentativas e registro. A decisão de aprovar ou reprovar um modelo é sua, e deve ser testável sem ele.
:::
