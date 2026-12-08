# Atalhos. Rode "make <alvo>". Requer uv (https://docs.astral.sh/uv/).
.PHONY: instalar testar conversar api avaliar mcp docker

instalar:      ## cria o ambiente e instala tudo
	uv sync --all-extras

testar:        ## testes rápidos, offline, sem custo
	uv run pytest -q

conversar:     ## abre o chat no terminal
	uv run atlas

api:           ## sobe a API em http://localhost:8000/docs
	uv run uvicorn atlas.api:app --reload

avaliar:       ## roda as avaliações contra o modelo real (gasta tokens)
	uv run python evals/rodar_avaliacoes.py --k 1

mcp:           ## inicia o servidor MCP (stdio)
	uv run python -m atlas.servidor_mcp

docker:        ## constrói e roda o container
	docker build -t atlas . && docker run --rm -p 8000:8000 -e ANTHROPIC_API_KEY atlas
