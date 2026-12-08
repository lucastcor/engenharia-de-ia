"""Ferramenta de consulta SQL (somente leitura) sobre as vendas.

Carregamos data/vendas.csv num SQLite em memória. O modelo escreve o SQL;
nós garantimos que só SELECT roda e que o resultado volta pequeno.
"""

from __future__ import annotations

import csv
import re
import sqlite3
from pathlib import Path

from pydantic import BaseModel, Field

from .base import Ferramenta

# Comandos que mudam o banco. `replace` só conta como comando (REPLACE INTO); a função replace(...) pode.
PROIBIDO = re.compile(r"\b(insert|update|delete|drop|alter|create|attach|pragma|replace(?!\s*\())\b", re.I)


def carregar_banco(arquivo_csv: Path) -> sqlite3.Connection:
    con = sqlite3.connect(":memory:", check_same_thread=False)
    con.execute(
        "CREATE TABLE vendas (data TEXT, loja TEXT, produto TEXT, categoria TEXT,"
        " quantidade INTEGER, preco_unitario REAL, total REAL)"
    )
    with arquivo_csv.open(encoding="utf-8") as f:
        linhas = [
            (r["data"], r["loja"], r["produto"], r["categoria"], int(r["quantidade"]),
             float(r["preco_unitario"]), round(int(r["quantidade"]) * float(r["preco_unitario"]), 2))
            for r in csv.DictReader(f)
        ]
    con.executemany("INSERT INTO vendas VALUES (?,?,?,?,?,?,?)", linhas)
    con.commit()
    return con


class SQLEntrada(BaseModel):
    sql: str = Field(description="Uma consulta SELECT em SQLite sobre a tabela 'vendas'")


def criar_ferramentas(arquivo_csv: Path, max_linhas: int = 50) -> list[Ferramenta]:
    con = carregar_banco(arquivo_csv)

    def consultar_vendas(sql: str) -> str:
        consulta = sql.strip().rstrip(";")
        if not consulta.lower().startswith(("select", "with")) or PROIBIDO.search(consulta) or ";" in consulta:
            # Levantar (e não devolver texto) faz o registro marcar o resultado como erro (is_error).
            raise ValueError("Recusado: apenas UMA consulta SELECT é permitida.")
        cursor = con.execute(consulta)
        colunas = [c[0] for c in cursor.description]
        linhas = cursor.fetchmany(max_linhas + 1)
        corte = len(linhas) > max_linhas
        linhas = linhas[:max_linhas]
        tabela = [" | ".join(colunas)] + [" | ".join(str(v) for v in linha) for linha in linhas]
        if corte:
            tabela.append("[... mais linhas omitidas; use GROUP BY/LIMIT para resumir]")
        return "\n".join(tabela) if linhas else "Consulta sem resultados."

    return [
        Ferramenta(
            nome="consultar_vendas",
            descricao=(
                "Executa SQL (SQLite, somente SELECT) na tabela 'vendas' do Café Aurora. "
                "Colunas: data (AAAA-MM-DD), loja, produto, categoria, quantidade, "
                "preco_unitario, total. Use para perguntas com números de vendas, "
                "faturamento, rankings e comparações entre meses ou lojas. Prefira "
                "agregações (SUM, COUNT, GROUP BY) a listar linhas."
            ),
            Entrada=SQLEntrada,
            funcao=consultar_vendas,
        )
    ]
