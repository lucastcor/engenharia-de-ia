# Engenharia de IA

**Do primeiro prompt a agentes em produção.** Curso gratuito e interativo, em português, para construir,
avaliar, colocar em produção e operar aplicações com LLMs e agentes de IA, do zero.

**Acesse o curso:** https://lucastcor.github.io/engenharia-de-agentes/

São 19 módulos em cinco linhas, como um mapa de metrô, e mais quatro planejados (ajuste fino, dados, multimodal e segurança), que aparecem no mapa como estações cinzas:

| Linha | Módulos | Assunto |
|---|---|---|
| Azul | 0 a 3 | fundamentos: LLMs, agentes, prompts e contexto |
| Vermelha | 4 a 7 | padrões: reflexão, ferramentas, workflows, multiagentes |
| Amarela | 8 a 11 | engenharia: memória, harness, agentes de código, avaliações |
| Verde | 12 a 15 | produção: observabilidade, inferência, LLMOps, projeto final |
| Laranja | 16 a 18 | operações: MLOps, RAGOps e LLMOps na prática, AgentOps |

O curso inteiro constrói o **Atlas**, um agente de pesquisa para uma rede fictícia de cafeterias.
Todo o código das lições vem do projeto, que tem testes rodando sem chave de API e sem custo.

## Dá para estudar sem gastar

- **Sem chave nenhuma:** os testes, os 11 cadernos Jupyter, os exercícios, os simuladores e a Linha
  Laranja quase inteira rodam com um cliente falso no lugar do modelo.
- **Com um modelo aberto e gratuito:** o Atlas conversa com um modelo local (Ollama) ou com um modelo
  gratuito na nuvem (OpenRouter), trocando duas linhas de configuração.
- **Com a chave da Anthropic, gastando pouco:** usando o modelo pequeno, o curso inteiro cabe em poucos dólares.

A lição "Estudar sem gastar", no módulo 0, mostra o passo a passo dos três caminhos.

## O que há neste repositório

```
curso/                  o site do curso
  conteudo/*.md           as lições, em Markdown (um arquivo por módulo)
  app/                    a página (HTML, CSS e JavaScript, sem framework)
  build.mjs               gera curso/dist/ a partir do conteúdo e do código do projeto
  cadernos/               as fontes dos cadernos Jupyter e o gerador
  ESTRUTURA.md            o plano do curso
  FORMATO.md              como escrever uma lição
projeto-atlas/          o projeto que o curso constrói (Python)
  src/atlas/              o agente
  tests/                  testes offline
  evals/                  avaliações
  notebooks/              os cadernos do laboratório
  mlops/                  mini-projeto de MLOps do módulo 16
```

## Rodando no seu computador

O projeto (precisa do [uv](https://docs.astral.sh/uv/)):

```bash
cd projeto-atlas
uv sync --all-extras
uv run pytest -q
```

O site (precisa do Node.js; não tem dependências):

```bash
node curso/build.mjs
python3 -m http.server 8765 --directory curso/dist
```

Depois abra http://localhost:8765.

## Como o site é publicado

A cada push na branch `main`, o workflow `.github/workflows/pages.yml` roda o `build.mjs` e publica
a pasta `curso/dist` no GitHub Pages. O build falha, e nada é publicado, se uma lição tiver um link
interno quebrado, um termo de glossário que não existe ou um trecho de código que aponta para um
arquivo que não está no projeto.

## Dados

Todos os dados do Café Aurora (vendas, documentos, nomes) são fictícios, criados para o curso.
