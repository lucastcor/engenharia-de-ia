# Atlas: agente de pesquisa do Café Aurora

O Atlas é o projeto de referência do curso **Engenharia de Agentes**. É um agente completo em Python e responde perguntas sobre uma rede fictícia de cafeterias. Para isso ele:

- consulta documentos internos (busca BM25) e faz SQL nas vendas;
- calcula com precisão;
- lembra fatos entre conversas;
- revisa o próprio relatório (reflexão) e divide perguntas grandes entre subagentes;
- pede aprovação antes de ações com efeito colateral;
- resiste a injeção de prompt;
- registra custo e traces.

Ele também tem CLI, API HTTP com streaming, servidor MCP, testes offline e avaliações. Para a operação em produção (a Linha Laranja do curso), traz ainda checkpoints com volta no tempo, aprovação humana assíncrona, um painel de métricas, busca vetorial com pipeline de ingestão, cache semântico, um gateway de LLM, testes A/B de prompt e filtros de entrada e saída.

> Todos os dados são fictícios. O modelo padrão é `claude-opus-5-5`, e os mais baratos são usados onde bastam: Haiku para roteamento e subagentes, Sonnet como juiz.

## Estrutura de pastas

```
projeto-atlas/
├── pyproject.toml          # dependências e o comando "atlas"
├── .env.example            # copie para .env e coloque sua chave
├── AGENTS.md               # instruções para agentes de código que mexerem aqui
├── Dockerfile / Makefile
├── data/
│   ├── docs/*.md           # base de conhecimento (cardápio, políticas, lojas...)
│   └── vendas.csv          # 4.887 vendas de jan–jun/2026
├── src/atlas/
│   ├── config.py           # Settings: modelos, limites, pastas
│   ├── llm.py              # cliente do modelo + tabela de preços
│   ├── prompts/*.md        # prompts versionados
│   ├── tools/              # ferramentas (base, conhecimento, vendas, utilidades)
│   ├── agente.py           # O LOOP DO AGENTE (harness)
│   ├── guardrails.py       # aprovação humana, dados não confiáveis, orçamento
│   ├── memoria.py          # memória de longo prazo
│   ├── contexto.py         # sessão + compactação do histórico
│   ├── workflows.py        # roteamento e avaliador-otimizador
│   ├── equipe.py           # multiagente orquestrador-trabalhadores
│   ├── tracing.py          # spans em JSONL + resumo de custo
│   ├── fabrica.py          # monta o Atlas com tudo ligado
│   ├── llm_aberto.py       # modo gratuito: o mesmo SDK com um modelo aberto
│   ├── cli.py / api.py     # interfaces: terminal e HTTP
│   ├── servidor_mcp.py     # as ferramentas como servidor MCP
│   ├── vetores.py / ingestao.py   # busca vetorial de estudo e pipeline do índice
│   ├── cache_semantico.py  # respostas guardadas para perguntas parecidas
│   ├── gateway.py          # gateway de LLM: chaves, cotas, fallback e custo
│   ├── experimentos.py     # feature flags e teste A/B
│   ├── filtros.py          # guardrails de entrada e de saída
│   ├── checkpoints.py      # estado das conversas em SQLite, com volta no tempo
│   ├── aprovacoes.py       # aprovação humana assíncrona
│   ├── painel.py           # painel de métricas a partir dos traces
│   └── versao.py           # manifesto de versão do sistema
├── tests/                  # testes offline (cliente falso, custo zero)
├── evals/                  # casos, avaliadores, o executor de avaliações e a avaliação da busca
├── exemplos/               # 12 scripts curtos, do "olá mundo" ao painel de demonstração
├── notebooks/              # 11 cadernos Jupyter do laboratório, com exercícios e saídas
└── mlops/                  # mini-projeto de MLOps (previsão de demanda), com dependências próprias
```

## Instalação

Com [uv](https://docs.astral.sh/uv/) (recomendado):

```bash
uv sync --all-extras
```

```bash
cp .env.example .env
```

Depois edite o `.env` e coloque sua `ANTHROPIC_API_KEY`.

Com pip:

```bash
python -m venv .venv && source .venv/bin/activate
```

```bash
pip install -e ".[mcp]" pytest httpx
```

## Rodando

| O quê | Comando | Gasta tokens? |
|---|---|---|
| Testes | `uv run pytest -q` | Não |
| Cadernos do laboratório | `uv sync --all-extras --group notebooks` e depois `uv run --group notebooks jupyter lab notebooks/` | Só as células marcadas `# chama o modelo` |
| Conversar no terminal | `uv run atlas` | Sim |
| Pergunta única | `uv run atlas "qual produto mais vendeu em março?"` | Sim |
| Com revisão do crítico | `uv run atlas --revisar "escreva o relatório de março"` | Sim (um pouco mais) |
| Modo equipe (multiagente) | `uv run atlas --equipe "compare as lojas e sugira ações"` | Sim (mais) |
| API HTTP | `uv run uvicorn atlas.api:app --reload` e abra `http://localhost:8000/docs` (`"revisar": true` no `/chat` liga o crítico) | Sim |
| Servidor MCP | `uv run python -m atlas.servidor_mcp` | Não, quem usa as ferramentas é o cliente |
| Avaliações | `uv run python evals/rodar_avaliacoes.py --k 3 --juiz` | Sim |
| Docker | `make docker` | Sim |
| Avaliação da busca nos documentos | `uv run python evals/avaliar_busca.py` | Não |
| Pipeline de ingestão (o que mudou nos documentos) | `uv run python -m atlas.ingestao` | Não |
| Painel de métricas | `uv run python -m atlas.painel` (sem traces? rode antes `uv run python exemplos/12_traces_de_demonstracao.py` e use `--pasta saidas/traces-demo`) | Não |
| Manifesto de versão | `uv run python -m atlas.versao` | Não |
| Índice no Chroma | `uv run --with chromadb python exemplos/10_rag_chroma.py` | Não |
| Mini-projeto de MLOps | `cd mlops && uv sync && uv run pytest -q` (veja `mlops/README.md`) | Não |

Os exemplos rodam do mais simples ao mais completo: `uv run python exemplos/01_primeira_chamada.py`.

## Configuração

Todas as opções têm um padrão razoável e podem ser trocadas no `.env` (veja `.env.example`):

- `ATLAS_MODELO`, `ATLAS_MODELO_RAPIDO`, `ATLAS_MODELO_JUIZ`
- `ATLAS_ESFORCO`
- `ATLAS_MAX_PASSOS`
- `ATLAS_ORCAMENTO_USD`: o agente para antes de passar desse valor por pergunta.
- `ATLAS_FALLBACK_RECUSA`: vem ligado. Se o modelo recusar por engano, a API tenta de novo com um modelo de reserva.
- `ATLAS_RAIZ`: onde ficam `data/`, `traces/` e `saidas/`. Só precisa mudar quando o pacote é instalado fora da pasta do projeto, como no Docker (lá o Dockerfile já define `/app`).

## Modo gratuito (sem pagar por token)

Os testes, os cadernos e os scripts marcados com "Não" na tabela acima rodam sem chave nenhuma. Para **conversar** com o Atlas sem custo, aponte-o para um servidor que aceite o formato de mensagens da Anthropic, com um modelo aberto:

```bash
# Ollama, no seu computador (depois de `ollama pull qwen3:8b`)
ATLAS_BASE_URL=http://localhost:11434
ATLAS_MODELO_ABERTO=qwen3:8b
```

```bash
# OpenRouter, na nuvem, com um modelo gratuito
ATLAS_BASE_URL=https://openrouter.ai/api
ATLAS_MODELO_ABERTO=nome-do-modelo:free
ATLAS_CHAVE_ABERTA=a-chave-do-openrouter
```

Com `ATLAS_BASE_URL` definido, o Atlas inteiro usa esse modelo e o custo marcado é zero. A chave da Anthropic não é enviada a esse servidor. Modelos abertos pequenos erram mais com ferramentas; para gastar pouco com os modelos Claude, use `ATLAS_MODELO=claude-haiku-5-5`. Detalhes na lição "Estudar sem gastar", do módulo 0.

## Custos (ordem de grandeza)

| O quê | Custo aproximado |
|---|---|
| Pergunta simples com 2 ou 3 ferramentas | US$ 0,02–0,08 |
| Modo equipe | 3 a 5 vezes isso |
| Avaliações com `--k 3 --juiz` (12 casos) | cerca de US$ 1–3 |

O comando `/custo` na CLI mostra o gasto real da sessão.

## Histórico dos prompts

| Prompt | Versão | Mudança |
|---|---|---|
| `sistema.md` | 1.3 | Seção `<seguranca>` sobre dados externos; formato R$ |
| `sistema.md` | 1.2 | Exigir fonte entre colchetes em cada número |
| `critico.md` | 1.2 | Um critério por pergunta, todos com "sim" como a resposta boa |
| `critico.md` | 1.1 | Critérios binários em vez de nota 1–10 |
| `roteador.md` | 1.0 | Inicial |
| `planejador.md` | 1.0 | Inicial |

Toda mudança de prompt deve rodar as avaliações antes de ir para produção.
