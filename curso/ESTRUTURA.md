# Engenharia de IA — estrutura do curso

> O curso se chamava "Engenharia de Agentes" até a versão 1.1. O nome mudou porque o conteúdo cobre a engenharia de aplicações com LLMs de forma ampla, com os agentes como fio condutor. Os módulos planejados ficam em `conteudo/em-breve.md` e aparecem no mapa como estações cinzas.

> Versão 1.1 · dezembro de 2026 · público: quem nunca construiu um agente.
> Objetivo final: sair capaz de construir, avaliar, colocar em produção e **operar** uma aplicação com LLMs e agentes, do zero.
> A versão 1.1 acrescentou a Linha Laranja (MLOps, RAGOps e LLMOps na prática, AgentOps), o modo gratuito e o Caderno 11.

## 1. Como o curso foi montado

**Fontes principais (DeepLearning.AI, gratuitos):**
- *Agentic AI* (Andrew Ng): os quatro padrões, reflexão, ferramentas, avaliação, planejamento e multiagentes.
- *Agent Harness Engineering* (nov/2026): o loop, guardrails, memória e um projeto prático.
- *Building Code Agents with smolagents* e *Building Coding Agents with Tool Execution*: agentes que escrevem código e sandboxes.
- Cursos de memória:
  - *LLMs as Operating Systems: Agent Memory* (Letta)
  - *Long-Term Agentic Memory with LangGraph*
  - *Agent Memory: Building Memory-Aware Agents*
  - *Context Engineering*
- Cursos de avaliação:
  - *Evaluating AI Agents*
  - *Evaluating and Improving Agentic Applications*
- Cursos de inferência:
  - *Efficiently Serving LLMs*
  - *Fast & Efficient LLM Inference with vLLM*
  - SGLang
  - *Semantic Caching*
- Cursos de LLMOps:
  - *LLMOps*
  - *Automated Testing for LLMOps*
  - *Governing AI Agents*
  - *Safe and Reliable AI via Guardrails*

**Fontes complementares:**
- Anthropic: *Building Effective Agents*, *Effective context engineering*, *Effective harnesses for long-running agents*, *Writing tools for agents*, *How we built our multi-agent research system*.
- OpenAI: *Harness engineering*.
- LangChain: *The anatomy of an agent harness*.
- HumanLoop/Hamel Husain e Shreya Shankar sobre avaliações.
- 12-Factor Agents.
- Simon Willison (*lethal trifecta*).
- OWASP Top 10 for Agentic Applications 2026.
- OpenTelemetry GenAI semantic conventions.
- Especificações MCP 2026-07-28 e A2A v1.0.
- Documentação de vLLM e SGLang.
- Repositórios abertos (smolagents, Letta, mem0, LangGraph, PydanticAI, Phoenix, Langfuse).

**Projeto-guia:** o curso inteiro constrói o **Atlas**, um agente de pesquisa para uma rede fictícia de cafeterias (Café Aurora).
- O Atlas consulta documentos, faz SQL nas vendas, calcula e guarda memória.
- Também revisa o próprio relatório, trabalha em equipe e tem API, servidor MCP, testes e avaliações.
- O código completo está em `projeto-atlas/` e cada módulo acrescenta uma peça.

## 2. Princípios didáticos

1. **Um termo novo por vez, sempre explicado.** Todo jargão tem tooltip de glossário (`[[termo]]`) e uma analogia do dia a dia.
2. **Ver antes de codar.** Cada conceito central tem um diagrama ou widget interativo.
3. **Código real e testado.** Os trechos vêm do `projeto-atlas`, que tem testes rodando sem gastar tokens.
4. **Passo a passo com pastas.** Cada arquivo aparece no lugar certo da árvore do projeto.
5. **Checar entendimento.** Cada lição termina com um quiz curto com explicação da resposta.
6. **Escrever à mão, não copiar.** Cada função importante tem uma ficha (o que recebe, o que devolve, o que usa), cada biblioteca é explicada no primeiro uso e cada lição com código tem um exercício "faça na mão" com dicas e solução escondidas. Os cadernos do laboratório repetem os exercícios com testes automáticos.
7. **Honestidade sobre custo e limites.** Cada técnica vem com "quando não usar".

## 3. Módulos e lições

| # | Módulo | Lições | Peça do Atlas |
|---|---|---|---|
| 00 | Boas-vindas e mapa | Bem-vindo · O mínimo de Python e terminal · Preparando o ambiente | `pyproject.toml`, `.env` |
| 01 | Fundamentos de LLMs | O que é um LLM · Tokens e janela de contexto · A API de mensagens · Modelos, custo e streaming · Saída estruturada | `config.py`, `llm.py` |
| 02 | O que é um agente | De chatbot a agente: autonomia · Workflows × agentes · Os 4 padrões · Quando NÃO usar agente · Anatomia: modelo + harness | — |
| 03 | Prompt e engenharia de contexto | Prompts que funcionam · O que entra na janela · Prompt caching · Prompts como código | `prompts/*.md` |
| 04 | Reflexão | Por que refletir · Feedback externo · Rubricas e o crítico · Mão na massa: avaliador-otimizador | `workflows.refinar_relatorio` |
| 05 | Ferramentas (tool use) | O que é tool use · O loop do agente do zero · Desenhando boas ferramentas · Ferramentas do Atlas · Tool Runner e ferramentas de servidor · MCP | `tools/`, `agente.py`, `servidor_mcp.py` |
| 06 | Workflows e planejamento | Os 5 workflows · Roteamento · Planejamento em JSON e em código · Executando planos com segurança | `workflows.rotear` |
| 07 | Multiagentes | Quando vale a pena · Orquestrador-trabalhadores · Padrões de comunicação e A2A · Armadilhas | `equipe.py` |
| 08 | Memória | Tipos de memória · Curto prazo e compactação · Longo prazo · RAG essencial · Consolidação e context rot | `contexto.py`, `memoria.py`, BM25 |
| 09 | Harness engineering | Agente = modelo + harness · Guardrails e injeção · Humano no circuito · Orçamentos e parada · Agentes de longa duração, Skills e AGENTS.md | `guardrails.py`, `AGENTS.md` |
| 10 | Agentes de código | Código como ferramenta universal · Sandboxes · Mão na massa: mini agente de código · Como funcionam os agentes de código profissionais | `exemplos/08_mini_agente_codigo.py` |
| 11 | Avaliações (evals) | Por que avaliar · Análise de erros · Avaliadores em código e LLM-juiz · Calibrando o juiz · pass@k × pass^k e trajetórias · Evals no CI | `evals/` |
| 12 | Observabilidade | Traces e spans · OpenTelemetry GenAI e ferramentas · Métricas que importam | `tracing.py` |
| 13 | Inferência rápida e eficiente | Prefill e decode · TTFT, TPOT e throughput · KV cache e prefix caching · Quantização, especulação e batching · Servindo modelos abertos · Otimizando seu agente | — |
| 14 | LLMOps e produção | O ciclo LLMOps · API com FastAPI e SSE · Docker e configuração · Versionamento e CI/CD · Segurança e governança · Gateways, fallback e execução durável | `api.py`, `Dockerfile`, `Makefile` |
| 15 | Projeto final passo a passo | Visão geral e pastas · Fundação · O núcleo · Camadas de cima · Qualidade e próximos passos | projeto inteiro |
| 16 | MLOps: quando o modelo é seu | O ciclo MLOps · Dados: validar, versionar e servir atributos · Experimentos e registro com MLflow · Testes de qualidade, explicação e equidade · Servir o modelo e vigiar o drift · Treinamento contínuo e CI/CD | `mlops/` (mini-projeto à parte) |
| 17 | RAGOps e LLMOps na prática | Banco vetorial com o Chroma e pipeline de dados · Avaliando a busca · Cache semântico · Gateway de LLM · Versões de prompt e teste A/B · Guardrails de entrada e de saída · Latência de ponta a ponta | `vetores.py`, `ingestao.py`, `cache_semantico.py`, `gateway.py`, `experimentos.py`, `filtros.py`, `evals/avaliar_busca.py` |
| 18 | AgentOps | Estado persistente · Viagem no tempo · Vários usuários · Painel de monitoramento · Aprovação assíncrona · Versionar e implantar | `checkpoints.py`, `aprovacoes.py`, `painel.py`, `versao.py` |
| L | Laboratório | Como usar os cadernos · 11 cadernos Jupyter, com exercícios e saídas gravadas | `notebooks/*.ipynb` |
| A | Apêndices | Glossário · Referências · Roteiro de estudos · Comparativo de frameworks · Bibliotecas do curso · Python que aparece no curso · Mapa de competências | — |

O módulo 0 tem ainda a lição "Estudar sem gastar", com os três níveis de custo: sem chave, com um modelo aberto e gratuito (`llm_aberto.py`) e com a chave paga gastando o mínimo.

**Widgets interativos planejados:**
- Simulador do loop do agente (M02/M05)
- Tokenizador aproximado (M01)
- Calculadora de custo (M01/M13)
- Régua de autonomia (M02)
- Explorador de padrões de workflow (M06)
- Composição da janela de contexto (M03/M08)
- Passo a passo prefill/decode e KV cache (M13)
- Calculadora de latência (M13)
- Laboratório de avaliação com matriz de confusão e pass^k (M11)
- Interruptores da tríade letal (M09)
- Explorador do projeto, estilo IDE (M15)

## 4. Revisão da estrutura contra as práticas de dezembro de 2026

Cada prática atual foi conferida para ver onde é coberta. A última coluna mostra o que mudou na estrutura após a revisão.

| Prática / tendência (dez/2026) | Onde entra | Ajuste feito após a revisão |
|---|---|---|
| Engenharia de **contexto** como sucessora da engenharia de prompt | M03 L02, M08 | O M03 foi renomeado para "Prompt e engenharia de contexto". Foi incluída a lição "O que entra na janela". |
| **Harness engineering** como disciplina (OpenAI, Anthropic, LangChain, DLAI) | M02 L05, M09 inteiro | Ganhou um módulo próprio, em vez de ficar dentro de "produção". |
| "Comece simples": workflows antes de agentes | M02 L02–L04, M06 | Foi incluída a lição "Quando NÃO usar agente". |
| Desenho de ferramentas como interface agente-computador (ACI) | M05 L03 | Lição dedicada. A lição de MCP explica a especificação 2026-07-28 (núcleo sem estado e extensões). |
| MCP sob a AAIF/Linux Foundation; A2A v1.0 | M05 L06, M07 L03 | — |
| Agent Skills (SKILL.md, revelação progressiva) e AGENTS.md | M09 L05 | O projeto ganhou um `AGENTS.md` real. |
| Agentes de longa duração (lista de features, arquivo de progresso, git) | M09 L05 | — |
| Compactação e edição de contexto; *context rot* | M08 L02, L05 | — |
| Memória com consolidação (ADD/UPDATE/DELETE), memória em arquivos, "sonhar" | M08 L05 | — |
| Evals: análise de erros → juízes binários → calibração (TPR/TNR) | M11 L02–L04 | A ordem segue o método da comunidade: erros primeiro, métricas depois. |
| **pass^k** para confiabilidade de agentes | M02 L04, M11 L05 | — |
| Separar evals de capacidade e de regressão; 20–50 casos para começar | M11 L01, L06 | — |
| OpenTelemetry GenAI (ainda em "Development"), Langfuse/Phoenix | M12 L02 | O status experimental é avisado. |
| Segurança: tríade letal, Regra dos Dois, OWASP Agentic Top 10 2026 | M09 L02, M14 L05 | — |
| Humano no circuito com aprovação por ferramenta | M09 L03 | Implementado no Atlas (`precisa_aprovacao`). |
| Execução durável e retomada (Temporal, LangGraph, workflows) | M14 L06 | — |
| Inferência: prefill/decode, PagedAttention, prefix caching, especulação, FP8/INT4 | M13 | — |
| Cache semântico e roteamento por modelo (custo) | M13 L06, M06 L02 | — |
| Raciocínio adaptativo e controle de esforço nos modelos de 2026 | M01 L04 | O código usa `output_config.effort`, sem `temperature` nem prefill. |
| Saídas estruturadas garantidas por esquema | M01 L05 | — |
| Frameworks: LangGraph 1.x, PydanticAI, Claude Agent SDK, OpenAI Agents SDK, Mastra, ADK 2.0, MS Agent Framework | Apêndice | O comparativo diz quando adotar um framework e quando escrever o harness à mão, que é o que o curso faz para ensinar. |
| Agentes gerenciados (loop e sandbox hospedados pelo provedor) | M14 L06, Apêndice | Citados como próximo passo, porque reduzem o código que você mantém. |

**Conclusão da revisão:** a estrutura cobre os quatro padrões clássicos, os workflows de produção, contexto e memória modernos, harness, avaliação rigorosa, observabilidade, inferência e LLMOps. A ordem vai do conceito ao código e do simples ao complexo. Cada módulo acrescenta uma peça testada ao mesmo projeto.

## 5. A Linha Laranja (versão 1.1)

A versão 1.0 parava no projeto final. A 1.1 acrescenta três módulos sobre operação, organizados pelos três blocos usuais de programas profissionais da área. O apêndice "Mapa de competências" cruza cada competência com a lição que a cobre e diz o que o curso só apresenta em conceito.

| Bloco | Módulo | Como foi construído |
|---|---|---|
| MLOps | 16 | Um mini-projeto à parte (`projeto-atlas/mlops/`): previsão de demanda por loja com os dados de vendas do Café Aurora. Ferramentas abertas, tudo local: pandas, scikit-learn, MLflow, Fairlearn, SHAP, Evidently, Prefect. DVC, Feast e o mapa de equivalência com o AWS SageMaker aparecem como exemplo e conceito. |
| LLMOps e RAGOps | 17 | Peças novas no Atlas, todas com teste offline. A avaliação da busca e o cache rodam sem chamar o modelo. O Chroma entra como exemplo, usando o mesmo pipeline de ingestão. |
| AgentOps | 18 | Peças novas no Atlas: checkpoints, viagem no tempo, isolamento entre usuários, painel, aprovação assíncrona e manifesto de versão. Os equivalentes no LangGraph e no LangChain foram conferidos rodando os trechos. |

Regras seguidas nos módulos novos:

- **Nenhum arquivo existente do Atlas mudou de forma.** As peças novas são arquivos novos, para não deslocar os trechos de código que as lições antigas mostram por número de linha. As exceções foram correções apontadas numa revisão técnica (a trava da memória por arquivo, a estimativa de tokens e o prompt do crítico) e uma linha na fábrica, para o modo gratuito.
- **Tudo o que é citado foi rodado.** Saídas de terminal, números de exemplos e soluções de exercícios vieram de execuções reais. As versões das bibliotecas usadas estão escritas nas lições.
- **Custo zero por padrão.** Nenhuma lição da Linha Laranja exige chave de API nem conta em nuvem.

**Widgets:** os módulos novos usam os blocos de fluxo, árvore, passos e colunas. Não foram criados widgets interativos novos.
