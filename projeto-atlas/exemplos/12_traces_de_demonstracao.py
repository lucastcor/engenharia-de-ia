"""Exemplo 12 — traces de demonstração para o painel, sem gastar tokens.

O painel do Atlas lê os traces que o agente grava. Quem ainda não conversou com o
modelo de verdade não tem traces. Este script SIMULA uma semana de uso e grava os
registros no mesmo formato do `Tracer`, para você abrir o painel e praticar a leitura.

    uv run python exemplos/12_traces_de_demonstracao.py
    uv run python -m atlas.painel --pasta saidas/traces-demo

Os números são inventados, com uma história escondida: no dia 5, uma versão nova do
prompt entra no ar e a ferramenta de documentos começa a falhar. Ache os dois no painel.
"""

from __future__ import annotations

import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PERGUNTAS = ["Qual foi o faturamento de março?", "Qual é a política de reembolso?", "Compare as lojas em maio.",
             "Quem fornece o leite de aveia?", "A Loja Jardins bateu a meta?", "Que horas abre no domingo?"]
FERRAMENTAS = ["consultar_vendas", "buscar_documentos", "calcular", "ler_documento"]


def simular(pasta: Path, dias: int = 7, por_dia: int = 40, semente: int = 42) -> int:
    sorteio = random.Random(semente)              # semente fixa: o script gera sempre os mesmos traces
    pasta.mkdir(parents=True, exist_ok=True)
    inicio = date(2026, 12, 1)
    total = 0
    for d in range(dias):
        dia = inicio + timedelta(days=d)
        prompt_novo = d >= 4                      # a partir do dia 5, a versão 1.4 do prompt
        linhas = []
        for n in range(por_dia):
            trace_id = f"{d:02d}{n:03d}{sorteio.randrange(16**7):07x}"
            quando = f"{dia.isoformat()}T{8 + n * 10 // por_dia:02d}:{sorteio.randrange(60):02d}:00"
            passos = sorteio.choice([2, 2, 2, 3, 3, 4]) + (1 if prompt_novo else 0)
            duracao = 0.0
            for passo in range(1, passos + 1):
                ms = sorteio.uniform(1500, 4500)
                duracao += ms
                entrada = sorteio.randrange(900, 1500)
                linhas.append({"quando": quando, "trace_id": trace_id, "tipo": "llm", "nome": "claude-opus-5-5",
                               "duracao_ms": round(ms, 1), "passo": passo, "versao_prompt": "1.4" if prompt_novo else "1.3",
                               "modelo": "claude-opus-5-5", "tokens_entrada": entrada, "tokens_saida": sorteio.randrange(80, 400),
                               "cache_lido": 0 if passo == 1 else entrada * 3, "cache_criado": entrada if passo == 1 else 0,
                               "custo_usd": round(sorteio.uniform(0.008, 0.022) * (1.5 if prompt_novo else 1), 6),
                               "stop_reason": "end_turn" if passo == passos else "tool_use"})
                if passo < passos:
                    nome = sorteio.choice(FERRAMENTAS)
                    quebrada = prompt_novo and nome == "ler_documento"
                    ms = sorteio.uniform(4000, 9000) if quebrada else sorteio.uniform(2, 120)
                    duracao += ms
                    linhas.append({"quando": quando, "trace_id": trace_id, "tipo": "ferramenta", "nome": nome,
                                   "duracao_ms": round(ms, 1), "entrada": {}, "saida": "...",
                                   "erro": quebrada or sorteio.random() < 0.01})
            linhas.append({"quando": quando, "trace_id": trace_id, "tipo": "execucao", "nome": "agente",
                           "duracao_ms": round(duracao + 15, 1), "pergunta": sorteio.choice(PERGUNTAS)})
            total += 1
        (pasta / f"{dia.isoformat()}.jsonl").write_text(
            "\n".join(json.dumps(linha, ensure_ascii=False) for linha in linhas) + "\n", encoding="utf-8")
    return total


if __name__ == "__main__":
    destino = RAIZ / "saidas" / "traces-demo"
    print(f"{simular(destino)} execuções simuladas em {destino}")
    sys.exit(0)
