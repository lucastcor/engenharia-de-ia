# Imagem enxuta com Python 3.13
FROM python:3.13-slim

# Não rodar como root: se algo der errado, o estrago é menor.
RUN useradd --create-home atlas
WORKDIR /app

# 1) Dependências primeiro. Esta camada só é refeita quando o pyproject.toml muda.
COPY pyproject.toml ./
RUN python -c "import tomllib; print('\n'.join(tomllib.load(open('pyproject.toml', 'rb'))['project']['dependencies']))" > /tmp/deps.txt \
    && pip install --no-cache-dir -r /tmp/deps.txt

# 2) O código do Atlas, que muda sempre. --no-deps: as dependências já estão na camada 1.
COPY README.md ./
COPY src ./src
RUN pip install --no-cache-dir --no-deps .

# 3) Dados, e as pastas onde o Atlas grava (traces, relatórios, memória) passam a ser do usuário atlas.
COPY data ./data
RUN mkdir -p traces saidas && chown -R atlas:atlas data traces saidas

USER atlas
# O pacote instalado fica na pasta de bibliotecas do Python; ATLAS_RAIZ aponta para os dados em /app.
ENV PYTHONUNBUFFERED=1 ATLAS_RAIZ=/app
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/saude')"
# A chave vem do ambiente na hora de rodar: docker run -e ANTHROPIC_API_KEY=... atlas
CMD ["uvicorn", "atlas.api:app", "--host", "0.0.0.0", "--port", "8000"]
