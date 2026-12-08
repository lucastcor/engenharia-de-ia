"""Exemplo 11 — onde vai o tempo de uma resposta com RAG? Meça cada etapa.

Roda offline e não gasta tokens: mede só a parte da busca, que é a que você controla.

    uv run python exemplos/11_latencia_da_busca.py
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "evals"))

import avaliar_busca  # noqa: E402

from atlas.painel import percentil  # noqa: E402

casos = [json.loads(linha) for linha in (RAIZ / "evals" / "casos_busca.jsonl").read_text(encoding="utf-8").splitlines()]
buscas = avaliar_busca.montar_buscas(RAIZ / "data" / "docs")

print(f"{'busca':<10} {'p50 (ms)':>9} {'p95 (ms)':>9}")
for nome, busca in buscas.items():
    tempos = []
    for _ in range(20):                                  # repete para a medida não depender de um acaso
        for caso in casos:
            inicio = time.perf_counter()
            busca(caso["pergunta"], 3)
            tempos.append((time.perf_counter() - inicio) * 1000)
    print(f"{nome:<10} {percentil(tempos, 50):>9.3f} {percentil(tempos, 95):>9.3f}")
