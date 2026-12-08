# Glossário: avaliações, observabilidade e inferência (módulos 11 a 13)

## Conjunto de avaliação
sinonimos: dataset de avaliação, conjunto de casos, golden set
A lista de casos de teste usada para medir um agente: cada caso tem uma entrada e uma descrição do que conta como acerto. No Atlas, fica em `evals/casos.jsonl`.

## Avaliação de capacidade
sinonimos: avaliações de capacidade, eval de capacidade, capability eval
Avaliação de algo que o agente ainda não faz bem. Começa com taxa de acerto baixa e serve para medir o progresso. Quando passa a acertar quase sempre, o caso vira teste de regressão.

## Não determinismo
sinonimos: não determinístico, não determinística
Quando a mesma entrada pode gerar saídas diferentes a cada execução. LLMs sorteiam o próximo token, então um agente pode acertar numa tentativa e errar na seguinte.

## Codificação aberta
sinonimos: open coding
Primeira etapa da análise de erros: ler cada trace e escrever, com as suas palavras, uma nota curta sobre o primeiro problema que aparece, sem categorias prontas.

## Codificação axial
sinonimos: axial coding
Segunda etapa da análise de erros: agrupar as notas livres da codificação aberta em poucas categorias de falha, que depois podem ser contadas.

## Taxonomia de erros
sinonimos: categorias de erro, categorias de falha
A lista organizada dos tipos de falha de um sistema, com a contagem de cada um. Mostra onde vale a pena trabalhar primeiro.

## Matriz de confusão
sinonimos: falso positivo, falsos positivos, falso negativo, falsos negativos
Tabela que cruza o rótulo verdadeiro (por exemplo, de um humano) com o rótulo previsto (por exemplo, de um juiz). Mostra acertos, falsos positivos (aprovou o que devia reprovar) e falsos negativos (reprovou o que devia aprovar).

## Kappa de Cohen
sinonimos: kappa, Cohen's kappa
Medida de concordância entre dois avaliadores que desconta a concordância que aconteceria por acaso. Vai de −1 a 1: 0 é o mesmo que chutar, 1 é concordância perfeita.

## Avaliação online
sinonimos: avaliações online, online eval, online evals
Avaliação feita em produção, sobre conversas reais: por exemplo, rodar um LLM-juiz numa amostra dos traces do dia ou contar os votos de "útil / não útil" dos usuários.

## Percentil
sinonimos: percentis, p50, p90, p95, p99, mediana
O valor abaixo do qual fica uma certa porcentagem das medições. O p95 da latência é o tempo que 95% das requisições não ultrapassam. O p50 é a mediana.

## SLO
sinonimos: SLOs, objetivo de nível de serviço
Uma meta mensurável de qualidade do serviço, como "95% das respostas começam em menos de 2 segundos". Alertas e o goodput são definidos a partir dos SLOs.

## Goodput
Quantas requisições por segundo um servidor entrega **dentro** das metas de latência (os SLOs). Diferente do throughput, não conta respostas que chegaram rápido demais para uns e lentas demais para outros.

## Convenções semânticas
sinonimos: semantic conventions
Nomes padronizados, definidos pelo OpenTelemetry, para spans e atributos. As convenções de IA generativa definem nomes como `gen_ai.usage.input_tokens`, para que qualquer ferramenta entenda os traces de qualquer aplicação.

## OpenInference
Conjunto de convenções e bibliotecas de instrumentação de código aberto, criado pela Arize, para traces de aplicações com LLM. Funciona sobre o OpenTelemetry e é o formato nativo do Phoenix.

## Langfuse
Plataforma de código aberto para observabilidade de LLMs: guarda traces, custos, prompts versionados e resultados de avaliações. Pode ser usada como serviço ou instalada no seu próprio servidor.

## Phoenix
sinonimos: Arize Phoenix
Ferramenta de código aberto da Arize para ver traces e rodar avaliações de aplicações com LLM. Recebe dados no formato OpenTelemetry/OpenInference e pode rodar no seu computador.

## Painel de monitoramento
sinonimos: dashboard, dashboards, painel, painéis
Uma tela com gráficos das métricas mais importantes ao longo do tempo, como custo por dia e latência p95. Serve para ver tendências e problemas de relance.

## Transformer
sinonimos: transformers
A arquitetura de rede neural usada por praticamente todos os LLMs atuais. É formada por muitas camadas repetidas, e cada camada usa o mecanismo de atenção.

## Atenção
sinonimos: mecanismo de atenção, attention
A operação do transformer em que cada token "olha" para os tokens anteriores e decide quais são relevantes. Para isso, cada token gera vetores chamados chave (K) e valor (V).

## VRAM
sinonimos: memória da GPU
A memória que fica dentro da GPU. Os pesos do modelo e o KV cache precisam caber nela, por isso ela costuma ser o principal limite de quantos usuários um servidor atende.

## Limitado por computação
sinonimos: compute-bound
Quando o que limita a velocidade é a quantidade de contas que o processador consegue fazer por segundo. O prefill é assim: muitos tokens processados de uma vez.

## Limitado por memória
sinonimos: memory-bound, largura de banda de memória, banda de memória
Quando o que limita a velocidade é a rapidez para ler dados da memória, e não as contas em si. O decode é assim: a cada token, todos os pesos do modelo são lidos de novo.

## Precisão numérica
sinonimos: FP32, FP16, BF16, FP8, INT8, INT4
Quantos bits são usados para guardar cada número do modelo. FP16 e BF16 usam 2 bytes por parâmetro, INT8 usa 1 byte e INT4 meio byte. Menos bits ocupam menos memória, com alguma perda de qualidade.

## Modelo rascunho
sinonimos: draft model, modelo de rascunho
Um modelo pequeno e rápido que, na decodificação especulativa, "chuta" os próximos tokens para o modelo grande conferir de uma vez.

## RadixAttention
Técnica do SGLang que guarda os prefixos já processados numa árvore (radix tree). Quando um pedido novo começa igual a um anterior, o KV cache desse começo é reaproveitado.

## SGLang
Servidor de inferência de código aberto para modelos abertos, focado em alto desempenho em GPUs. É conhecido por reaproveitar prefixos com o RadixAttention.

## llama.cpp
Projeto de código aberto, em C/C++, que roda LLMs em CPUs, GPUs e Macs com pouca memória, usando modelos quantizados no formato GGUF. Inclui o `llama-server`, que expõe uma API HTTP.

## Ollama
Programa que baixa e roda modelos abertos no seu computador com um único comando, como `ollama run`. Expõe uma API local, inclusive compatível com a da OpenAI.

## GGUF
Formato de arquivo de modelos usado pelo llama.cpp e pelo Ollama. Guarda os pesos, geralmente quantizados, e as informações do tokenizador num arquivo só.

## API compatível com OpenAI
sinonimos: compatível com OpenAI, endpoint compatível com OpenAI
Uma API que aceita o mesmo formato de requisição da OpenAI (`/v1/chat/completions`). vLLM, SGLang, llama.cpp e Ollama oferecem esse formato, então trocar de servidor costuma exigir só trocar o endereço.

## API de lotes
sinonimos: batch API, Batches API, Message Batches API
Modo de enviar muitas requisições de uma vez para serem processadas sem pressa. Na API da Anthropic, custa 50% menos, e os resultados chegam em até 24 horas.

## Cache semântico
sinonimos: semantic caching, semantic cache
Guardar respostas já geradas e reutilizá-las quando chega uma pergunta **parecida**, comparando embeddings. Economiza chamadas, mas pode devolver uma resposta desatualizada ou que não serve para a pergunta nova.
