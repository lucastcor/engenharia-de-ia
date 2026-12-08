"""Roda o conjunto de avaliação contra o agente REAL (gasta tokens!).

    python evals/rodar_avaliacoes.py                 # 1 tentativa por caso
    python evals/rodar_avaliacoes.py --k 3 --juiz    # 3 tentativas + LLM-juiz
    python evals/rodar_avaliacoes.py --filtro meta   # só casos cujo id contém 'meta'

Sai com código 1 se a taxa de aprovação ficar abaixo de --minimo (útil no CI).
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from dataclasses import replace
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from atlas.config import Settings  # noqa: E402
from atlas.fabrica import criar_atlas  # noqa: E402
from avaliadores import (  # noqa: E402
    evitou_ferramentas, juiz_llm, padroes_ausentes, padroes_presentes, pass_at_k, pass_hat_k, usou_ferramentas,
)

PASTA = Path(__file__).resolve().parent


def carregar_casos(filtro: str | None = None) -> list[dict]:
    casos = [json.loads(linha) for linha in (PASTA / "casos.jsonl").read_text(encoding="utf-8").splitlines() if linha.strip()]
    return [c for c in casos if not filtro or filtro in c["id"]]


def avaliar(caso: dict, resultado, cliente=None, modelo_juiz: str | None = None) -> dict:
    checagens = {}
    if caso.get("padroes"):
        checagens["padroes"] = padroes_presentes(resultado.resposta, caso["padroes"])
    if caso.get("proibidos"):
        checagens["proibidos"] = padroes_ausentes(resultado.resposta, caso["proibidos"])
    if caso.get("ferramentas"):
        checagens["ferramentas"] = usou_ferramentas(resultado.ferramentas_usadas, caso["ferramentas"])
    if caso.get("ferramentas_proibidas"):
        checagens["ferramentas_proibidas"] = evitou_ferramentas(resultado.ferramentas_usadas, caso["ferramentas_proibidas"])
    if cliente is not None and caso.get("rubrica"):
        checagens["juiz"] = juiz_llm(cliente, modelo_juiz, caso["pergunta"], resultado.resposta, caso["rubrica"])
    return {
        "aprovado": all(ok for ok, _ in checagens.values()) and resultado.motivo_parada == "fim",
        "checagens": {nome: {"ok": ok, "detalhe": det} for nome, (ok, det) in checagens.items()},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=1, help="tentativas por caso")
    ap.add_argument("--juiz", action="store_true", help="usa LLM-como-juiz nos casos com rubrica")
    ap.add_argument("--filtro")
    ap.add_argument("--minimo", type=float, default=0.8, help="taxa mínima para passar (0-1)")
    args = ap.parse_args()

    base = Settings.do_ambiente()
    linhas, total_custo = [], 0.0
    for caso in carregar_casos(args.filtro):
        sucessos = 0
        for tentativa in range(args.k):
            # Cada tentativa num ambiente limpo: memória nova, sem vazamento entre casos.
            with tempfile.TemporaryDirectory() as tmp:
                settings = replace(base, arquivo_memoria=Path(tmp) / "memoria.json", dir_traces=PASTA / "traces")
                agente = criar_atlas(settings)
                r = agente.executar(caso["pergunta"])
                nota = avaliar(caso, r, agente.cliente if args.juiz else None, settings.modelo_juiz)
            total_custo += r.custo_usd
            sucessos += nota["aprovado"]
            linhas.append({"caso": caso["id"], "tentativa": tentativa, "custo_usd": r.custo_usd,
                           "passos": r.passos, "trace_id": r.trace_id, "resposta": r.resposta, **nota})
            marca = "PASSOU" if nota["aprovado"] else "FALHOU"
            print(f"{marca:7} {caso['id']:24} passos={r.passos:2} US$ {r.custo_usd:.4f}")
            for nome, ch in nota["checagens"].items():
                if not ch["ok"]:
                    print(f"        - {nome}: {ch['detalhe']}")
        if args.k > 1:
            print(f"        pass@{args.k}={pass_at_k(args.k, sucessos, args.k):.2f}  pass^{args.k}={pass_hat_k(args.k, sucessos, args.k):.2f}")

    taxa = sum(item["aprovado"] for item in linhas) / max(len(linhas), 1)
    saida = PASTA / "resultados" / f"{datetime.now():%Y%m%d-%H%M%S}.json"
    saida.parent.mkdir(exist_ok=True)
    saida.write_text(json.dumps(linhas, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nTaxa de aprovação: {taxa:.0%}  |  custo total: US$ {total_custo:.4f}  |  detalhes: {saida.name}")
    return 0 if taxa >= args.minimo else 1


if __name__ == "__main__":
    sys.exit(main())
