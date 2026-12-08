"""Cache semântico: devolve uma resposta já pronta quando chega uma pergunta parecida.

Um cache comum só acerta se a pergunta for idêntica, letra por letra. O semântico
compara os vetores das perguntas: "qual o horário de domingo?" e "que horas abre no
domingo?" podem cair na mesma resposta guardada, sem chamar o modelo.

É a otimização mais arriscada do curso: uma resposta errada do cache sai rápida,
barata e errada. Por isso este cache tem três travas: um limiar alto de semelhança,
um prazo de validade e um escopo (quem pode ler o quê).
"""

from __future__ import annotations

import hashlib
import time
from typing import Any, Callable, Protocol


class Colecao(Protocol):
    """O que o cache precisa do banco vetorial. Uma coleção do Chroma (com distância de cosseno) serve."""

    def upsert(self, ids: list[str], documents: list[str], metadatas: list[dict[str, Any]]) -> None: ...

    def query(self, query_texts: list[str], n_results: int, where: dict[str, Any]) -> dict[str, list[list[Any]]]: ...

    def delete(self, ids: list[str]) -> None: ...


class CacheSemantico:
    def __init__(self, colecao: Colecao, limiar: float = 0.92, validade_s: float = 3600.0,
                 relogio: Callable[[], float] = time.time):
        self.colecao = colecao
        self.limiar = limiar              # semelhança mínima (0 a 1) para aceitar uma resposta guardada
        self.validade_s = validade_s
        self.relogio = relogio            # trocável nos testes, para "viajar no tempo"
        self.acertos = 0
        self.faltas = 0

    def buscar(self, pergunta: str, escopo: str = "geral") -> str | None:
        """A resposta guardada para uma pergunta parecida, ou `None`."""
        r = self.colecao.query(query_texts=[pergunta], n_results=1, where={"escopo": escopo})
        if r["ids"][0]:
            id_, metadado, distancia = r["ids"][0][0], r["metadatas"][0][0], r["distances"][0][0]
            if metadado["expira_em"] <= self.relogio():
                self.colecao.delete(ids=[id_])                 # venceu: sai do cache
            elif 1 - distancia >= self.limiar:
                self.acertos += 1
                return metadado["resposta"]
        self.faltas += 1
        return None

    def guardar(self, pergunta: str, resposta: str, escopo: str = "geral") -> None:
        id_ = hashlib.sha256(f"{escopo}\n{pergunta}".encode("utf-8")).hexdigest()[:24]
        self.colecao.upsert(ids=[id_], documents=[pergunta], metadatas=[{
            "escopo": escopo, "resposta": resposta, "expira_em": self.relogio() + self.validade_s}])

    @property
    def taxa_de_acerto(self) -> float:
        return self.acertos / max(self.acertos + self.faltas, 1)
