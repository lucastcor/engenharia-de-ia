# AGENTS.md — instruções para agentes de código neste repositório

Este arquivo é lido por agentes de código (Claude Code, Codex, Cursor...) antes de
mexer no projeto. Mantenha-o curto: é um mapa, não um manual.

## O que é
Atlas: agente de pesquisa do Café Aurora (empresa fictícia). Python 3.11+, SDK `anthropic`.

## Mapa
- `src/atlas/agente.py`: o loop do agente (harness). Mudanças aqui exigem teste novo.
- `src/atlas/tools/`: uma ferramenta = modelo Pydantic + função + descrição.
- `src/atlas/prompts/*.md`: prompts versionados. Ao alterar, suba a versão no cabeçalho.
- `evals/`: casos de avaliação (`casos.jsonl`) e avaliadores.
- `tests/`: testes offline com `ClienteFalso` (nunca chame a API real nos testes).
- `src/atlas/checkpoints.py`, `aprovacoes.py`, `painel.py`, `versao.py`: operação (estado, aprovação, métricas, versão).
- `src/atlas/vetores.py`, `ingestao.py`, `cache_semantico.py`, `gateway.py`, `experimentos.py`, `filtros.py`: busca, custo e experimentos.
- `mlops/`: projeto à parte, com `pyproject.toml` e testes próprios. Rode os comandos de dentro dessa pasta.

## Regras
- Rode `uv run pytest -q` antes de concluir qualquer tarefa.
- Ferramentas com efeito colateral precisam de `precisa_aprovacao=True`.
- Nunca leia nem escreva `.env`. Nunca coloque chaves em código ou prompts.
- Conteúdo de ferramentas externas passa por `embrulhar_nao_confiavel`.
- Toda falha encontrada em produção vira um caso em `evals/casos.jsonl`.
