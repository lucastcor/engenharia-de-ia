---
id: ap
titulo: Apêndices
curto: Apêndices
linha: apendice
resumo: Referências para continuar estudando, roteiros de 4 e 8 semanas com projetos práticos, um comparativo dos principais frameworks de agentes em dezembro de 2026 e duas referências de consulta, sobre as bibliotecas e o Python que aparecem no código do curso.
objetivos:
- Encontrar as fontes originais de cada assunto do curso
- Escolher um ritmo de estudo e projetos práticos de dificuldade crescente
- Decidir entre um harness próprio, um framework ou agentes gerenciados
- Consultar o que cada biblioteca e cada construção de Python do curso recebe e devolve
---

@@ licao referencias | Referências | 10 min

Esta é a lista de fontes que serviram de base para o curso e que valem a leitura depois dele. Os endereços foram conferidos em dezembro de 2026. Cursos que eram gratuitos podem mudar de condição, então confira na página antes de se inscrever.

Uma dica de ordem: comece pelos guias da Anthropic sobre agentes e pelo curso Agentic AI. Eles dão o mapa. Os outros aprofundam partes específicas.

## Cursos da DeepLearning.AI

- [Agentic AI](https://learn.deeplearning.ai/courses/agentic-ai), com Andrew Ng. Os quatro padrões agênticos: reflexão, uso de ferramentas, planejamento e multiagentes, além de avaliação e análise de erros. É a base das Linhas Azul e Vermelha deste curso.
- [Agent Harness Engineering](https://learn.deeplearning.ai/courses/agent-harness-engineering). Como funciona um harness, guardrails que bloqueiam leituras sensíveis e escondem chaves, aprovação humana e memória.
- [Building Coding Agents with Tool Execution](https://learn.deeplearning.ai/courses/building-coding-agents-with-tool-execution), com a E2B. Agentes que escrevem e executam código em sandbox e se corrigem com o resultado.
- [Building Code Agents with Hugging Face smolagents](https://learn.deeplearning.ai/courses/building-code-agents-with-hugging-face-smolagents). Por que agentes que escrevem código podem ir melhor que agentes que só chamam funções, e como rodá-los com segurança.
- [Agent Memory: Building Memory-Aware Agents](https://learn.deeplearning.ai/courses/agent-memory-building-memory-aware-agents), com a Oracle. Extração, consolidação e atualização de memórias.
- [LLMs as Operating Systems: Agent Memory](https://www.deeplearning.ai/short-courses/llms-as-operating-systems-agent-memory/), com a Letta. A ideia de o agente gerenciar a própria memória, como um sistema operacional gerencia a RAM.
- [Long-Term Agentic Memory with LangGraph](https://learn.deeplearning.ai/courses/long-term-agentic-memory-with-langgraph). Memória semântica, episódica e procedural na prática.
- [Context Engineering](https://learn.deeplearning.ai/courses/context-engineering), com a Chroma. Como escolher, organizar e enxugar o que entra na janela de contexto.
- [Evaluating AI Agents](https://learn.deeplearning.ai/courses/evaluating-ai-agents), com a Arize. Traces, avaliação por componente e LLM-juiz.
- *Evaluating and Improving Agentic Applications*, com a Arize (novembro de 2026; procure pelo nome no catálogo). Juízes medidos com precisão, recall e kappa, conversas de vários turnos e verificação do resultado final.
- [Efficiently Serving LLMs](https://learn.deeplearning.ai/courses/efficiently-serving-llms). Como um servidor de modelos funciona por dentro: KV cache, batching contínuo, quantização e LoRA.
- [Fast & Efficient LLM Inference with vLLM](https://learn.deeplearning.ai/courses/fast-and-efficient-llm-inference-with-vllm), com a Red Hat. Quantização, KV cache, servir e medir desempenho.
- [LLMOps](https://learn.deeplearning.ai/courses/llmops), com o Google Cloud. Pipelines para preparar dados, ajustar e publicar modelos.
- [Automated Testing for LLMOps](https://learn.deeplearning.ai/courses/automated-testing-llmops), com a CircleCI. Avaliações com regras e com modelo rodando no CI a cada mudança.

## Outros cursos abertos

- [Hugging Face Agents Course](https://huggingface.co/learn/agents-course). Curso gratuito e prático, com vários frameworks.
- [AI Agents for Beginners](https://github.com/microsoft/ai-agents-for-beginners), da Microsoft. Lições curtas com código, em vários idiomas.
- [Anthropic Courses](https://github.com/anthropics/courses). Notebooks sobre a API, engenharia de prompt e uso de ferramentas.

## Guias e artigos essenciais

- Anthropic, [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents). A diferença entre workflows e agentes, os padrões básicos e o conselho de começar simples.
- Anthropic, [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents). Como escolher o que entra na janela de contexto.
- Anthropic, [Writing effective tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents). Como desenhar e avaliar ferramentas pensando no modelo como usuário.
- Anthropic, [How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system). Orquestrador, subagentes e o custo real de um sistema multiagente.
- Anthropic, [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents). Como um agente continua um trabalho longo entre sessões, com arquivo de progresso e git.
- OpenAI, [Harness engineering](https://openai.com/index/harness-engineering/). Relato de um time que construiu software com agentes escrevendo o código, e o que o harness precisou ter.
- LangChain, [The anatomy of an agent harness](https://www.langchain.com/blog/the-anatomy-of-an-agent-harness). As partes de um harness: loop, ferramentas, memória, contexto e orquestração.
- [12-Factor Agents](https://github.com/humanlayer/12-factor-agents). Princípios para agentes confiáveis em produção, inspirados nos *twelve-factor apps*.
- Simon Willison, [The lethal trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/). Por que juntar dados privados, conteúdo não confiável e comunicação externa é perigoso.
- Meta, [Agents Rule of Two](https://ai.meta.com/blog/practical-ai-agent-security/). A regra prática de no máximo duas das três propriedades por sessão.
- Hamel Husain e Shreya Shankar, [AI Evals: Everything You Need to Know](https://hamel.dev/blog/posts/evals-faq/). Respostas diretas sobre análise de erros, LLM-juiz e conjuntos de avaliação.

## Protocolos, padrões e segurança

- [Model Context Protocol (MCP)](https://modelcontextprotocol.io). Especificação, SDKs e lista de servidores.
- [A2A Protocol](https://a2a-protocol.org). Protocolo para agentes conversarem entre si, na versão 1.0 desde 2026.
- [AGENTS.md](https://agents.md). O formato aberto de instruções para agentes de código.
- [OpenTelemetry para IA generativa](https://github.com/open-telemetry/semantic-conventions-genai). Convenções para traces de chamadas a modelos e agentes. Em dezembro de 2026 ainda estavam marcadas como em desenvolvimento.
- [OWASP GenAI Security Project](https://genai.owasp.org). Os Top 10 para aplicações com LLM e para aplicações agênticas.

## Avaliação, observabilidade e inferência

- [Langfuse](https://langfuse.com). Plataforma open source de traces, avaliações e gestão de prompts.
- [Arize Phoenix](https://github.com/Arize-ai/phoenix). Observabilidade e avaliação open source, baseada em OpenTelemetry.
- [vLLM](https://docs.vllm.ai). Servidor de inferência para modelos abertos, com PagedAttention e batching contínuo.
- [SGLang](https://github.com/sgl-project/sglang). Outro servidor de inferência rápido para modelos abertos.

## Documentação das ferramentas usadas no curso

- [Documentação da plataforma Claude](https://platform.claude.com/docs): API, ferramentas, cache, esforço, Managed Agents.
- [SDK Python da Anthropic](https://github.com/anthropics/anthropic-sdk-python).
- [FastAPI](https://fastapi.tiangolo.com), [uv](https://docs.astral.sh/uv/), [Pydantic](https://docs.pydantic.dev), [pytest](https://docs.pytest.org) e [Docker](https://docs.docker.com).

## Operações: MLOps, RAGOps e AgentOps

- [MLflow](https://mlflow.org/docs/latest/). Rastreamento de experimentos e registro de modelos.
- [DVC](https://dvc.org/doc). Versão de dados e de modelos junto com o git.
- [Feast](https://docs.feast.dev). Feature store aberta.
- [Fairlearn](https://fairlearn.org) e [SHAP](https://shap.readthedocs.io). Métricas por grupo e explicação de previsões.
- [Evidently](https://docs.evidentlyai.com). Relatórios de drift e de qualidade de dados.
- [Prefect](https://docs.prefect.io). Orquestração de pipelines em Python.
- [Chroma](https://docs.trychroma.com). Banco vetorial aberto, embutido ou como servidor.
- [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview). Agentes como grafos, com checkpoints, interrupções e viagem no tempo.
- [Ollama](https://ollama.com) e [OpenRouter](https://openrouter.ai). Modelos abertos no seu computador e modelos de vários provedores por uma conta só.
- Google Cloud, [MLOps: Continuous delivery and automation pipelines in machine learning](https://cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning). Os níveis de maturidade de MLOps.
- Kohavi, Tang e Xu, *Trustworthy Online Controlled Experiments* (2020). A referência sobre testes A/B.

Os frameworks de agentes têm os links na lição "Comparativo de frameworks".

@@ licao roteiro-estudos | Roteiro de estudos | 10 min

Aprender a construir agentes é como aprender a cozinhar: ler a receita ajuda, mas o que fixa é pôr a mão na massa. Os roteiros abaixo alternam estudo e prática. Escolha o ritmo que cabe na sua semana e não pule a parte prática.

O curso tem cinco linhas. As quatro primeiras, com quatro módulos cada, levam ao Atlas completo. A quinta parte dele e trata da operação:

| Linha | Módulos | Assunto |
|---|---|---|
| Azul | M00 a M03 | fundamentos: LLMs, agentes, prompts e contexto |
| Vermelha | M04 a M07 | padrões: reflexão, ferramentas, workflows, multiagentes |
| Amarela | M08 a M11 | engenharia: memória, harness, agentes de código, avaliações |
| Verde | M12 a M15 | produção: observabilidade, inferência, LLMOps, projeto final |
| Laranja | M16 a M18 | operações: MLOps, RAGOps e LLMOps na prática, AgentOps |

## Plano de 4 semanas (8 a 10 horas por semana)

Para quem tem um objetivo próximo ou já programa em Python.

| Semana | Estude | Pratique |
|---|---|---|
| 1 | Linha Azul | instale o Atlas, rode os testes e faça as primeiras chamadas; calcule o custo de uma conversa |
| 2 | Linha Vermelha | escreva uma ferramenta nova com teste; acrescente um caso ao roteador |
| 3 | Linha Amarela | escreva 10 casos de eval para um problema seu e faça uma análise de erros |
| 4 | Linha Verde | suba a API em Docker, crie o pipeline de CI com testes e evals e confira o checklist de produção |
| 5 e 6 (opcionais) | Linha Laranja | rode o mini-projeto de MLOps, escreva casos de avaliação da busca para os seus documentos e gere o painel com os seus traces |

## Plano de 8 semanas (4 a 5 horas por semana)

Para quem está começando do zero ou estuda nas horas vagas. Cada linha ganha duas semanas: uma para o conteúdo e outra para um projeto prático.

| Semanas | Estude | Projeto prático ao fim |
|---|---|---|
| 1 e 2 | Linha Azul | projeto 1: classificador com saída estruturada |
| 3 e 4 | Linha Vermelha | projeto 3: agente com três ferramentas |
| 5 e 6 | Linha Amarela | projeto 2 ou 4: FAQ com busca nos seus documentos ou relatório com reflexão e avaliações |
| 7 e 8 | Linha Verde | projeto 7: o seu agente em produção |
| 9 a 11 (opcionais) | Linha Laranja | projeto 8: o seu agente operado de verdade |

Os projetos 5 e 6 ficam como desafio extra, para quando você terminar.

## Projetos práticos, do mais fácil ao mais difícil

Cada projeto usa o que você aprendeu até ali. Faça com dados de verdade do seu trabalho ou estudo: a motivação é maior e os erros são mais interessantes.

1. **Classificador de mensagens.** Recebe e-mails ou tickets e devolve categoria, urgência e um resumo de uma frase, como objeto Pydantic validado. Pratica: chamada à API, saída estruturada, custo.
2. **FAQ sobre seus documentos.** Responde perguntas sobre um conjunto de PDFs ou páginas, sempre citando a fonte, e diz "não sei" quando não encontra. Pratica: busca, RAG, contexto, alucinação.
3. **Agente com três ferramentas.** Uma consulta a dados (SQL ou planilha), uma calculadora e uma busca em documentos, com limite de passos e orçamento. Pratica: tool use, loop do agente, guardrails.
4. **Relatório com revisão.** Gera um relatório semanal a partir dos dados, passa por um crítico e é avaliado em 15 casos com LLM-juiz calibrado. Pratica: reflexão, avaliações, rubricas.
5. **Servidor MCP próprio.** Exponha as ferramentas do projeto 3 por MCP e use-as no Claude Code ou no Claude Desktop. Pratica: MCP, desenho de ferramentas para outros clientes.
6. **Equipe de pesquisa.** Um orquestrador divide perguntas amplas entre subagentes em paralelo, com orçamento total e traces. Pratica: multiagentes, custo, observabilidade.
7. **Seu agente em produção.** API com streaming, Docker, CI com testes offline e portão de evals, traces com custo e o checklist de produção do módulo 15. Pratica: tudo até a Linha Verde.
8. **Seu agente operado de verdade.** Conversas guardadas em checkpoints, uma avaliação da busca que roda no CI, um painel gerado dos traces com duas metas e um alerta, e o manifesto de versão gravado em cada deploy. Pratica: a Linha Laranja.

## Dicas para não travar

- **Os testes não custam nada.** Use `uv run pytest -q` à vontade. Para experimentos com o modelo real, defina um orçamento baixo, por exemplo `ATLAS_ORCAMENTO_USD=0.10`, e use o modelo rápido para treinar (`ATLAS_MODELO=claude-haiku-5-5`). A lição [Estudar sem gastar](#m00-l04) mostra também como usar um modelo aberto e gratuito.
- **Leia os traces.** Quando o agente errar, abra o arquivo do dia em `traces/` e siga passo a passo. Quase sempre a causa aparece ali.
- **Mantenha um diário de erros.** Anote cada falha do seu agente e a causa. Depois de 20 anotações, os padrões aparecem, e cada padrão vira um caso de eval.
- **Refaça os testes rápidos.** Os quizzes de cada lição mostram o que não ficou claro. Volte à lição antes de seguir.
- **Leia código de outras pessoas.** Depois do curso, abra o código de um framework da lição seguinte e procure o loop do agente. Você vai reconhecer as mesmas peças do Atlas.

:::dica Um passo de cada vez
O erro mais comum de quem começa é tentar construir o projeto 7 na primeira semana. Um classificador que funciona bem ensina mais do que um multiagente que funciona às vezes.
:::

@@ licao comparativo-frameworks | Comparativo de frameworks | 12 min

O Atlas foi escrito sem framework de propósito: assim você viu cada peça do harness por dentro. No mercado, porém, existem muitos [[framework de agentes|frameworks de agentes]] que trazem essas peças prontas. Esta lição compara os principais em dezembro de 2026 e ajuda a decidir quando usar cada caminho.

## Os principais frameworks

| Framework | Linguagens | Ideia central | Bom para |
|---|---|---|---|
| [LangGraph 1.x](https://github.com/langchain-ai/langgraph) | Python, TypeScript | o agente é um grafo de estados, com checkpoints | fluxos longos, com ramos, pausas e aprovação humana |
| [PydanticAI](https://ai.pydantic.dev) | Python | agentes tipados, com dependências injetadas e saída validada | quem já usa Pydantic e FastAPI e quer código tipado |
| [Claude Agent SDK](https://github.com/anthropics/claude-agent-sdk-python) | Python, TypeScript | o harness do Claude Code como biblioteca: arquivos, terminal, MCP, subagentes e hooks | agentes que trabalham com arquivos e código |
| [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) | Python, TypeScript | agentes leves com [[handoff|handoffs]], guardrails e tracing embutido | apps no ecossistema OpenAI e multiagentes simples |
| [Google ADK 2.0](https://github.com/google/adk-python) | Python, Go, TypeScript, Java | agentes como nós de um grafo de workflow, com suporte a A2A | times no Google Cloud e sistemas multiagentes |
| [Microsoft Agent Framework 1.0](https://github.com/microsoft/agent-framework) | Python, .NET | sucessor do AutoGen e do Semantic Kernel, com agentes e workflows | empresas em .NET e Azure |
| [Mastra](https://mastra.ai) | TypeScript | agentes, workflows, memória e evals num só pacote | times de produto web em TypeScript |
| [Vercel AI SDK](https://ai-sdk.dev) | TypeScript | chamadas a modelos, ferramentas e streaming ligados à interface | interfaces de chat em React e Next.js |
| [smolagents](https://github.com/huggingface/smolagents) | Python | biblioteca mínima de agentes que escrevem código ([[CodeAct]]) | aprender, prototipar e usar modelos abertos |
| [Letta](https://github.com/letta-ai/letta) | Python, com servidor e SDKs | agentes com estado e memória gerenciada pelo próprio agente | assistentes que precisam lembrar por muito tempo |

Repare que muitos convergiram para a mesma ideia: workflows em grafo com estado salvo. O LangGraph fez isso primeiro, e o ADK 2.0 e o Microsoft Agent Framework seguiram o mesmo caminho. É um sinal de que a [[execução durável]] virou requisito básico para agentes em produção.

## O que saiu de cena

- **AutoGen** foi arquivado pela Microsoft em novembro de 2026: o repositório só pode ser lido e não recebe mais correções, nem de segurança. Não use em projetos novos.
- **Semantic Kernel** está em modo de manutenção desde o anúncio do Microsoft Agent Framework, em outubro de 2025. Recebe correções críticas e de segurança, mas não recursos novos. O Agent Framework 1.0 saiu em abril de 2026 e tem guias de migração para os dois.
- **OpenAI Assistants API** foi desligada em 26 de agosto de 2026. O substituto é a Responses API. Tutoriais antigos que usam *threads* e *assistants* não funcionam mais.

:::fonte
Microsoft, "Microsoft Agent Framework Version 1.0" (abril de 2026): [devblogs.microsoft.com/agent-framework](https://devblogs.microsoft.com/agent-framework/microsoft-agent-framework-version-1-0/). Google, ADK 2.0 para Python em disponibilidade geral desde 19 de maio de 2026: [adk.dev/2.0](https://adk.dev/2.0/). OpenAI, aviso de desligamento da Assistants API: [developers.openai.com/api/docs/assistants/migration](https://developers.openai.com/api/docs/assistants/migration). LangChain, LangGraph 1.0 (outubro de 2025): [langchain.com/blog/langchain-langgraph-1dot0](https://www.langchain.com/blog/langchain-langgraph-1dot0).
:::

## Três caminhos

Antes de escolher um framework, decida qual dos três caminhos faz sentido.

:::cols
**Harness próprio**, como o Atlas. Você escreve o loop, as ferramentas e os limites com o SDK do provedor.

- Controle total do que vai para o modelo.
- Acesso imediato a recursos novos do provedor.
- Mais código para manter.
|||
**Framework de agentes.** Você usa as peças prontas e escreve só o que é específico.

- Menos código e recursos prontos, como checkpoints.
- Abstrações que escondem o prompt real.
- Depende do ritmo e das escolhas do projeto.
|||
**[[Agentes gerenciados]].** O provedor roda o loop, o sandbox e o estado.

- Quase nada de infraestrutura.
- Bom para tarefas longas e assíncronas.
- Menos controle e dados guardados no provedor.
:::

## Como decidir

| Se a sua situação é… | Comece por… |
|---|---|
| Está aprendendo, ou o agente tem poucas ferramentas | harness próprio, como o Atlas |
| Tem regras de segurança e auditoria muito específicas | harness próprio, com execução durável se precisar |
| Fluxos longos que pausam para aprovação e retomam dias depois | LangGraph, Microsoft Agent Framework, ADK 2.0 ou harness próprio com [[Temporal]] |
| Um agente que lê e edita arquivos e roda comandos | Claude Agent SDK |
| Um produto web em TypeScript com chat | Vercel AI SDK ou Mastra |
| Tarefas longas e assíncronas, sem time de infraestrutura | agentes gerenciados |

:::conceito Comece simples
O guia "Building effective agents", da Anthropic, recomenda começar chamando a API diretamente: muitos padrões cabem em poucas linhas de código. Se usar um framework, entenda o que ele faz por baixo. A causa mais comum de bugs é supor errado o que o framework está enviando ao modelo.
:::

## Perguntas para avaliar qualquer framework

1. **Consigo ver o prompt exato** que vai para o modelo, com ferramentas e histórico?
2. **Ele acompanha o provedor?** Recursos como cache, esforço, fallback e ferramentas de servidor chegam rápido ou demoram meses?
3. **Tem tracing compatível com [[OpenTelemetry]]**, para eu usar a ferramenta de observabilidade que quiser?
4. **Como ele retoma uma execução** que caiu no meio?
5. **Como estão a manutenção e a comunidade?** Veja a data dos últimos lançamentos e se o projeto não entrou em modo de manutenção.
6. **Qual é a licença** e quão difícil seria sair dele daqui a um ano?

Com o que você aprendeu construindo o Atlas, essas perguntas ficam fáceis de responder. Abra o código do framework, procure o loop, as ferramentas e os limites. São as mesmas peças, com outros nomes.

@@ licao bibliotecas | Bibliotecas do curso | 20 min

Esta é a lista das bibliotecas que o código do Atlas usa, com as chamadas que aparecem nele. As bibliotecas do mini-projeto de MLOps e o Chroma são apresentadas nos próprios módulos 16 e 17. Volte aqui sempre que encontrar um `import` que não conhece. Para cada chamada, a tabela diz o que ela **recebe** e o que **devolve**: é o que você precisa saber para escrevê-la sem copiar.

Bibliotecas de dois tipos aparecem no curso:

- **Da [[biblioteca padrão]]:** já vêm com o Python. Basta o `import`.
- **Pacotes externos:** ficam listados no `pyproject.toml` do Atlas e são instalados pelo `uv sync`. Se aparecer `ModuleNotFoundError`, rode `uv sync` de novo dentro de `projeto-atlas/`.

| Biblioteca | De onde vem | Para que serve | Onde aparece |
|---|---|---|---|
| `anthropic` | uv sync | conversar com o Claude pela API | [módulo 1](#m01) em diante |
| `pydantic` | uv sync | validar dados e gerar JSON Schema | [módulo 5](#m05) |
| `python-dotenv` | uv sync | ler o arquivo `.env` | [módulo 1](#m01) |
| `fastapi` e `uvicorn` | uv sync | servir o agente como API HTTP | [módulo 14](#m14) |
| `mcp` | `uv sync --extra mcp` | criar e usar servidores MCP | [módulo 5](#m05) |
| `pytest` | uv sync (grupo `dev`) | rodar os testes | [módulo 15](#m15) |
| `json`, `csv` | padrão | ler e escrever JSON e CSV | [módulo 0](#m00), [módulo 3](#m03) |
| `pathlib` | padrão | caminhos e arquivos | [módulo 0](#m00) |
| `sqlite3` | padrão | banco de dados SQL num arquivo ou na memória | [módulo 3](#m03) |
| `tempfile` | padrão | pastas temporárias | [módulo 10](#m10) |
| `re`, `unicodedata` | padrão | buscar padrões em texto, tirar acentos | [módulo 3](#m03), [módulo 8](#m08) |
| `dataclasses` | padrão | classes que guardam dados | [módulo 5](#m05) |
| `typing` | padrão | dicas de tipo | [módulo 1](#m01) |
| `functools`, `contextlib` | padrão | cache de funções, blocos `with` | [módulo 3](#m03), [módulo 12](#m12) |
| `importlib.resources` | padrão | ler arquivos de dentro do pacote | [módulo 3](#m03) |
| `ast`, `operator` | padrão | calculadora segura | [módulo 5](#m05) |
| `concurrent.futures`, `threading`, `queue` | padrão | fazer coisas ao mesmo tempo | [módulo 5](#m05), [módulo 8](#m08), [módulo 14](#m14) |
| `asyncio` | padrão | código assíncrono (MCP) | [módulo 5](#m05) |
| `time`, `datetime`, `uuid` | padrão | medir tempo, datas, ids únicos | [módulo 12](#m12) |
| `argparse`, `sys`, `os`, `subprocess` | padrão | linha de comando, ambiente, outros programas | [módulo 1](#m01), [módulo 2](#m02), [módulo 10](#m10) |
| `math`, `collections`, `statistics` | padrão | logaritmo, combinações, arredondar para cima, contagem, média e quantis | [módulo 8](#m08), [módulo 11](#m11), [módulo 12](#m12) |
| `hashlib`, `zlib` | padrão | impressão digital de um conteúdo | [módulo 17](#m17), [módulo 18](#m18) |
| `html` | padrão | escapar texto antes de pôr numa página | [módulo 18](#m18) |

## Pacotes externos

### anthropic

O [[SDK]] oficial do Claude. Monta os pedidos HTTP para a API e devolve as respostas como objetos Python.

| Chamada | Recebe | Devolve |
|---|---|---|
| `anthropic.Anthropic()` | opcionais: `api_key` (sem ela, lê a variável `ANTHROPIC_API_KEY`), `max_retries`, `timeout` | um cliente |
| `cliente.messages.create(...)` | `model`, `max_tokens`, `messages` e opcionais como `system`, `tools`, `thinking`, `output_config` | um `Message` |
| `cliente.messages.stream(...)` | os mesmos parâmetros do `create` | um stream para usar com `with`; `for evento in stream` entrega os eventos |
| `stream.get_final_message()` | nada | o `Message` completo, depois que o stream termina |
| `resposta.content` | — | lista de blocos; cada um tem `.type`: `"text"` (`.text`), `"thinking"`, `"tool_use"` (`.id`, `.name`, `.input`) |
| `resposta.stop_reason` | — | por que parou: `"end_turn"`, `"tool_use"`, `"max_tokens"`, `"refusal"`, `"pause_turn"`... |
| `resposta.usage` | — | contagem de tokens: `input_tokens`, `output_tokens`, `cache_read_input_tokens`... |
| `@beta_tool` | uma função com dicas de tipo e docstring | uma ferramenta pronta para o Tool Runner |
| `cliente.beta.messages.tool_runner(...)` | os parâmetros do `create`, com `tools=[...]` feitas com `@beta_tool` | um objeto que você percorre com `for`, uma mensagem por volta do loop |
| `anthropic.types.Message`, `TextBlock`, `ToolUseBlock`, `Usage` | os campos do objeto | objetos iguais aos da API; servem para montar respostas de teste |

### pydantic

Valida dados a partir de uma classe com tipos. Você escreve os campos uma vez e ganha validação, conversão e [[JSON Schema]].

| Chamada | Recebe | Devolve |
|---|---|---|
| `class Entrada(BaseModel): campo: tipo` | campos com tipos | uma classe de modelo |
| `Field(...)` | opcionais: `default`, `description`, limites como `ge=1`, `le=8` | a configuração do campo (use como valor padrão: `limite: int = Field(5, ge=1, le=8)`) |
| `Entrada.model_validate(dados)` | um `dict` | um objeto `Entrada`, ou levanta `ValidationError` |
| `objeto.model_dump()` | nada | um `dict` com os campos |
| `Entrada.model_json_schema()` | nada | o JSON Schema da classe, como `dict` |
| `erro.errors(include_url=False)` | — | lista de `dict`, um por campo com problema |

### python-dotenv

| Chamada | Recebe | Devolve |
|---|---|---|
| `load_dotenv()` | opcional: o caminho do arquivo (sem ele, procura um `.env` subindo as pastas) | `True` se achou um arquivo |

Cada linha `NOME=valor` do `.env` vira uma [[variável de ambiente]]. O `import` é `from dotenv import load_dotenv`: o pacote se chama `python-dotenv`, mas o módulo se chama `dotenv`.

### fastapi e uvicorn

O [[FastAPI]] transforma funções Python em rotas HTTP. O [[Uvicorn]] é o servidor que recebe as conexões e entrega cada pedido para o FastAPI.

| Chamada | Recebe | Devolve |
|---|---|---|
| `FastAPI(title=...)` | opcionais: título, versão | o app |
| `@app.get("/caminho")`, `@app.post("/caminho", response_model=Modelo)` | o caminho da rota (e o modelo da resposta) | um decorator que registra a função logo abaixo como a rota |
| função da rota com parâmetro `pedido: ModeloPydantic` | o corpo JSON do pedido, já validado | o que a função devolver vira JSON; corpo inválido gera resposta 422 sozinho |
| `StreamingResponse(gerador, media_type="text/event-stream")` | um gerador que produz textos | uma resposta que vai sendo enviada aos poucos ([[SSE]]) |
| `raise HTTPException(409, "mensagem")` dentro de uma rota | o código de status e a mensagem | não volta: o FastAPI responde com esse código e `{"detail": "mensagem"}` |
| `TestClient(app)` | o app | um cliente de teste: `.get(url)` e `.post(url, json={...})` devolvem uma resposta com `.status_code` e `.json()` |
| `uvicorn atlas.api:app --reload` (no terminal) | `módulo:variável` do app | sobe o servidor em `http://localhost:8000` (`--reload` reinicia quando o código muda) |

### mcp

O SDK do [[MCP]]. No servidor, transforma funções em ferramentas que qualquer agente pode usar. No cliente, conecta a um servidor e chama as ferramentas dele.

| Chamada | Recebe | Devolve |
|---|---|---|
| `MCPServer(nome, instructions=...)` | o nome do servidor e instruções opcionais | o servidor |
| `@mcp.tool()` | uma função com dicas de tipo e docstring | a mesma função, registrada como ferramenta |
| `mcp.run()` | opcional: o transporte (padrão: stdio) | nada; fica atendendo até ser encerrado |
| `StdioServerParameters(command=..., args=[...])` | o comando que inicia o servidor | a configuração da conexão |
| `stdio_client(params)` e `ClientSession(leitura, escrita)` | a configuração; os dois canais | usados com `async with`; a sessão tem `initialize()`, `list_tools()`, `call_tool(nome, argumentos)`, todos com `await` |
| `raise ToolError(mensagem)` dentro de uma ferramenta | a mensagem do erro | não volta: o cliente recebe o resultado com `is_error` verdadeiro e a mensagem |
| `Client(servidor)` (de `mcp`) | o próprio objeto do servidor | usado com `async with`: um cliente ligado ao servidor no mesmo processo, sem rede. Bom para testes |

### pytest

Roda as funções `test_*` dos arquivos `test_*.py` e mostra quais falharam.

| Chamada | Recebe | Devolve |
|---|---|---|
| `assert condição` | qualquer expressão | nada se for verdadeira; se for falsa, o pytest mostra os valores envolvidos |
| `@pytest.fixture` | uma função que prepara algo | uma fixture: um teste que tem um parâmetro com o mesmo nome recebe o valor dela |
| `tmp_path` | — | fixture pronta do pytest: uma pasta temporária nova (`Path`) para cada teste |
| `uv run pytest -q` (no terminal) | opcional: arquivos ou `-k nome` | o resumo, como `90 passed` |

## Biblioteca padrão: dados e arquivos

### json

| Chamada | Recebe | Devolve |
|---|---|---|
| `json.dumps(objeto, ensure_ascii=False, indent=2)` | `dict`, `list`, `str`, número, `bool` ou `None` | um `str` em JSON (`ensure_ascii=False` mantém os acentos; `indent` formata) |
| `json.loads(texto)` | um `str` com JSON | o objeto Python correspondente |

### csv

| Chamada | Recebe | Devolve |
|---|---|---|
| `csv.DictReader(arquivo)` | um arquivo aberto (`open(caminho, encoding="utf-8")`) | linhas para percorrer com `for`; cada linha é um `dict` coluna → valor (sempre texto) |

### pathlib

`Path` representa um caminho de arquivo ou pasta. A barra junta pedaços: `Path("data") / "docs" / "faq.md"`.

| Chamada | Recebe | Devolve |
|---|---|---|
| `Path(texto)` | um caminho | um `Path` |
| `caminho.read_text(encoding="utf-8")` / `.write_text(texto, encoding="utf-8")` | — / o texto | o conteúdo (`str`) / quantos caracteres escreveu |
| `caminho.exists()` | nada | `True` ou `False` |
| `pasta.mkdir(parents=True, exist_ok=True)` | `parents`: cria as pastas acima; `exist_ok`: não reclama se já existe | nada |
| `pasta.glob("*.md")` | um padrão | os caminhos que combinam, para percorrer com `for` |
| `caminho.resolve()` | nada | o caminho absoluto, sem `..` |
| `caminho.is_relative_to(pasta)` | outro `Path` | `True` se o caminho está dentro da pasta |
| `caminho.name`, `.stem`, `.suffix`, `.parent` | — | `"faq.md"`, `"faq"`, `".md"` e a pasta de cima |

### sqlite3

Um banco de dados [[SQL]] guardado num único arquivo, ou só na memória com `":memory:"`.

| Chamada | Recebe | Devolve |
|---|---|---|
| `sqlite3.connect(":memory:")` | o caminho do arquivo ou `":memory:"` | uma conexão |
| `con.execute(sql, valores)` | o SQL, com `?` no lugar de cada valor, e uma tupla com os valores | um cursor |
| `con.executemany(sql, lista)` | o SQL e uma lista de tuplas | um cursor (roda uma vez por tupla) |
| `cursor.fetchall()` / `.fetchmany(n)` | — / quantas linhas | lista de tuplas, uma por linha |
| `cursor.description` | — | os nomes das colunas (o primeiro item de cada tupla) |

Use sempre `?` para colocar valores no SQL. Montar o texto com f-string abre a porta para a injeção de SQL.

### tempfile

| Chamada | Recebe | Devolve |
|---|---|---|
| `tempfile.TemporaryDirectory()` | nada | usado com `with ... as pasta:`; `pasta` é o caminho (`str`) de uma pasta que é apagada no fim do bloco |

## Biblioteca padrão: texto

### re

[[Expressões regulares]] descrevem padrões de texto: `\d+` é "um ou mais dígitos", `[a-z]{2,}` é "duas ou mais letras".

| Chamada | Recebe | Devolve |
|---|---|---|
| `re.search(padrao, texto)` | o padrão e o texto | o primeiro trecho que combina (um objeto `Match`) ou `None` |
| `re.findall(padrao, texto)` | idem | lista com todos os trechos que combinam |
| `re.sub(padrao, troca, texto)` | o padrão, o texto novo e o texto | o texto com as trocas feitas |
| `re.compile(padrao, re.I)` | o padrão e opções (`re.I`: ignora maiúsculas; `re.S`: o `.` pega quebra de linha) | um padrão pronto, com os mesmos métodos `.search`, `.findall`, `.sub` |

Escreva padrões como `r"..."`. O `r` faz a barra invertida valer literalmente.

### unicodedata

| Chamada | Recebe | Devolve |
|---|---|---|
| `unicodedata.normalize("NFKD", texto)` | a forma e o texto | o texto com cada letra acentuada separada em letra + acento |

Junto com `.encode("ascii", "ignore").decode()`, que joga fora o que não é ASCII, tira os acentos: `"ação"` vira `"acao"`. É assim que a busca do Atlas acha "promoção" mesmo quando a pergunta vem escrita "promocao".

## Biblioteca padrão: estrutura do código

### dataclasses

| Chamada | Recebe | Devolve |
|---|---|---|
| `@dataclass` / `@dataclass(frozen=True)` | uma classe com campos anotados | a mesma classe, com `__init__`, `==` e impressão prontos; `frozen=True` impede mudar os campos |
| `field(default_factory=list)` | uma função sem argumentos | a configuração de um campo cujo padrão é criado de novo para cada objeto |
| `replace(objeto, campo=valor)` | um objeto e os campos a mudar | uma **cópia** com os campos mudados (o original não muda) |
| `asdict(objeto)` | um objeto de dataclass | um `dict` com os campos |

Por que `default_factory`? Um padrão como `itens: list = []` seria **a mesma lista** em todos os objetos. Com `field(default_factory=list)`, cada objeto ganha uma lista nova.

### typing

Só serve para as [[dicas de tipo]]: não muda o que o código faz.

| Nome | Quer dizer |
|---|---|
| `Any` | qualquer tipo |
| `Callable[[int, str], bool]` | uma função que recebe `int` e `str` e devolve `bool`; `Callable[..., str]` aceita quaisquer argumentos |
| `Literal["simples", "dados"]` | só um destes valores exatos |
| `Iterator[Span]` | algo que você percorre com `for` e entrega objetos `Span` (é o tipo de um gerador) |
| `Protocol` | descreve os métodos que um objeto precisa ter, sem exigir herança |

Os tipos `X | None` (X ou nada), `list[str]`, `dict[str, int]` e `tuple[str, bool]` não precisam de `import`.

### functools

| Chamada | Recebe | Devolve |
|---|---|---|
| `@cache` | uma função | a mesma função, que guarda o resultado de cada combinação de argumentos e não recalcula |

O Atlas usa para ler cada arquivo de prompt do disco uma vez só.

### contextlib

| Chamada | Recebe | Devolve |
|---|---|---|
| `@contextmanager` | uma função geradora com um único `yield` | algo que se usa com `with`: o código antes do `yield` roda na entrada, o que vem depois roda na saída (mesmo com erro, se estiver num `finally`) |

### importlib.resources

| Chamada | Recebe | Devolve |
|---|---|---|
| `resources.files("atlas.prompts")` | o nome de um pacote | a pasta do pacote; `.joinpath("sistema.md").read_text(encoding="utf-8")` lê um arquivo dela |

Funciona mesmo quando o pacote está instalado em outro lugar, como dentro de um contêiner.

### ast e operator

| Chamada | Recebe | Devolve |
|---|---|---|
| `ast.parse(texto, mode="eval")` | uma expressão em texto | a [[AST]], a árvore da expressão |
| `isinstance(no, ast.BinOp)`, `ast.Constant`, `ast.UnaryOp` | um nó | `True` se o nó é desse tipo: operação com dois lados, número, sinal de menos |
| `operator.add`, `sub`, `mul`, `truediv`, `pow`, `mod`, `neg` | dois números (ou um, no `neg`) | o resultado de `+ - * / ** %` e do sinal de menos |

## Biblioteca padrão: fazer coisas ao mesmo tempo

### concurrent.futures

| Chamada | Recebe | Devolve |
|---|---|---|
| `ThreadPoolExecutor(max_workers=4)` | quantas linhas de execução no máximo | um executor, usado com `with` |
| `pool.map(funcao, itens)` | uma função e uma lista | os resultados **na mesma ordem** dos itens (use `list(...)` para pegar todos) |

Linhas de execução (threads) ajudam quando o programa passa a maior parte do tempo **esperando**, como numa chamada à API. Para contas pesadas, elas não aceleram.

### threading e queue

| Chamada | Recebe | Devolve |
|---|---|---|
| `threading.Lock()` | nada | uma trava; `with trava:` garante que só uma linha de execução entra no bloco por vez |
| `threading.Thread(target=funcao, daemon=True).start()` | a função a rodar em paralelo | nada; a função começa a rodar em outra linha de execução |
| `queue.Queue()` | nada | uma fila segura entre linhas de execução: `fila.put(item)` põe, `fila.get()` tira (e espera, se estiver vazia) |

### asyncio

| Chamada | Recebe | Devolve |
|---|---|---|
| `asyncio.run(principal())` | uma chamada de função `async def` | o resultado dela; é a porta de entrada do código assíncrono |

Dentro de uma função `async def`, `await` espera outra coisa assíncrona terminar. O curso só usa isso com o MCP.

### time, datetime e uuid

| Chamada | Recebe | Devolve |
|---|---|---|
| `time.perf_counter()` | nada | segundos (`float`) num relógio próprio para medir duração: subtraia dois valores |
| `datetime.now().isoformat(timespec="seconds")` | — | a data e hora atuais como texto, `"2026-12-08T14:30:00"` |
| `date.today()` | nada | a data de hoje |
| `uuid.uuid4().hex` | nada | um id aleatório de 32 caracteres, praticamente impossível de repetir |

## Biblioteca padrão: o programa e o sistema

| Chamada | Recebe | Devolve |
|---|---|---|
| `os.environ.get("NOME")` | o nome de uma [[variável de ambiente]] | o valor (`str`) ou `None` |
| `os.replace(origem, destino)` | dois caminhos | nada; troca o arquivo `destino` pelo `origem` de uma vez só (quem lê nunca vê o arquivo pela metade) |
| `os.getpid()` | nada | o número do programa que está rodando (`int`) |
| `quoteattr(texto)` (de `xml.sax.saxutils`) | um texto | o texto já entre aspas e escapado, pronto para ser valor de um atributo XML |
| `argparse.ArgumentParser(description=...)` | a descrição do programa | um leitor de argumentos da linha de comando |
| `parser.add_argument("pergunta", nargs="?")`, `add_argument("--equipe", action="store_true")` | o nome do argumento e como tratá-lo | nada; registra o argumento |
| `parser.parse_args(argv)` | a lista de argumentos (sem ela, usa os do terminal) | um objeto com um atributo por argumento: `args.pergunta`, `args.equipe` |
| `sys.exit(codigo)` | `0` (deu certo) ou outro número (deu errado) | não volta: encerra o programa |
| `sys.executable` | — | o caminho do Python que está rodando agora |
| `subprocess.run([...], cwd=pasta, capture_output=True, text=True, timeout=60)` | o comando como lista; a pasta onde rodar; `capture_output` e `text` guardam a saída como texto | um resultado com `.returncode`, `.stdout` e `.stderr`; levanta `TimeoutExpired` se passar do tempo |

## Biblioteca padrão: números e contagem

| Chamada | Recebe | Devolve |
|---|---|---|
| `math.log(x)` | um número positivo | o logaritmo natural (usado no IDF do [[BM25]]) |
| `math.comb(n, k)` | dois inteiros | de quantas formas dá para escolher `k` itens de `n` (usado no pass@k) |
| `Counter(itens)` | qualquer coisa percorrível, como uma lista de palavras | um `dict` item → quantas vezes aparece; item ausente vale 0 |
| `math.ceil(x)` | um número | o menor inteiro maior ou igual a ele |
| `math.sqrt(x)`, `math.erfc(x)` | um número | a raiz quadrada; a área das caudas da curva normal (usadas no teste A/B) |
| `defaultdict(list)` | uma função que cria o valor padrão | um `dict` que cria esse valor na primeira vez que uma chave é usada |
| `statistics.mean(valores)`, `statistics.quantiles(valores, n=100)` | uma lista de números | a média; os 99 pontos de corte (o p95 é o item `[94]`) |
| `hashlib.sha256(dados).hexdigest()` | bytes, como `texto.encode("utf-8")` | a impressão digital: 64 letras, sempre as mesmas para o mesmo conteúdo |
| `zlib.crc32(dados)` | bytes | um inteiro que resume os dados; rápido, usado para espalhar itens em posições |
| `html.escape(texto)` | um texto | o mesmo texto com `<`, `>` e `&` trocados por códigos seguros para HTML |

:::dica Como descobrir sozinho
No Jupyter ou no terminal do Python, `help(json.dumps)` mostra a assinatura e a documentação de qualquer função. No VS Code, passe o mouse sobre o nome. A documentação oficial da biblioteca padrão, em português, fica em [docs.python.org](https://docs.python.org/pt-br/3/library/index.html).
:::

@@ licao python-do-curso | Python que aparece no curso | 25 min

O código do Atlas usa só Python comum, mas alguns pedaços assustam quem está começando: `**params`, `lambda`, `:=`, `yield`, `@decorator`. Esta lição explica cada um com um exemplo curto e diz onde ele aparece no curso. Não precisa ler de uma vez: volte aqui quando travar numa linha.

Para testar os exemplos, abra um terminal Python (`uv run python`) ou uma célula de um [[caderno Jupyter]] e digite. Digitar, e não colar, é o que fixa.

## Como ler uma assinatura

A primeira linha de uma função, a [[assinatura]], diz quase tudo o que você precisa para usá-la:

```python
def custo_usd(modelo: str, usage: Any) -> float:
    """Custo em dólares de uma resposta."""
```

| Pedaço | Quer dizer |
|---|---|
| `def custo_usd` | cria uma função chamada `custo_usd` |
| `modelo: str` | o 1º parâmetro se chama `modelo` e deve ser um texto |
| `usage: Any` | o 2º aceita qualquer tipo (aqui, o objeto `usage` da resposta) |
| `-> float` | devolve um número com casas decimais |
| `"""..."""` | a docstring: uma frase sobre o que a função faz; aparece em `help(custo_usd)` |

As [[dicas de tipo]] (`: str`, `-> float`) não são conferidas pelo Python na hora de rodar. Elas servem para você, para o editor e para bibliotecas como o Pydantic e o `@beta_tool`, que leem os tipos para gerar o esquema das ferramentas.

### Parâmetros: posição, nome e valor padrão

```python
def buscar(consulta: str, limite: int = 5) -> list[str]:
    ...

buscar("reembolso")                 # limite usa o padrão, 5
buscar("reembolso", 3)              # por posição
buscar("reembolso", limite=3)       # por nome: mais claro
```

Um `*` sozinho na lista de parâmetros quer dizer "daqui para frente, só por nome". No Atlas, `def create(self, *, on_text=None, **params)` obriga a escrever `on_text=...` por extenso, para ninguém passar a função de texto por engano no lugar de outro argumento.

### `return` não é `print`

`print` mostra na tela e devolve `None`. `return` entrega o valor para quem chamou, que pode guardar numa variável. Uma função sem `return` devolve `None`. Esse é o erro mais comum nos exercícios: a função imprime o resultado certo, mas o teste recebe `None`.

## Tipos que aparecem nas assinaturas

| Escrita | Quer dizer | Exemplo de valor |
|---|---|---|
| `str`, `int`, `float`, `bool` | texto, inteiro, número com vírgula, verdadeiro/falso | `"oi"`, `3`, `0.25`, `True` |
| `list[str]` | lista de textos | `["a", "b"]` |
| `dict[str, Any]` | dicionário de texto para qualquer coisa | `{"nome": "calcular", "limite": 5}` |
| `tuple[str, bool]` | par com um texto e um booleano | `("6", False)` |
| `str \| None` | um texto ou nada | `None` |
| `Callable[[str], None]` | uma função que recebe um texto e não devolve nada | `print` |
| `Literal["simples", "dados"]` | só um desses valores | `"dados"` |
| `type[BaseModel]` | a **classe** em si, não um objeto dela | `EntradaBusca` |

`from __future__ import annotations`, no topo de vários arquivos do Atlas, faz o Python guardar as dicas de tipo como texto, sem avaliá-las. Na prática, permite citar uma classe antes de ela ser definida. Você pode ignorar essa linha.

## Texto

### f-strings e formatação

Um `f` antes das aspas deixa você pôr expressões entre chaves. Depois de `:`, vem o formato:

| Escrita | Resultado | Onde aparece |
|---|---|---|
| `f"US$ {0.0123:.4f}"` | `US$ 0.0123` (4 casas) | custos nas avaliações |
| `f"{0.8:.0%}"` | `80%` | taxa de acerto |
| `f"{'PASSOU':7}\|"` | `PASSOU \|` (ocupa 7 posições) | tabelas no terminal |
| `f"{nome!r}"` | `'calcular'`, com aspas (a forma de depuração) | mensagens de erro |
| `f"{agora:%Y-%m-%d}"` | `2026-12-08` | nomes de arquivo de trace |

### Fatiamento

`texto[inicio:fim]` pega um pedaço. Números negativos contam do fim:

```python
saida = "....muito texto....ERRO na linha 12"
saida[-16:]          # 'ERRO na linha 12': os últimos 16 caracteres
memorias[-50:]       # os 50 itens mais recentes de uma lista
```

O mini agente de código do [módulo 10](#m10) guarda só o final da saída de um programa (`[-6000:]`), porque é ali que costuma estar o erro.

### Métodos de texto que aparecem toda hora

`"".join(partes)` cola uma lista de textos; `", ".join(nomes)` cola com vírgula. `texto.strip()` tira espaços das pontas, `.lower()` passa para minúsculas, `.split()` quebra em palavras, `.startswith("SELECT")` testa o começo.

## Listas e dicionários

```python
precos = {"entrada": 4.0, "saida": 20.0}
precos["entrada"]                 # 4.0
precos.get("cache", 0)            # 0: a chave não existe, devolve o padrão
"saida" in precos                 # True

for i, bloco in enumerate(blocos):        # i = 0, 1, 2...
    ...
for nome, valor in precos.items():        # pares chave, valor
    ...
entrada, saida = 38, 61                   # desempacotar: uma variável para cada item
Entrada, funcao = ferramentas["dobro"]    # idem, com uma tupla guardada num dicionário
```

`sorted(itens, key=lambda t: t.nota, reverse=True)` ordena pela nota, da maior para a menor. `any(...)` é `True` se algum item for verdadeiro; `all(...)` se todos forem.

## Comprehensions e expressões geradoras

Uma comprehension monta uma lista (ou dicionário) a partir de outra, numa linha:

```python
# o jeito longo
nomes = []
for bloco in resposta.content:
    if bloco.type == "tool_use":
        nomes.append(bloco.name)

# o mesmo, como comprehension
nomes = [b.name for b in resposta.content if b.type == "tool_use"]

# dicionário: termo -> idf
idf = {termo: calcular(f) for termo, f in contagem.items()}
```

Leia da esquerda para a direita assim: "o `b.name` de cada `b` em `resposta.content`, se `b.type` for `tool_use`".

Sem os colchetes, dentro de uma chamada, vira uma **expressão geradora**: produz os itens um a um, sem montar a lista inteira. `"".join(b.text for b in blocos if b.type == "text")` e `sum(c.custo for c in chamadas)` são os usos mais comuns.

### O `if` numa linha

`marca = "PASSOU" if aprovado else "FALHOU"` é um `if/else` que devolve um valor. Aparece muito nas avaliações e no harness.

## Funções como valores

Em Python, uma função é um valor como outro qualquer: pode ir numa variável, numa lista ou como argumento de outra função. É assim que o Atlas recebe a função de aprovação, a função que avisa cada evento e a função de cada ferramenta.

`lambda` cria uma função pequena, sem nome, numa linha:

```python
dobro = lambda n: n * 2           # o mesmo que: def dobro(n): return n * 2
dobro(4)                          # 8

ao_evento = lambda e: fila.put(asdict(e))    # api.py: cada evento vira dict e vai para a fila
on_text = lambda t: self._emitir("texto", delta=t)   # agente.py
```

Use `lambda` só para coisas de uma linha. Se precisar de um `if` ou de duas linhas, escreva um `def`.

## Asteriscos: `*args`, `**kwargs` e desempacotar

| Escrita | Onde | O que faz |
|---|---|---|
| `def f(**params)` | na definição | junta os argumentos por nome que sobraram num dicionário `params` |
| `def f(*args)` | na definição | junta os argumentos por posição que sobraram numa tupla |
| `f(**dicionario)` | na chamada | espalha o dicionário: cada chave vira um argumento por nome |
| `f(*lista)` | na chamada | espalha a lista: cada item vira um argumento por posição |
| `{**a, **b}` | num dicionário novo | junta `a` e `b`; se a chave se repete, vale a de `b` |
| `[{**f, "eager_input_streaming": True} for f in ferramentas]` | idem | copia cada dicionário e acrescenta uma chave, sem mudar o original |

O caso mais importante do curso está no registro de ferramentas:

```python
args = Entrada.model_validate({"consulta": "reembolso", "limite": 3})
funcao(**args.model_dump())       # o mesmo que funcao(consulta="reembolso", limite=3)
```

## Classes

Uma classe é um molde. Cada objeto criado a partir dela tem os próprios dados (atributos) e as mesmas funções (métodos).

Uma versão simplificada do `Orcamento` de `guardrails.py`:

```python
class Orcamento:
    def __init__(self, limite_usd: float) -> None:     # roda ao criar o objeto
        self.limite_usd = limite_usd                    # self = o próprio objeto
        self.gasto_usd = 0.0

    def registrar(self, custo: float) -> None:          # um método
        self.gasto_usd += custo

o = Orcamento(0.50)       # chama __init__ com limite_usd=0.50
o.registrar(0.02)
o.gasto_usd               # 0.02
```

- `self` é sempre o primeiro parâmetro de um método. Você não o passa: o Python passa o objeto sozinho.
- Um nome começando com `_` (como `_executar_uma`) é um aviso: "uso interno, não chame de fora". O Python não impede.
- `class OrcamentoEstourado(Exception)` **herda** de `Exception`: ganha tudo dela e pode ser usada com `raise`. `class EntradaBusca(BaseModel)` herda do Pydantic e ganha validação.
- `class Aprovador(Protocol)` não é herdada por ninguém: descreve quais métodos um objeto precisa ter. Qualquer objeto com um método `aprovar` com a mesma assinatura serve.
- `@classmethod` cria um método chamado na **classe**, não num objeto: `Settings.do_ambiente()` lê o ambiente e devolve um `Settings` novo. O primeiro parâmetro se chama `cls` (a classe).

Quando a classe só guarda dados, o Atlas usa `@dataclass`, que escreve o `__init__` por você. Veja `dataclasses` em [Bibliotecas do curso](#ap-l04).

## Decorators

Um decorator é a linha com `@` em cima de uma função ou classe. Ele recebe a função e devolve uma versão "embrulhada" dela. Você não precisa saber escrever um: precisa saber o que cada um que aparece faz.

| Decorator | O que faz | Onde |
|---|---|---|
| `@dataclass` | escreve `__init__`, `==` e impressão da classe | quase todo o Atlas |
| `@cache` | guarda o resultado e não recalcula | `prompts/__init__.py` |
| `@contextmanager` | transforma um gerador em algo usável com `with` | `tracing.py` |
| `@app.get("/saude")`, `@app.post("/chat")` | registra a função como uma rota HTTP | `api.py` |
| `@mcp.tool()` | registra a função como ferramenta MCP | `servidor_mcp.py` |
| `@beta_tool` | transforma a função numa ferramenta do Tool Runner | `exemplos/06_tool_runner.py` |
| `@pytest.fixture` | registra uma preparação reutilizável para os testes | `tests/conftest.py` |
| `@classmethod` | método chamado na classe | `config.py` |

## Erros: `try`, `except`, `finally` e `raise`

```python
try:
    args = Entrada.model_validate(argumentos)      # pode dar errado
except ValidationError as e:                       # só este tipo de erro
    return Resultado(f"Argumentos inválidos: {e}", erro=True)
except Exception as e:                             # qualquer outro
    return Resultado(f"{type(e).__name__}: {e}", erro=True)
finally:
    ...                                            # roda sempre, com ou sem erro
```

- `raise OrcamentoEstourado("mensagem")` levanta um erro de propósito. Ele sobe pelas funções até alguém tratá-lo com `except`; se ninguém tratar, o programa para e mostra a mensagem.
- `type(e).__name__` dá o nome do tipo do erro, como `"ZeroDivisionError"`.
- Num agente, os erros das ferramentas **viram texto** para o modelo (o `except Exception` acima). Mas um orçamento estourado precisa **parar** o loop: por isso é um `raise`.

## `with`: abrir e fechar sem esquecer

`with` garante que algo seja fechado ou desfeito no fim do bloco, mesmo se der erro:

```python
with open("vendas.csv", encoding="utf-8") as f:   # o arquivo fecha sozinho
    linhas = list(csv.DictReader(f))

with ThreadPoolExecutor(max_workers=4) as pool:   # espera as tarefas e libera as threads
    resultados = list(pool.map(executar, pedidos))

with self._trava:                                 # só uma linha de execução por vez aqui dentro
    ...

with tracer.span("ferramenta", "calcular") as s:  # mede quanto tempo o bloco levou
    ...
```

## Geradores e `yield`

Uma função com `yield` vira um **gerador**: em vez de devolver tudo de uma vez com `return`, ela entrega um valor de cada vez e pausa até pedirem o próximo.

```python
def contar_ate(n):
    for i in range(1, n + 1):
        yield i            # entrega i e pausa aqui

for x in contar_ate(3):    # 1, 2, 3
    print(x)
```

Dois usos no curso:

- **Streaming na API** ([módulo 14](#m14)): `eventos()` dá `yield` em cada evento SSE assim que ele fica pronto, e o FastAPI envia na hora.
- **Spans no tracing** ([módulo 12](#m12)): com `@contextmanager`, o código antes do `yield` roda ao entrar no `with` e o código no `finally` roda ao sair. É assim que o span mede a duração.

## O operador morsa `:=`

`:=` guarda um valor numa variável **e** usa o valor na mesma expressão:

```python
while (evento := fila.get()) is not None:   # api.py: pega o próximo evento e para no None
    enviar(evento)
```

Sem ele, você precisaria de um `while True` com um `if ... break` dentro. No `agente.py`, ele aparece num `all(...)` para buscar a ferramenta e testá-la de uma vez. Se achar confuso, escreva do jeito longo: o resultado é o mesmo.

## `getattr` e `isinstance`

- `getattr(usage, "cache_read_input_tokens", 0)` lê um atributo pelo nome e devolve `0` se ele não existir. O `llm.py` usa assim para funcionar com respostas de qualquer formato.
- `isinstance(no, ast.BinOp)` pergunta se um objeto é de um tipo. A calculadora segura usa isso para aceitar só números e operadores.

## `async` e `await`

Código assíncrono deixa um programa esperar várias coisas ao mesmo tempo sem usar threads. No curso, ele só aparece no cliente MCP ([módulo 5](#m05)), porque o SDK do MCP é assíncrono:

- `async def principal():` define uma função assíncrona.
- `await sessao.list_tools()` espera o resultado sem travar o resto.
- `async with` é o `with` das coisas assíncronas.
- `asyncio.run(principal())` é o ponto de partida.

Você não precisa dominar isso para o resto do curso.

## Módulos, pacotes e o ponto de entrada

- `import json` traz o módulo inteiro (use `json.dumps`). `from json import dumps` traz só o nome (use `dumps`).
- Dentro do pacote `atlas`, `from .config import Settings` quer dizer "do arquivo `config.py` **desta mesma pasta**". O ponto é o pacote atual.
- Uma pasta com `__init__.py` é um pacote: dá para importar dela.
- `if __name__ == "__main__":` só roda quando o arquivo é executado diretamente (`python arquivo.py`), e não quando ele é importado. É o ponto de entrada do `cli.py`, do servidor MCP e do script de avaliações.

## `assert`

`assert condição, "mensagem"` não faz nada se a condição for verdadeira e levanta `AssertionError` com a mensagem se for falsa. É a base dos testes com [[pytest]] e dos testes nos cadernos.

:::exercicio Leia a assinatura
Sem rodar nada, responda olhando só a assinatura:

```python
def executar(self, nome: str, argumentos: dict[str, Any]) -> Resultado:
```

1. Quantos argumentos você passa ao chamar `registro.executar(...)`?
2. O que ela devolve, e como você leria o texto da resposta?
??? Resposta
1. Dois: `nome` e `argumentos`. O `self` é passado sozinho pelo Python, porque é um método: `registro.executar("calcular", {"expressao": "2+2"})`.
2. Um objeto `Resultado`. O texto fica no atributo `conteudo`: `r = registro.executar(...)` e depois `r.conteudo` (e `r.erro` diz se deu errado).
:::

:::exercicio Do laço à comprehension
Reescreva em uma linha, com uma comprehension, a função abaixo. Ela **recebe** uma lista de dicionários de casos de avaliação e **devolve** a lista dos `id` dos casos reprovados.

```python
def reprovados(casos: list[dict]) -> list[str]:
    saida = []
    for caso in casos:
        if not caso["aprovado"]:
            saida.append(caso["id"])
    return saida
```

Para conferir: `reprovados([{"id": "a", "aprovado": True}, {"id": "b", "aprovado": False}])` devolve `["b"]`.
??? Dica
O formato é `[o_que_guardar for item in lista if condição]`.
??? Solução
```python
def reprovados(casos: list[dict]) -> list[str]:
    return [caso["id"] for caso in casos if not caso["aprovado"]]
```
:::

:::exercicio Espalhe o dicionário
Escreva `chamar(funcao, argumentos)`, que **recebe** uma função e um dicionário de argumentos e **devolve** o resultado de chamar a função com esses argumentos por nome.

Para conferir: `chamar(lambda a, b: a - b, {"b": 1, "a": 10})` devolve `9` (a ordem das chaves não importa, porque os argumentos vão por nome).
??? Solução
```python
def chamar(funcao, argumentos: dict):
    return funcao(**argumentos)
```
:::

@@ licao mapa-de-competencias | Mapa de competências: MLOps, LLMOps e AgentOps | 10 min

Programas profissionais de operação de IA costumam organizar o conteúdo em três blocos: MLOps, LLMOps e AgentOps. Esta página cruza as competências de cada bloco com as lições do curso, para você conferir o que já estudou, achar rápido um assunto e saber, com honestidade, o que o curso só apresenta em conceito.

A coluna "Como" diz o nível: **código** quer dizer que há uma implementação no projeto, com testes; **exemplo** quer dizer um trecho que você roda, fora do projeto; **conceito** quer dizer explicação, sem implementação.

## MLOps: pipelines automatizados e monitoramento de modelos

| Competência | Onde | Como |
|---|---|---|
| Arquitetura de MLOps de ponta a ponta | [O ciclo MLOps](#m16-l01) | conceito |
| Ingestão e validação de dados | [Dados: validar, versionar e servir atributos](#m16-l02) | código (`mlops/dados.py`) |
| Versão de dados com DVC | [Dados](#m16-l02) | exemplo |
| Feature store: conceitos e Feast | [Dados](#m16-l02) | exemplo |
| Rastreamento de experimentos com MLflow | [Experimentos e registro](#m16-l03) | código (`mlops/treinar.py`) |
| Versões no registro de modelos e ciclo de vida do modelo | [Experimentos e registro](#m16-l03) | código |
| Testes de qualidade de modelo (as ideias do Deepchecks) | [Testes de qualidade, explicação e equidade](#m16-l04) | código (`mlops/qualidade.py`) |
| Explicabilidade: conceitos e SHAP | [Testes de qualidade, explicação e equidade](#m16-l04) | exemplo |
| Equidade: conceitos e Fairlearn | [Testes de qualidade, explicação e equidade](#m16-l04) | código |
| API do modelo e contêiner | [Servir o modelo e vigiar o drift](#m16-l05) | código (`mlops/servir.py`) e esboço de Dockerfile |
| Serviço de modelos e otimização de custo | [Servir o modelo e vigiar o drift](#m16-l05) | conceito |
| Monitoramento e drift: conceitos e Evidently | [Servir o modelo e vigiar o drift](#m16-l05) | código (`mlops/monitorar.py`) |
| Treinamento contínuo: desenho e Prefect | [Treinamento contínuo e CI/CD](#m16-l06) | código (`mlops/pipeline.py`) |
| CI/CD para modelos e GitHub Actions | [Treinamento contínuo e CI/CD](#m16-l06), [Evals no CI](#m11-l06) | exemplo |
| Docker | [Docker e configuração](#m14-l03), [Versionar e implantar](#m18-l06) | código |
| O ciclo de ponta a ponta na AWS (SageMaker) e endpoints | [O ciclo MLOps](#m16-l01), [Treinamento contínuo](#m16-l06) | conceito: mapa de equivalência, sem conta em nuvem |

## LLMOps: pipelines de RAG, avaliação e controle de custo

| Competência | Onde | Como |
|---|---|---|
| Arquitetura de RAG e implementação | [RAG essencial](#m08-l04), [Banco vetorial e pipeline](#m17-l01) | código |
| Bancos vetoriais, busca por semelhança e Chroma | [Banco vetorial e pipeline](#m17-l01) | código (`vetores.py`) e exemplo com o Chroma |
| Arquitetura de RAGOps e automação do pipeline de dados | [Banco vetorial e pipeline](#m17-l01) | código (`ingestao.py`) |
| Avaliação de LLM e suíte automática | [Avaliações](#m11), [Avaliando a busca](#m17-l02) | código (`evals/`) |
| Cache semântico: conceitos e implementação com o Chroma | [Cache semântico](#m17-l03), [Otimizando o seu agente](#m13-l06) | código (`cache_semantico.py`) |
| Arquitetura de gateway e gateway com FastAPI | [Gateways, fallback e execução durável](#m14-l06), [Um gateway de LLM](#m17-l04) | código (`gateway.py`) |
| Preço por token, uso de tokens e custo | [Modelos, custo, esforço e streaming](#m01-l04), [Um gateway de LLM](#m17-l04), [Métricas que importam](#m12-l03) | código |
| Servidores de inferência | [Servindo modelos abertos](#m13-l05) | conceito e comandos |
| Versão de prompts: conceitos e sistema | [Prompts como código](#m03-l04), [Versionamento e CI/CD](#m14-l04) | código (`prompts/`) |
| Teste A/B de prompts com feature flags | [Versões de prompt e teste A/B](#m17-l05) | código (`experimentos.py`) |
| Guardrails de entrada e de saída | [Guardrails de entrada e de saída](#m17-l06), [Guardrails e injeção de prompt](#m09-l02) | código (`filtros.py`, `guardrails.py`) |
| Observabilidade de LLM e traces com o Phoenix | [Traces e spans](#m12-l01), [OpenTelemetry e ferramentas](#m12-l02) | código (`tracing.py`) e exemplo |
| Latência do RAG de ponta a ponta | [Onde vai o tempo](#m17-l07), [TTFT, TPOT, throughput e goodput](#m13-l02) | exemplo |

## AgentOps: implantar, proteger e monitorar agentes

| Competência | Onde | Como |
|---|---|---|
| Arquitetura e papéis do MCP; uso de ferramentas MCP | [MCP: ferramentas que qualquer agente usa](#m05-l06) | código (`servidor_mcp.py`) |
| Guardrails e governança de agentes | [Guardrails e injeção de prompt](#m09-l02), [Segurança e governança](#m14-l05) | código |
| Guardrails como middleware em frameworks (LangChain) | [Humano no circuito, mesmo quando o humano demora](#m18-l05), [Guardrails de entrada e de saída](#m17-l06) | conceito e nomes conferidos |
| Humano no circuito: padrões e implementação | [Humano no circuito](#m09-l03), [Humano no circuito, mesmo quando o humano demora](#m18-l05) | código (`aprovacoes.py`) |
| Estado persistente e depuração com viagem no tempo | [Estado persistente](#m18-l01), [Depurando uma falha com viagem no tempo](#m18-l02) | código (`checkpoints.py`) |
| Estado de vários usuários ao mesmo tempo (e LangGraph) | [Estado persistente](#m18-l01), [Vários usuários ao mesmo tempo](#m18-l03) | código e exemplo com o LangGraph |
| Execução de código em sandbox | [Sandboxes: onde o código roda](#m10-l02), [Mão na massa: mini agente de código](#m10-l03) | código (`exemplos/08`) |
| Avaliação de agentes | [pass@k, pass^k e trajetórias](#m11-l05), [Evals no CI](#m11-l06) | código |
| Observabilidade de agentes | [Observabilidade](#m12) | código |
| Monitoramento e painel a partir de logs estruturados | [Um painel feito dos próprios logs](#m18-l04) | código (`painel.py`) |
| Versão do sistema agêntico com git e uv | [Versionar e implantar o sistema inteiro](#m18-l06) | código (`versao.py`) |
| Implantação e CLI do agente em contêiner | [Versionar e implantar o sistema inteiro](#m18-l06), [Docker e configuração](#m14-l03) | código (`Dockerfile`) |

## O que o curso não cobre

Para você não descobrir depois:

- **Prática em uma nuvem específica.** O curso explica o ciclo e mostra a equivalência com os serviços gerenciados, mas não cria recursos na AWS, no Google Cloud nem na Azure. Tudo roda no seu computador, sem custo.
- **Treino de modelos grandes.** O modelo do módulo 16 é pequeno e treina em segundos, sem GPU. Ajuste fino de LLMs aparece só como conceito, nos módulos 13 e 14.
- **Orquestração de contêineres.** O curso vai até a imagem Docker. Kubernetes e serviços parecidos ficam de fora.
- **Frameworks de agentes, a fundo.** O Atlas é escrito à mão para ensinar o que os frameworks fazem. Os equivalentes no LangGraph e no LangChain aparecem como comparação, e o [comparativo de frameworks](#ap-l03) ajuda a escolher um.

:::dica Como usar este mapa
Se você tem um objetivo profissional específico, comece pelo bloco correspondente e siga os links na ordem da tabela. Cada lição diz, no começo, de quais módulos anteriores depende.
:::
