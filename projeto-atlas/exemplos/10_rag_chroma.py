"""Exemplo 10 — o índice do RAG num banco vetorial de verdade: o Chroma.

O Chroma é um banco vetorial aberto que roda dentro do seu programa e grava numa
pasta. Este exemplo usa o MESMO pipeline de ingestão e o MESMO cache semântico do
Atlas: eles só precisam de um objeto com `upsert`, `query` e `delete`.

Rodar (não gasta tokens; o `--with` instala o Chroma só para este comando):
    uv run --with chromadb python exemplos/10_rag_chroma.py
    uv run --with chromadb python exemplos/10_rag_chroma.py --modelo   # usa um modelo de embeddings

Sem `--modelo`, os vetores vêm do "embedding de estudo" do Atlas (conta pedaços de
palavras, não entende sinônimos). Com `--modelo`, o Chroma baixa na primeira vez um
modelo de embeddings pequeno e passa a comparar pelo sentido.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import chromadb
from chromadb import Documents, EmbeddingFunction, Embeddings

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from atlas.cache_semantico import CacheSemantico  # noqa: E402
from atlas.ingestao import sincronizar  # noqa: E402
from atlas.vetores import embutir  # noqa: E402


class EmbeddingDeEstudo(EmbeddingFunction):
    """Diz ao Chroma como transformar textos em vetores: aqui, com o `embutir` do Atlas."""

    def __init__(self) -> None:
        pass

    def __call__(self, input: Documents) -> Embeddings:
        return [embutir(texto) for texto in input]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--modelo", action="store_true", help="usa o modelo de embeddings padrão do Chroma")
    args = parser.parse_args()

    pasta = RAIZ / "saidas" / ("chroma-modelo" if args.modelo else "chroma")
    cliente = chromadb.PersistentClient(path=str(pasta))             # grava em disco: sobrevive ao programa
    opcoes = {} if args.modelo else {"embedding_function": EmbeddingDeEstudo()}
    # "cosine": a distância entre dois textos é 1 - similaridade de cosseno (0 = iguais).
    docs = cliente.get_or_create_collection("docs", configuration={"hnsw": {"space": "cosine"}}, **opcoes)

    relatorio = sincronizar(RAIZ / "data" / "docs", docs, pasta / "manifesto.json")
    print(f"novos: {relatorio.novos} | inalterados: {relatorio.inalterados} | trechos no banco: {docs.count()}")

    for pergunta in ["Posso ser reembolsado?", "Qual é a política de devolução do dinheiro?"]:
        achado = docs.query(query_texts=[pergunta], n_results=1)
        meta, distancia = achado["metadatas"][0][0], achado["distances"][0][0]
        print(f"{pergunta!r} -> {meta['doc_id']} > {meta['secao']} (distância {distancia:.2f})")

    cache = CacheSemantico(cliente.get_or_create_collection("cache", configuration={"hnsw": {"space": "cosine"}}, **opcoes),
                           limiar=0.85)
    cache.guardar("Qual o horário de funcionamento aos domingos?", "Das 8h às 14h (Loja Praia até as 18h).")
    print("cache:", cache.buscar("qual horário de funcionamento no domingo"))
    print("cache:", cache.buscar("Qual foi o faturamento de março?"))


if __name__ == "__main__":
    main()
