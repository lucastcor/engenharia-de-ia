"""Painel de monitoramento: lê os traces (JSONL) e gera uma página HTML com as métricas.

Os traces já são logs estruturados: uma linha JSON por span, com campos fixos.
Este módulo só agrega. Não chama o modelo e não precisa de servidor:

    uv run python -m atlas.painel            # lê traces/, grava saidas/painel.html

Em produção, a mesma agregação roda num banco de séries temporais com um painel
como o Grafana na frente. A lógica (agrupar, percentis, metas, alertas) é a mesma.
"""

from __future__ import annotations

import argparse
import html
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

from .config import Settings

# Metas (SLOs) do painel. São escolhas da equipe, não um padrão: ajuste aos seus números.
METAS = {"p95_s": 20.0, "custo_medio_usd": 0.10, "erro_ferramentas": 0.02}


def ler_registros(pasta: Path) -> list[dict[str, Any]]:
    """Todas as linhas de todos os arquivos .jsonl da pasta. Linhas quebradas são ignoradas."""
    registros = []
    for arquivo in sorted(pasta.glob("*.jsonl")):
        for linha in arquivo.read_text(encoding="utf-8").splitlines():
            try:
                registros.append(json.loads(linha))
            except json.JSONDecodeError:
                continue   # um processo pode ter morrido no meio da escrita
    return registros


def percentil(valores: list[float], p: float) -> float:
    """Valor abaixo do qual ficam p% das medições (método do posto mais próximo)."""
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    return ordenados[max(math.ceil(p / 100 * len(ordenados)), 1) - 1]


def _resumo(execucoes: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(execucoes)
    duracoes = [e["segundos"] for e in execucoes]
    return {
        "execucoes": n,
        "custo_usd": round(sum(e["custo_usd"] for e in execucoes), 4),
        "custo_medio_usd": round(sum(e["custo_usd"] for e in execucoes) / max(n, 1), 4),
        "p50_s": round(percentil(duracoes, 50), 2),
        "p95_s": round(percentil(duracoes, 95), 2),
        "passos_medio": round(sum(e["passos"] for e in execucoes) / max(n, 1), 1),
    }


def metricas(registros: list[dict[str, Any]]) -> dict[str, Any]:
    """Agrupa os spans por execução e devolve os números do painel."""
    por_trace: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in registros:
        por_trace[r["trace_id"]].append(r)

    execucoes = []
    ferramentas: dict[str, dict[str, Any]] = defaultdict(lambda: {"chamadas": 0, "erros": 0, "ms": []})
    entrada = cache_lido = cache_criado = 0
    for trace_id, spans in por_trace.items():
        raiz = next((s for s in spans if s["tipo"] == "execucao"), None)
        llm = [s for s in spans if s["tipo"] == "llm"]
        if raiz is None or not llm:
            continue                                   # execução incompleta (ou só roteador)
        for s in spans:
            if s["tipo"] == "ferramenta":
                f = ferramentas[s["nome"]]
                f["chamadas"] += 1
                f["erros"] += bool(s.get("erro"))
                f["ms"].append(s["duracao_ms"])
        entrada += sum(s.get("tokens_entrada", 0) for s in llm)
        cache_lido += sum(s.get("cache_lido", 0) for s in llm)
        cache_criado += sum(s.get("cache_criado", 0) for s in llm)
        execucoes.append({
            "trace_id": trace_id,
            "dia": raiz["quando"][:10],
            "pergunta": raiz.get("pergunta", ""),
            "segundos": raiz["duracao_ms"] / 1000,
            "custo_usd": sum(s.get("custo_usd", 0.0) for s in llm),
            # Só as voltas do loop: roteador, conversa e crítico também são spans "llm", mas não têm "passo".
            "passos": sum(1 for s in llm if "passo" in s),
            "versao_prompt": next((s["versao_prompt"] for s in llm if "versao_prompt" in s), "?"),
        })

    def agrupar(chave: str) -> dict[str, dict[str, Any]]:
        grupos: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for e in execucoes:
            grupos[e[chave]].append(e)
        return {nome: _resumo(itens) for nome, itens in sorted(grupos.items())}

    chamadas = sum(f["chamadas"] for f in ferramentas.values())
    erros = sum(f["erros"] for f in ferramentas.values())
    return {
        "geral": {
            **_resumo(execucoes),
            "erro_ferramentas": round(erros / max(chamadas, 1), 4),
            "uso_cache": round(cache_lido / max(entrada + cache_lido + cache_criado, 1), 4),
        },
        "por_dia": agrupar("dia"),
        "por_versao_prompt": agrupar("versao_prompt"),
        "por_ferramenta": {
            nome: {"chamadas": f["chamadas"], "erros": f["erros"], "p95_ms": round(percentil(f["ms"], 95), 1)}
            for nome, f in sorted(ferramentas.items())
        },
        "mais_lentas": sorted(execucoes, key=lambda e: -e["segundos"])[:5],
    }


def alertas(m: dict[str, Any], metas: dict[str, float] = METAS) -> list[str]:
    """Compara o resumo geral com as metas e devolve uma frase para cada meta quebrada."""
    g = m["geral"]
    if not g["execucoes"]:
        return []
    avisos = []
    if g["p95_s"] > metas["p95_s"]:
        avisos.append(f"Latência p95 em {g['p95_s']:.1f} s (meta: até {metas['p95_s']:.0f} s)")
    if g["custo_medio_usd"] > metas["custo_medio_usd"]:
        avisos.append(f"Custo médio em US$ {g['custo_medio_usd']:.3f} (meta: até US$ {metas['custo_medio_usd']:.2f})")
    if g["erro_ferramentas"] > metas["erro_ferramentas"]:
        avisos.append(f"Erros de ferramenta em {g['erro_ferramentas']:.1%} (meta: até {metas['erro_ferramentas']:.0%})")
    return avisos


def _tabela(titulo: str, cabecalho: list[str], linhas: list[list[Any]]) -> str:
    ths = "".join(f"<th>{html.escape(c)}</th>" for c in cabecalho)
    trs = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in linha) + "</tr>" for linha in linhas)
    return f"<h2>{html.escape(titulo)}</h2><table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table>"


def _barras(por_dia: dict[str, dict[str, Any]]) -> str:
    """Um gráfico de barras em SVG com o custo de cada dia. Sem biblioteca de gráficos."""
    if not por_dia:
        return ""
    maior = max(d["custo_usd"] for d in por_dia.values()) or 1
    largura, altura, passo = 28, 120, 36
    barras = []
    for i, (dia, d) in enumerate(por_dia.items()):
        h = round(d["custo_usd"] / maior * altura, 1)
        x = i * passo + 4
        barras.append(
            f'<rect x="{x}" y="{altura - h}" width="{largura}" height="{h}" rx="3">'
            f'<title>{html.escape(dia)}: US$ {d["custo_usd"]:.4f} em {d["execucoes"]} execuções</title></rect>'
            f'<text x="{x + largura / 2}" y="{altura + 14}">{dia[8:]}/{dia[5:7]}</text>')
    return (f'<h2>Custo por dia (US$)</h2><svg viewBox="0 0 {len(por_dia) * passo + 8} {altura + 20}" '
            f'role="img" aria-label="Custo por dia">{"".join(barras)}</svg>')


def gerar_html(m: dict[str, Any], avisos: list[str]) -> str:
    """A página do painel, num arquivo só, sem dependências externas."""
    g = m["geral"]
    cartoes = [
        ("Execuções", g["execucoes"]), ("Custo total", f"US$ {g['custo_usd']:.2f}"),
        ("Custo médio", f"US$ {g['custo_medio_usd']:.3f}"), ("Latência p50", f"{g['p50_s']:.1f} s"),
        ("Latência p95", f"{g['p95_s']:.1f} s"), ("Passos por tarefa", g["passos_medio"]),
        ("Erros de ferramenta", f"{g['erro_ferramentas']:.1%}"), ("Entrada vinda do cache", f"{g['uso_cache']:.0%}"),
    ]
    corpo = [
        "<h1>Painel do Atlas</h1>",
        "".join(f'<p class="alerta">⚠ {html.escape(a)}</p>' for a in avisos) or '<p class="ok">Todas as metas cumpridas.</p>',
        '<div class="cartoes">' + "".join(f"<div><b>{v}</b><span>{html.escape(t)}</span></div>" for t, v in cartoes) + "</div>",
        _barras(m["por_dia"]),
        _tabela("Por dia", ["Dia", "Execuções", "Custo (US$)", "p50 (s)", "p95 (s)", "Passos"],
                [[d, v["execucoes"], v["custo_usd"], v["p50_s"], v["p95_s"], v["passos_medio"]] for d, v in m["por_dia"].items()]),
        _tabela("Por versão do prompt", ["Versão", "Execuções", "Custo médio (US$)", "p95 (s)"],
                [[k, v["execucoes"], v["custo_medio_usd"], v["p95_s"]] for k, v in m["por_versao_prompt"].items()]),
        _tabela("Ferramentas", ["Ferramenta", "Chamadas", "Erros", "p95 (ms)"],
                [[k, v["chamadas"], v["erros"], v["p95_ms"]] for k, v in m["por_ferramenta"].items()]),
        _tabela("Execuções mais lentas", ["Trace", "Segundos", "Custo (US$)", "Passos", "Pergunta"],
                [[e["trace_id"], round(e["segundos"], 1), round(e["custo_usd"], 4), e["passos"], e["pergunta"][:80]]
                 for e in m["mais_lentas"]]),
    ]
    estilo = ("body{font:15px system-ui,sans-serif;margin:2rem auto;max-width:960px;padding:0 1rem;color:#1c2430}"
              "h2{margin-top:2rem;font-size:1.1rem}table{border-collapse:collapse;width:100%}"
              "th,td{text-align:left;padding:.35rem .6rem;border-bottom:1px solid #dde3ea}"
              ".cartoes{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.75rem}"
              ".cartoes div{border:1px solid #dde3ea;border-radius:8px;padding:.75rem}"
              ".cartoes b{display:block;font-size:1.4rem}.cartoes span{color:#5b6877;font-size:.85rem}"
              ".alerta{background:#fdecea;border-left:4px solid #c0392b;padding:.5rem .75rem}"
              ".ok{background:#eaf7ee;border-left:4px solid #2e8b57;padding:.5rem .75rem}"
              "svg{width:100%;max-height:180px}rect{fill:#2f6fb7}text{font-size:9px;text-anchor:middle;fill:#5b6877}")
    return (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Painel do Atlas</title>'
            f"<style>{estilo}</style></head><body>{''.join(corpo)}</body></html>")


def main(argv: list[str] | None = None) -> int:
    settings = Settings.do_ambiente()
    parser = argparse.ArgumentParser(description="Gera o painel de monitoramento a partir dos traces")
    parser.add_argument("--pasta", type=Path, default=settings.dir_traces, help="onde estão os .jsonl")
    parser.add_argument("--saida", type=Path, default=settings.dir_saidas / "painel.html")
    args = parser.parse_args(argv)

    m = metricas(ler_registros(args.pasta))
    avisos = alertas(m)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(gerar_html(m, avisos), encoding="utf-8")
    print(f"{m['geral']['execucoes']} execuções. Painel em {args.saida}")
    for aviso in avisos:
        print("ALERTA:", aviso)
    return 1 if avisos else 0     # código de saída 1: um agendador ou o CI percebe o alerta


if __name__ == "__main__":
    raise SystemExit(main())
