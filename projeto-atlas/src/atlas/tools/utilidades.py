"""Ferramentas pequenas: calculadora segura, data de hoje e salvar relatório."""

from __future__ import annotations

import ast
import operator
import re
import unicodedata
from datetime import date
from pathlib import Path

from pydantic import BaseModel, Field

from .base import Ferramenta

# Calculadora: avaliamos a árvore da expressão. NUNCA use eval() com texto do modelo.
def _potencia(base: float, expoente: float) -> float:
    # Sem limite, "9**9**9" travaria o processo calculando um número gigante.
    if abs(expoente) > 100:
        raise ValueError("Expoente grande demais (máximo 100)")
    return operator.pow(base, expoente)


_OPERADORES = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: _potencia, ast.Mod: operator.mod,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def _avaliar(no: ast.AST) -> float:
    if isinstance(no, ast.Constant) and isinstance(no.value, (int, float)):
        return no.value
    if isinstance(no, ast.BinOp) and type(no.op) in _OPERADORES:
        return _OPERADORES[type(no.op)](_avaliar(no.left), _avaliar(no.right))
    if isinstance(no, ast.UnaryOp) and type(no.op) in _OPERADORES:
        return _OPERADORES[type(no.op)](_avaliar(no.operand))
    raise ValueError("Só números e + - * / ** % ( ) são permitidos")


class CalcEntrada(BaseModel):
    expressao: str = Field(description="Expressão aritmética, ex.: '(1520.5 - 1310) / 1310 * 100'")


class VazioEntrada(BaseModel):
    pass


class RelatorioEntrada(BaseModel):
    titulo: str = Field(description="Título curto do relatório")
    conteudo: str = Field(description="Texto completo em Markdown")


def criar_ferramentas(pasta_saidas: Path) -> list[Ferramenta]:
    def calcular(expressao: str) -> str:
        valor = _avaliar(ast.parse(expressao, mode="eval").body)
        return f"{expressao} = {round(valor, 6)}"

    def data_de_hoje() -> str:
        return date.today().isoformat()

    def salvar_relatorio(titulo: str, conteudo: str) -> str:
        pasta_saidas.mkdir(parents=True, exist_ok=True)
        sem_acento = unicodedata.normalize("NFKD", titulo.lower()).encode("ascii", "ignore").decode()
        nome = re.sub(r"[^a-z0-9]+", "-", sem_acento).strip("-")[:60] or "relatorio"
        caminho = pasta_saidas / f"{nome}.md"
        caminho.write_text(f"# {titulo}\n\n{conteudo}\n", encoding="utf-8")
        return f"Relatório salvo em {caminho.name}"

    return [
        Ferramenta(
            nome="calcular",
            descricao=(
                "Calcula expressões aritméticas com precisão. Use SEMPRE para contas "
                "(variação percentual, médias, somas) em vez de calcular de cabeça."
            ),
            Entrada=CalcEntrada,
            funcao=calcular,
        ),
        Ferramenta(
            nome="data_de_hoje",
            descricao="Devolve a data de hoje (AAAA-MM-DD). Use para perguntas relativas a 'hoje', 'este mês' etc.",
            Entrada=VazioEntrada,
            funcao=data_de_hoje,
        ),
        Ferramenta(
            nome="salvar_relatorio",
            descricao=(
                "Salva um relatório em Markdown na pasta de saídas. Use apenas quando o "
                "usuário pedir explicitamente um relatório ou arquivo. Requer aprovação humana."
            ),
            Entrada=RelatorioEntrada,
            funcao=salvar_relatorio,
            precisa_aprovacao=True,
            somente_leitura=False,
        ),
    ]
