"""Busca vetorial sem dependências, para estudar e testar offline.

Em produção, o vetor de cada texto vem de um modelo de embeddings e mora num banco
vetorial, como o Chroma. Aqui as duas peças são versões de estudo:

- `embutir` não é um modelo: conta os pedaços de 3 letras de cada palavra. Textos com
  palavras parecidas ("reembolso", "reembolsar", "reembolsos") ficam próximos. Sinônimos
  ("reembolso" e "devolução") NÃO ficam: para isso é preciso um modelo de embeddings.
- `ColecaoEmMemoria` imita os métodos de uma coleção do Chroma (`upsert`, `query`,
  `get`, `delete`, `count`). O código que usa uma funciona com a outra.
"""

from __future__ import annotations

import math
import zlib
from typing import Any, Callable

from .tools.conhecimento import normalizar

Vetor = list[float]


def embutir(texto: str, dimensoes: int = 512) -> Vetor:
    """Texto -> vetor de tamanho fixo e comprimento 1 (o "embedding" de estudo)."""
    vetor = [0.0] * dimensoes
    for palavra in normalizar(texto):
        marcada = f"#{palavra}#"                       # "#cafe#": marca o começo e o fim da palavra
        for i in range(len(marcada) - 2):
            pedaco = marcada[i:i + 3]                  # "#ca", "caf", "afe", "fe#"
            vetor[zlib.crc32(pedaco.encode()) % dimensoes] += 1.0
    comprimento = math.hypot(*vetor) or 1.0
    return [v / comprimento for v in vetor]


def cosseno(a: Vetor, b: Vetor) -> float:
    """Similaridade de cosseno de dois vetores de comprimento 1: basta o produto escalar."""
    return sum(x * y for x, y in zip(a, b))


def _combina(metadado: dict[str, Any], onde: dict[str, Any] | None) -> bool:
    return all(metadado.get(campo) == valor for campo, valor in (onde or {}).items())


class ColecaoEmMemoria:
    """Uma coleção de textos com seus vetores, guardada num dicionário."""

    def __init__(self, embutir: Callable[[str], Vetor] = embutir):
        self.embutir = embutir
        self._itens: dict[str, tuple[str, dict[str, Any], Vetor]] = {}   # id -> (texto, metadados, vetor)

    def count(self) -> int:
        return len(self._itens)

    def upsert(self, ids: list[str], documents: list[str], metadatas: list[dict[str, Any]] | None = None) -> None:
        """Insere ou substitui (update + insert): repetir o mesmo id não duplica."""
        metadatas = metadatas or [{} for _ in ids]
        for id_, texto, metadado in zip(ids, documents, metadatas):
            self._itens[id_] = (texto, metadado, self.embutir(texto))

    def delete(self, ids: list[str] | None = None, where: dict[str, Any] | None = None) -> None:
        """Apaga pelos ids ou por um filtro de metadados, como `where={"doc_id": "politicas"}`."""
        alvos = set(ids or [])
        if where:
            alvos |= {id_ for id_, (_, metadado, _) in self._itens.items() if _combina(metadado, where)}
        for id_ in alvos:
            self._itens.pop(id_, None)

    def get(self, where: dict[str, Any] | None = None) -> dict[str, list[Any]]:
        achados = [(id_, texto, m) for id_, (texto, m, _) in self._itens.items() if _combina(m, where)]
        return {"ids": [a[0] for a in achados], "documents": [a[1] for a in achados],
                "metadatas": [a[2] for a in achados]}

    def query(self, query_texts: list[str], n_results: int = 3,
              where: dict[str, Any] | None = None) -> dict[str, list[list[Any]]]:
        """Os `n_results` itens mais próximos de cada consulta.

        O formato é o do Chroma: uma lista por consulta. `distances` é a distância de
        cosseno, 1 - similaridade: 0 quer dizer "igual", 1 quer dizer "nada a ver".
        """
        saida: dict[str, list[list[Any]]] = {"ids": [], "documents": [], "metadatas": [], "distances": []}
        for consulta in query_texts:
            vetor = self.embutir(consulta)
            pontuados = sorted(
                ((1 - cosseno(vetor, v), id_, texto, m) for id_, (texto, m, v) in self._itens.items() if _combina(m, where)),
                key=lambda item: item[0],
            )[:n_results]
            saida["distances"].append([round(p[0], 6) for p in pontuados])
            saida["ids"].append([p[1] for p in pontuados])
            saida["documents"].append([p[2] for p in pontuados])
            saida["metadatas"].append([p[3] for p in pontuados])
        return saida
