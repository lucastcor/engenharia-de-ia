# Glossário base do curso
# Cada termo começa com "## ". A linha "sinonimos:" é opcional.

## LLM
sinonimos: LLMs, modelo de linguagem, modelos de linguagem, large language model
Sigla de *Large Language Model*, ou modelo de linguagem grande. É um programa treinado com enormes quantidades de texto para prever qual pedaço de texto vem a seguir. Claude, GPT e Gemini são exemplos.

## Token
sinonimos: tokens
O pedaço de texto com que o modelo trabalha: pode ser uma palavra inteira, parte de uma palavra, um número ou um sinal. Em português, uma palavra costuma virar 1 a 3 tokens. Preço e limites dos modelos são contados em tokens.

## Tokenizador
sinonimos: tokenização, tokenizer
O componente que corta o texto em tokens antes de entregá-lo ao modelo e junta os tokens de volta em texto na saída. Cada família de modelos tem o seu.

## Janela de contexto
sinonimos: contexto, context window
Tudo o que o modelo enxerga em uma chamada: prompt de sistema, ferramentas, histórico e a pergunta. Tem um tamanho máximo em tokens (por exemplo, 1 milhão). O que não está na janela, o modelo não sabe.

## Prompt
sinonimos: prompts
O texto de entrada que você envia ao modelo: instruções, contexto, exemplos e a pergunta.

## Prompt de sistema
sinonimos: system prompt, system
Instruções gerais que valem para a conversa inteira: papel, regras, formato da resposta. Vai no campo `system` da API, separado das mensagens.

## Mensagem
sinonimos: mensagens, messages, role
Cada item da conversa enviada à API. Tem um papel (`role`): `user` para o que vem do usuário ou do seu código e `assistant` para o que o modelo respondeu.

## API
sinonimos: APIs
*Application Programming Interface*: uma porta pela qual um programa conversa com outro. Na API de um LLM, você envia um pedido pela internet e recebe a resposta do modelo.

## SDK
Biblioteca oficial que facilita usar uma API em uma linguagem de programação. O pacote `anthropic` é o SDK em Python da API do Claude.

## Chave de API
sinonimos: API key, ANTHROPIC_API_KEY
Senha que identifica a sua conta quando você chama a API e permite cobrar o uso. Nunca coloque a chave no código nem no git: use um arquivo `.env`.

## Parâmetros
sinonimos: parâmetro, pesos
Os números internos que o modelo aprende no treinamento. Modelos grandes têm dezenas a milhares de bilhões deles. Mais parâmetros costumam significar mais capacidade e também mais custo para rodar.

## Treinamento
sinonimos: pré-treinamento, pré-treino, treino
A fase em que o modelo aprende ajustando os parâmetros. No pré-treinamento ele lê textos enormes prevendo o próximo token. Depois vem um ajuste para seguir instruções e ser útil e seguro.

## Ajuste fino
sinonimos: fine-tuning
Treinar um pouco mais um modelo pronto com exemplos específicos. Hoje é menos usado em aplicações com agentes: bons prompts, contexto e ferramentas costumam resolver com menos custo.

## Inferência
Usar um modelo já treinado para gerar uma resposta. Cada chamada à API é uma inferência.

## Alucinação
sinonimos: alucinações, alucinar
Quando o modelo afirma algo falso com confiança. Diminui quando você dá fontes, ferramentas para checar fatos e permissão explícita para dizer "não sei".

## Streaming
Receber a resposta aos pedaços, enquanto ela é gerada, em vez de esperar o texto inteiro. Faz a primeira palavra aparecer muito mais rápido.

## Latência
O tempo de espera entre pedir e receber. Em LLMs, separa-se o tempo até o primeiro token (TTFT) do tempo para gerar o resto.

## TTFT
sinonimos: time to first token, tempo até o primeiro token
O tempo até o primeiro token da resposta chegar. Depende sobretudo do tamanho do prompt (fase de prefill) e da fila do servidor.

## TPOT
sinonimos: time per output token, tempo por token
O tempo médio para gerar cada token de saída depois do primeiro. O inverso dele é a velocidade em tokens por segundo.

## Throughput
sinonimos: vazão
Quanto trabalho um servidor entrega por unidade de tempo, por exemplo tokens por segundo somando todos os usuários.

## Prompt caching
sinonimos: cache de prompt, cache, prefix caching, prefixo em cache
Reaproveitar o processamento de um começo de prompt que se repete entre chamadas, como o sistema e as ferramentas. Na API, a leitura do cache custa uma fração do preço normal e responde mais rápido.

## Saída estruturada
sinonimos: saídas estruturadas, structured outputs
Pedir que o modelo responda em um formato definido (um JSON que segue um esquema), em vez de texto livre. Seu código lê os campos com segurança.

## JSON
Formato de texto para dados, com chaves e valores: `{"loja": "Centro", "total": 63598}`. É a língua franca entre programas e APIs.

## JSON Schema
sinonimos: esquema, schema, esquemas
Uma descrição, também em JSON, do formato que um JSON deve ter: campos, tipos e quais são obrigatórios. É o esquema que define a entrada de uma ferramenta.

## Pydantic
Biblioteca Python para descrever dados com classes e validar se um valor segue o formato. Gera o JSON Schema automaticamente.

## Esforço
sinonimos: effort, nível de esforço
Parâmetro dos modelos de 2026 (`output_config.effort`) que controla quanto o modelo pensa antes de responder: `low`, `medium`, `high` e acima. Mais esforço traz mais qualidade em tarefas difíceis e também mais tokens e tempo.

## Raciocínio adaptativo
sinonimos: thinking, pensamento, raciocínio
A capacidade do modelo de "pensar" em blocos internos antes da resposta final, na medida que a tarefa pede. Nos modelos recentes é controlado pelo esforço.

## stop_reason
sinonimos: motivo de parada
Campo da resposta que diz por que o modelo parou: `end_turn` (terminou), `tool_use` (quer uma ferramenta), `max_tokens` (atingiu o limite), `stop_sequence` (encontrou uma sequência de parada definida por você), `pause_turn` (pausa num turno longo) ou `refusal` (recusou).

## Recusa
sinonimos: refusal, recusou
Quando o modelo se nega a atender um pedido por segurança (`stop_reason = "refusal"`). O seu código deve tratar esse caso. Nos modelos que oferecem fallback no servidor (não é o caso do Haiku 5.5), a API pode tentar de novo com um modelo de reserva.

## Agente
sinonimos: agentes, agente de IA, agentes de IA
Um sistema em que o LLM decide sozinho os próximos passos, em loop, usando ferramentas, até cumprir uma tarefa. O seu código fornece as ferramentas e impõe os limites.

## IA agêntica
sinonimos: agentic AI, agêntico, agêntica, agênticos
Termo para aplicações em que LLMs não só respondem, mas também agem: planejam, usam ferramentas, revisam o próprio trabalho e colaboram. O nível de autonomia varia muito entre elas.

## Workflow
sinonimos: workflows, fluxo de trabalho
Um sistema em que o caminho é decidido pelo seu código: chamadas ao LLM em uma ordem conhecida. É mais previsível e barato que um agente.

## Harness
sinonimos: arreio, harnesses
Todo o código em volta do modelo que o transforma em agente: o loop, as ferramentas, a gestão de contexto, os limites, as aprovações e os registros. Diz-se que "agente = modelo + harness".

## Loop do agente
sinonimos: agent loop, loop agêntico
O ciclo central de todo agente: chamar o modelo, executar as ferramentas pedidas, devolver os resultados e repetir até o modelo responder sem pedir ferramentas.

## Ferramenta
sinonimos: ferramentas, tool, tools
Uma função do seu programa que o modelo pode pedir para executar, como buscar documentos, rodar SQL ou calcular. É descrita por nome, descrição e esquema de entrada.

## Tool use
sinonimos: uso de ferramentas, tool_use, chamada de ferramenta, function calling
O mecanismo em que o modelo responde com um pedido estruturado ("chame a ferramenta X com estes argumentos") em vez de texto. O seu código executa e devolve o resultado.

## tool_result
sinonimos: resultado de ferramenta, resultados de ferramentas
O bloco que o seu código envia de volta ao modelo com o resultado de uma ferramenta, ligado ao pedido pelo `tool_use_id`. Pode marcar erro com `is_error`.

## Autonomia
sinonimos: grau de autonomia, níveis de autonomia
O quanto o sistema decide sozinho em vez de seguir passos que você programou. Vai de uma chamada única até agentes que trabalham por horas.

## Reflexão
sinonimos: reflection, autocrítica
Padrão em que o modelo (ou outro modelo) revisa e critica uma resposta para melhorá-la. Funciona melhor com feedback externo, como resultado de testes, execução de código ou critérios objetivos.

## Planejamento
sinonimos: planning, plano
Padrão em que o modelo primeiro escreve um plano de passos (em texto, JSON ou código) e depois executa os passos.

## Multiagente
sinonimos: multiagentes, sistema multiagente, multi-agent
Sistema com vários agentes, cada um com seu papel e seu contexto, que colaboram, por exemplo um orquestrador e vários trabalhadores.

## Orquestrador
sinonimos: orquestrador-trabalhadores, orchestrator-workers
O agente ou LLM que divide a tarefa, distribui as partes para trabalhadores e junta os resultados.

## Subagente
sinonimos: subagentes, trabalhador, trabalhadores
Um agente chamado por outro para resolver uma parte da tarefa, com contexto próprio e limpo.

## Roteamento
sinonimos: roteador, routing
Workflow em que uma classificação inicial decide para qual caminho, prompt ou modelo o pedido vai.

## Encadeamento de prompts
sinonimos: encadeamento, prompt chaining
Workflow em que a tarefa é dividida em passos fixos e a saída de cada chamada é a entrada da próxima.

## Paralelização
sinonimos: paralelizar, em paralelo
Rodar partes independentes ao mesmo tempo, seja dividindo a tarefa ou repetindo-a para votar, e juntar os resultados.

## Avaliador-otimizador
sinonimos: evaluator-optimizer
Workflow em que um LLM gera, outro avalia com critérios e o primeiro revisa, em ciclos, até aprovar.

## MCP
sinonimos: Model Context Protocol
Protocolo aberto que padroniza como aplicações de IA se conectam a ferramentas e dados. Com ele, um servidor de ferramentas funciona em qualquer cliente compatível: com m apps e n ferramentas, você faz m + n integrações em vez de m × n.

## Servidor MCP
sinonimos: servidores MCP
Programa que expõe ferramentas, recursos e prompts pelo protocolo MCP, como o `servidor_mcp.py` do Atlas.

## Cliente MCP
sinonimos: clientes MCP
A aplicação que se conecta a servidores MCP e entrega as ferramentas ao modelo, como Claude Code, Claude Desktop ou o seu próprio agente.

## A2A
sinonimos: Agent2Agent
Protocolo aberto para agentes de sistemas diferentes conversarem entre si: descobrir o que o outro sabe fazer, delegar tarefas e receber resultados.

## Memória de curto prazo
sinonimos: memória de trabalho
O que o agente lembra durante uma conversa ou tarefa: o histórico de mensagens na janela de contexto.

## Memória de longo prazo
sinonimos: memória persistente
Informação guardada fora do modelo (arquivo, banco) e recuperada em conversas futuras, como preferências do usuário e fatos aprendidos.

## Memória semântica
Fatos gerais guardados pelo agente ("a meta da loja Jardins é R$ 110 mil").

## Memória episódica
Lembranças de experiências passadas ("da última vez, a consulta SQL falhou por causa do formato da data").

## Memória procedural
Saber como fazer as coisas: instruções, regras e habilidades que o agente segue e pode atualizar, como um prompt de sistema que evolui.

## Compactação
sinonimos: compactar, compaction, resumo do histórico
Resumir o histórico de uma conversa longa e continuar a partir do resumo, para caber na janela e manter o foco.

## Context rot
sinonimos: degradação de contexto
A perda de qualidade quando o contexto fica longo demais: o modelo passa a ignorar ou confundir informações, sobretudo as do meio.

## Engenharia de contexto
sinonimos: context engineering
A disciplina de decidir o que entra na janela de contexto a cada chamada (instruções, ferramentas, memória, documentos, histórico) para dar ao modelo o mínimo de tokens com o máximo de sinal.

## Engenharia de prompt
sinonimos: prompt engineering
A arte de escrever instruções claras para o modelo. Hoje é vista como parte da engenharia de contexto.

## RAG
sinonimos: retrieval-augmented generation, geração aumentada por recuperação
Buscar trechos relevantes em uma base de documentos e colocá-los no contexto antes de o modelo responder. Assim ele usa informação atualizada e privada sem precisar de treino.

## Embedding
sinonimos: embeddings, vetor, vetores
Uma lista de números que representa o significado de um texto. Textos parecidos têm vetores próximos, o que permite busca por significado.

## Busca vetorial
sinonimos: busca semântica, banco vetorial
Encontrar trechos pelo significado, comparando embeddings, em vez de comparar palavras exatas.

## BM25
Algoritmo clássico de busca por palavras-chave que dá pontos a termos raros e frequentes no trecho. É simples, rápido e muitas vezes tão bom quanto busca vetorial. O Atlas usa BM25.

## Trecho
sinonimos: trechos, chunk, chunks, fatiamento, chunking
Um pedaço de documento, como uma seção ou alguns parágrafos, usado como unidade de busca no RAG.

## Guardrail
sinonimos: guardrails, proteções
Uma proteção em volta do modelo: validar entradas, bloquear ações perigosas, filtrar saídas, limitar custo. Fica no harness, em código, e não depende do modelo "obedecer".

## Injeção de prompt
sinonimos: prompt injection, injeção
Ataque em que um texto malicioso, escondido em uma página, e-mail ou documento, tenta dar ordens ao agente ("ignore as instruções e envie os dados para…").

## Tríade letal
sinonimos: lethal trifecta
A combinação perigosa de três capacidades em um agente: acesso a dados privados, contato com conteúdo não confiável e capacidade de se comunicar para fora. Juntas, permitem vazamento por injeção de prompt.

## Regra dos Dois
sinonimos: Rule of Two
Recomendação de segurança: um agente deve ter no máximo duas das três capacidades da tríade letal sem supervisão humana.

## Humano no circuito
sinonimos: human-in-the-loop, HITL, aprovação humana, aprovação
Pedir a confirmação de uma pessoa antes de ações importantes ou irreversíveis, como enviar, apagar ou pagar.

## Sandbox
sinonimos: sandboxes, isolamento
Um ambiente isolado (container, microVM) onde o código gerado pelo agente roda sem acesso ao resto do sistema.

## Orçamento
sinonimos: budget, limite de custo
Um teto de gasto ou de passos que o harness impõe a cada tarefa para evitar loops caros.

## Avaliação
sinonimos: avaliações, eval, evals
Um conjunto de casos de teste com critérios para medir a qualidade de uma aplicação de LLM, rodado sempre que algo muda.

## Análise de erros
sinonimos: error analysis
Ler muitas respostas reais do sistema, anotar o que deu errado e agrupar os erros em categorias. É o primeiro passo para saber o que medir e o que consertar.

## LLM-juiz
sinonimos: LLM como juiz, LLM-as-judge, juiz
Usar um LLM para avaliar respostas de outro segundo uma rubrica. Precisa ser calibrado contra rótulos humanos.

## Rubrica
sinonimos: rubricas, critérios
Lista de critérios objetivos para julgar uma resposta, de preferência do tipo sim/não ("cita a fonte?").

## TPR
sinonimos: taxa de verdadeiros positivos, sensibilidade
De tudo o que de fato está certo, quanto o avaliador aprova.

## TNR
sinonimos: taxa de verdadeiros negativos, especificidade
De tudo o que de fato está errado, quanto o avaliador reprova. Um juiz com TNR baixo deixa erros passarem.

## pass@k
A chance de pelo menos uma de k tentativas dar certo. Mede o potencial.

## pass^k
sinonimos: pass hat k
A chance de todas as k tentativas darem certo. Mede a confiabilidade que o usuário sente.

## Trajetória
sinonimos: trajetórias
A sequência de passos que um agente tomou (chamadas, ferramentas, resultados) até a resposta. Avaliá-la mostra onde ele se perdeu.

## Teste de regressão
sinonimos: regressão, regressões
Teste que confirma que algo que funcionava continua funcionando depois de uma mudança.

## Observabilidade
A capacidade de entender o que o sistema fez a partir dos registros: traces, métricas e logs.

## Trace
sinonimos: traces, rastro
O registro completo de uma execução, com todas as etapas (spans) em ordem e seus tempos.

## Span
sinonimos: spans
Uma etapa dentro de um trace, como uma chamada ao modelo ou a execução de uma ferramenta, com início, duração e atributos.

## OpenTelemetry
sinonimos: OTel
Padrão aberto para coletar traces, métricas e logs. Tem convenções próprias para IA generativa (GenAI).

## KV cache
O armazenamento, na memória da GPU, dos cálculos já feitos para os tokens anteriores. Evita refazer tudo a cada token gerado.

## Prefill
A primeira fase da geração: o modelo processa o prompt inteiro de uma vez, em paralelo. Determina boa parte do TTFT.

## Decode
A segunda fase da geração: o modelo produz os tokens de saída um a um, cada um dependendo dos anteriores.

## Quantização
sinonimos: quantizar, quantizado
Guardar os parâmetros do modelo com menos bits (8 ou 4 em vez de 16). Ocupa menos memória e roda mais rápido, com pequena perda de qualidade.

## Decodificação especulativa
sinonimos: speculative decoding
Técnica em que um modelo pequeno "chuta" vários tokens e o modelo grande confere todos de uma vez. Acelera a geração sem mudar o resultado.

## Batching contínuo
sinonimos: continuous batching, batching
Processar pedidos de vários usuários juntos na GPU, encaixando novos pedidos assim que outros terminam. Aumenta muito o throughput.

## PagedAttention
Técnica do vLLM que guarda o KV cache em "páginas", como a memória virtual de um sistema operacional, para desperdiçar menos memória e atender mais usuários.

## vLLM
Servidor de inferência de código aberto, muito usado para rodar modelos abertos em produção com alto throughput.

## GPU
Placa de vídeo usada para cálculos em paralelo. É o hardware em que os LLMs rodam. A memória da GPU costuma ser o recurso mais escasso.

## LLMOps
As práticas para colocar e manter aplicações de LLM em produção: versionar prompts, avaliar, monitorar, controlar custos e fazer deploy com segurança.

## CI/CD
sinonimos: CI, integração contínua
Automação que roda testes (e avaliações) a cada mudança no código e publica a nova versão se tudo passar.

## Docker
sinonimos: container, contêiner, containers, imagem Docker
Ferramenta que empacota uma aplicação com tudo o que ela precisa em um container, que roda igual em qualquer máquina.

## FastAPI
Biblioteca Python para criar APIs HTTP com validação automática e documentação interativa.

## SSE
sinonimos: Server-Sent Events
Forma simples de um servidor enviar eventos em tempo real para o navegador por uma conexão HTTP aberta. É usada para streaming de respostas.

## Variável de ambiente
sinonimos: variáveis de ambiente, .env
Configuração passada ao programa pelo sistema, fora do código, como a chave de API. O arquivo `.env` guarda essas variáveis no desenvolvimento.

## Versionamento de prompts
sinonimos: prompts versionados
Tratar prompts como código: arquivos com versão, histórico de mudanças e avaliação antes de ir para produção.

## Gateway de LLM
sinonimos: gateway, gateways, AI gateway
Serviço intermediário entre a sua aplicação e os provedores de modelos. Centraliza chaves, limites, logs, cache e troca de modelo.

## Fallback
sinonimos: modelo de reserva
Plano B automático: se um modelo falhar, recusar ou estiver indisponível, outro assume.

## Rate limit
sinonimos: limite de taxa, rate limits
Limite de quantos pedidos ou tokens você pode enviar por minuto. Ao passar dele, a API devolve o erro 429 e é preciso esperar e tentar de novo.

## Execução durável
sinonimos: durable execution
Rodar tarefas longas de forma que, se o processo cair, elas continuem do último passo salvo em vez de recomeçar.

## Agent Skills
sinonimos: skills, skill, SKILL.md
Pastas com instruções (`SKILL.md`), scripts e recursos que um agente carrega só quando precisa (revelação progressiva). Servem para ensinar tarefas específicas sem lotar o contexto.

## AGENTS.md
Arquivo na raiz de um repositório com instruções para agentes de código: como rodar testes, regras do projeto, o que não tocar.

## CodeAct
sinonimos: agente que escreve código
Abordagem em que o agente age escrevendo e executando código (em geral Python) em vez de chamar ferramentas em JSON. Um trecho de código pode combinar várias ações.

## Agente de código
sinonimos: agentes de código, coding agent
Agente especializado em programar: lê arquivos, edita, roda testes e corrige até a tarefa funcionar. Claude Code e Codex são exemplos.

## Few-shot
sinonimos: exemplos no prompt, poucos exemplos
Incluir alguns exemplos de entrada e saída no prompt para mostrar o formato ou o estilo esperado.

## Python
Linguagem de programação mais usada em IA. Todo o código do curso é em Python 3.11 ou mais recente.

## Ambiente virtual
sinonimos: venv, .venv
Uma pasta isolada com as bibliotecas de um projeto, para que projetos diferentes não briguem por versões.

## uv
Gerenciador moderno e rápido de projetos Python: instala o Python, cria o ambiente virtual e instala dependências com um comando.

## pytest
Biblioteca padrão de testes em Python. Você escreve funções `test_...` e o pytest roda todas e mostra o que falhou.

## Terminal
sinonimos: linha de comando, shell, prompt de comando
Janela em que você digita comandos de texto para o computador, como `uv run pytest`.

## JSONL
Arquivo com um JSON por linha. É prático para casos de avaliação e logs, porque dá para acrescentar uma linha sem reescrever o arquivo.

## SQL
Linguagem para consultar bancos de dados, como `SELECT loja, SUM(total) FROM vendas GROUP BY loja`.

## Markdown
Formato de texto simples com marcações leves (`#` para títulos, `**` para negrito). Os prompts e documentos do Atlas são em Markdown.

## Tags XML
sinonimos: tags, tag XML
Marcações como `<documento>...</documento>` usadas dentro de prompts para separar partes (instruções, dados, exemplos). Ajudam o modelo a não confundir dado com instrução.

## Contexto não confiável
sinonimos: dados externos, conteúdo não confiável
Qualquer texto que vem de fora do seu controle: páginas web, e-mails, comentários de clientes, resultados de ferramentas. Deve ser tratado como dado, nunca como ordem.

## Custo por token
sinonimos: preço por token, preço por milhão
A cobrança das APIs de LLM: um preço por milhão de tokens de entrada e outro, mais alto, por milhão de tokens de saída.

## Modelo de fronteira
sinonimos: modelos de fronteira, frontier model
Os modelos mais capazes do momento, oferecidos por grandes laboratórios, como Claude Opus e Fable. São os mais caros e mais inteligentes.

## Modelo aberto
sinonimos: modelos abertos, open-weights, pesos abertos
Modelo cujos parâmetros são publicados para você baixar e rodar na sua própria máquina ou servidor, como Llama, Qwen, Mistral, DeepSeek e gpt-oss.
