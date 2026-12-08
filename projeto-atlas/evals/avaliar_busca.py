"""Avalia a BUSCA do RAG, separada do modelo. Roda offline e não custa nada.

Uso:
    uv run python evals/avaliar_busca.py                 # compara as três buscas
    uv run python evals/avaliar_busca.py --minimo 0.9    # portão: falha se o recall@3 do BM25 ficar abaixo

Cada caso de `casos_busca.jsonl` tem uma pergunta e o trecho que DEVERIA ser achado
("documento > seção"). Duas medidas:
- recall@k: em quantos casos o trecho certo apareceu entre os k primeiros;
- MRR: a média de 1/posição do trecho certo (1 se veio em 1º, 0,5 em 2º, 0 se não veio).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Callable

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from atlas.tools.conhecimento import Indice  # noqa: E402
from atlas.vetores import ColecaoEmMemoria  # noqa: E402

Busca = Callable[[str, int], list[str]]      # (pergunta, k) -> ["documento > seção", ...], do melhor ao pior


def recall_em_k(posicoes: list[int | None], k: int) -> float:
    """Fração dos casos em que o trecho certo ficou entre os k primeiros."""
    return sum(1 for p in posicoes if p is not None and p <= k) / max(len(posicoes), 1)


def mrr(posicoes: list[int | None]) -> float:
    """Mean Reciprocal Rank: média de 1/posição (0 quando o trecho certo não apareceu)."""
    return sum(1 / p for p in posicoes if p is not None) / max(len(posicoes), 1)


def combinar(*listas: list[str], k: int = 60) -> list[str]:
    """Reciprocal Rank Fusion (módulo 8): quem aparece bem em várias listas, sobe."""
    nota: dict[str, float] = {}
    for lista in listas:
        for posicao, item in enumerate(lista, start=1):
            nota[item] = nota.get(item, 0) + 1 / (k + posicao)
    return sorted(nota, key=nota.get, reverse=True)


def montar_buscas(pasta_docs: Path) -> dict[str, Busca]:
    indice = Indice(pasta_docs)
    colecao = ColecaoEmMemoria()
    colecao.upsert(
        ids=[f"{t.doc_id} > {t.secao}" for t in indice.trechos],
        documents=[f"{t.secao}\n{t.texto}" for t in indice.trechos],
    )

    def bm25(pergunta: str, k: int) -> list[str]:
        return [f"{t.doc_id} > {t.secao}" for _, t in indice.buscar(pergunta, k)]

    def vetorial(pergunta: str, k: int) -> list[str]:
        return colecao.query(query_texts=[pergunta], n_results=k)["ids"][0]

    def hibrida(pergunta: str, k: int) -> list[str]:
        return combinar(bm25(pergunta, 10), vetorial(pergunta, 10))[:k]

    return {"bm25": bm25, "vetorial": vetorial, "hibrida": hibrida}


def avaliar(busca: Busca, casos: list[dict[str, str]], k: int = 5) -> list[int | None]:
    """A posição (1, 2, 3...) do trecho esperado em cada caso, ou `None` se não veio nos k primeiros."""
    posicoes: list[int | None] = []
    for caso in casos:
        achados = busca(caso["pergunta"], k)
        posicoes.append(achados.index(caso["esperado"]) + 1 if caso["esperado"] in achados else None)
    return posicoes


def main() -> int:
    parser = argparse.ArgumentParser(description="Avalia a busca do RAG (offline, custo zero)")
    parser.add_argument("--minimo", type=float, default=0.0, help="recall@3 mínimo da busca escolhida")
    parser.add_argument("--busca", default="bm25", choices=["bm25", "vetorial", "hibrida"])
    args = parser.parse_args()

    casos = [json.loads(linha) for linha in (RAIZ / "evals" / "casos_busca.jsonl").read_text(encoding="utf-8").splitlines() if linha.strip()]
    buscas = montar_buscas(RAIZ / "data" / "docs")
    print(f"{len(casos)} casos\n{'busca':<10} {'recall@1':>9} {'recall@3':>9} {'MRR':>6}")
    resultados = {}
    for nome, busca in buscas.items():
        posicoes = avaliar(busca, casos)
        resultados[nome] = posicoes
        print(f"{nome:<10} {recall_em_k(posicoes, 1):>9.0%} {recall_em_k(posicoes, 3):>9.0%} {mrr(posicoes):>6.2f}")
    for caso, posicao in zip(casos, resultados[args.busca]):
        if posicao is None or posicao > 3:
            print(f"  FALHOU ({args.busca}): {caso['pergunta']!r} -> esperava {caso['esperado']!r}")
    return 0 if recall_em_k(resultados[args.busca], 3) >= args.minimo else 1


if __name__ == "__main__":
    sys.exit(main())
