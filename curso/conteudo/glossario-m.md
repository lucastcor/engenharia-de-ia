# Termos da Linha Laranja: módulos 16 (MLOps), 17 (RAGOps e LLMOps na prática) e 18 (AgentOps)
# Cada termo começa com "## ". A linha "sinonimos:" é opcional.

## Atributo
sinonimos: atributos, feature, features, atributo do modelo
Uma coluna de entrada de um modelo de aprendizado de máquina: um número ou categoria que ajuda a prever a resposta. "Venda do mesmo dia na semana passada" é um atributo para prever a venda de hoje.

## Alvo
sinonimos: variável-alvo, target, rótulo
O que o modelo de aprendizado de máquina tenta prever. No mini-projeto do curso, o alvo é o número de unidades vendidas por uma loja em um dia.

## Baseline
sinonimos: regra simples, linha de base, baselines
A solução mais simples possível para o problema, usada como régua. Um modelo só merece ir para produção se for melhor que o baseline. Exemplo: "amanhã vende o mesmo que no mesmo dia da semana passada".

## MAE
sinonimos: erro médio absoluto, mean absolute error
A média do tamanho dos erros de uma previsão, sem olhar o sinal. Um MAE de 12 unidades quer dizer que, em média, a previsão erra por 12 unidades, para cima ou para baixo.

## Pipeline
sinonimos: pipelines, pipeline de dados, pipeline de treino
Uma sequência de etapas automáticas em que a saída de uma é a entrada da próxima, como validar dados, treinar, testar e publicar. A graça é rodar sempre igual, sem ninguém lembrar a ordem dos comandos.

## Impressão digital
sinonimos: hash, hashes, SHA-256, resumo criptográfico, impressões digitais
Um texto curto, de tamanho fixo, calculado a partir de um conteúdo. O mesmo conteúdo dá sempre a mesma impressão digital, e mudar um caractere muda tudo. Serve para saber se um arquivo mudou sem comparar o arquivo inteiro.

## DVC
sinonimos: Data Version Control
Ferramenta aberta que versiona arquivos grandes (dados e modelos) junto com o git. O git guarda um arquivo pequeno com a impressão digital, e o arquivo grande vai para um armazenamento à parte.

## Feature store
sinonimos: loja de atributos, feature stores
Um serviço que calcula, guarda e entrega os atributos dos modelos. Garante que o treino e a produção usem a mesma conta e que o treino só veja os valores que existiam na data de cada exemplo.

## Vazamento do alvo
sinonimos: target leakage, vazamento de informação do futuro, data leakage
Erro em que um atributo carrega, sem querer, informação que só existiria depois da previsão. O modelo vai muito bem no treino e mal em produção, porque em produção essa informação não existe.

## Diferença entre treino e produção
sinonimos: training-serving skew, skew de treino e produção
Quando a conta que gera os atributos no treino é diferente da conta feita em produção. O modelo recebe números que nunca viu daquele jeito e erra sem avisar.

## Rastreamento de experimentos
sinonimos: experiment tracking, tracking de experimentos
Registrar, para cada treino, os parâmetros usados, os dados, as métricas e o modelo que saiu. Serve para comparar tentativas e para conseguir repetir a que deu certo.

## MLflow
Ferramenta aberta para rastrear experimentos e manter um registro de modelos. Roda no seu computador com um arquivo SQLite, ou num servidor para o time inteiro.

## Registro de modelos
sinonimos: model registry, registro de modelo
O catálogo dos modelos treinados, com versões numeradas e apelidos como "campeão". Quem serve o modelo pede "o campeão" e recebe a versão que o time aprovou.

## Explicabilidade
sinonimos: interpretabilidade, explicabilidade de modelos
A capacidade de dizer por que um modelo deu certa resposta: quais atributos pesaram, e quanto. Serve para depurar o modelo e para justificar decisões a quem é afetado por elas.

## SHAP
sinonimos: valores SHAP, valores de Shapley
Método que reparte a previsão de um modelo entre os atributos: parte de um valor médio e diz quanto cada atributo somou ou tirou até chegar à previsão daquele caso.

## Equidade
sinonimos: fairness, justiça do modelo, equidade de modelos
A preocupação de que um modelo não trate pior um grupo de pessoas ou de casos. Na prática, começa por medir a mesma métrica separada por grupo e comparar.

## Drift
sinonimos: data drift, drift de dados, deriva dos dados, mudança de distribuição
Quando os dados que chegam em produção deixam de se parecer com os dados do treino. O modelo continua respondendo, mas as respostas pioram aos poucos, sem nenhum erro aparecer.

## PSI
sinonimos: Population Stability Index, índice de estabilidade populacional
Um número que mede quanto a distribuição de uma coluna mudou entre dois períodos. Perto de zero, nada mudou. Como regra de bolso, acima de 0,25 a coluna merece investigação.

## Treinamento contínuo
sinonimos: continuous training, treino contínuo, retreino automático
Retreinar o modelo de forma automática, por agenda ou quando um alarme dispara, e só trocar o modelo em produção se o novo passar pelos testes.

## Upsert
A operação "atualize se existe, insira se não existe". Repetir um upsert com o mesmo identificador não cria duplicata, e por isso ele é a base de pipelines que podem rodar várias vezes.

## Recall@k
sinonimos: recall em k, recall at k
Em avaliação de busca, a fração das perguntas em que o trecho certo apareceu entre os k primeiros resultados. Recall@3 de 90% quer dizer que, em 9 de cada 10 perguntas, o trecho certo estava no top 3.

## MRR
sinonimos: Mean Reciprocal Rank, posto recíproco médio
Em avaliação de busca, a média de 1 dividido pela posição do trecho certo. Vale 1 quando ele vem sempre em primeiro, 0,5 quando vem sempre em segundo, e cai para 0 quando ele não aparece.

## Feature flag
sinonimos: flag, flags, feature flags, chave de recurso
Um interruptor guardado fora do código, num arquivo ou serviço de configuração, que liga, desliga ou dosa um comportamento sem novo deploy. Serve para lançar uma mudança aos poucos e para desligá-la na hora se algo der errado.

## Teste A/B
sinonimos: testes A/B, experimento A/B, A/B test
Experimento em que parte dos usuários recebe a versão atual (A) e parte recebe a candidata (B), ao mesmo tempo. Comparar os dois grupos mostra se a mudança ajudou de verdade, com usuários reais.

## P-valor
sinonimos: p-value, valor-p, valor p
Em um teste estatístico, a chance de ver uma diferença tão grande quanto a observada se, na verdade, não houvesse diferença nenhuma. Quanto menor, mais difícil explicar o resultado só pela sorte.

## OpenRouter
Serviço que dá acesso a modelos de vários provedores com uma conta só. Alguns modelos abertos são oferecidos de graça, com limite de pedidos por dia.

## Viagem no tempo
sinonimos: time travel, time-travel debugging, depuração com viagem no tempo, replay de estado
Técnica de depuração em que você carrega o estado salvo de um ponto passado da execução e roda de novo a partir dali, com o mesmo estado e, se quiser, com uma peça consertada.

## Log estruturado
sinonimos: logs estruturados, structured logging, log em JSON
Um registro em que cada linha é um dado com campos fixos, em geral um JSON, em vez de uma frase solta. Um programa consegue filtrar, somar e agrupar essas linhas sem adivinhar o formato.

## AgentOps
As práticas para operar agentes em produção: guardar e recuperar o estado das conversas, pausar para aprovação humana, monitorar, depurar execuções que falharam e versionar o sistema inteiro.

## RAGOps
As práticas para operar a parte de busca de uma aplicação com LLM: manter o índice em dia com os documentos, medir a qualidade da busca e controlar custo e latência.
