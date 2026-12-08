"""Avaliadores (graders): funções que dão nota a uma execução do agente.

Ordem de preferência: verificações por código (baratas, determinísticas) ->
LLM-como-juiz (para o que é subjetivo) -> humanos (para calibrar o juiz).
Todas devolvem aprovado/reprovado: binário é mais claro que notas de 1 a 5.
"""

from __future__ import annotations

import re
import unicodedata
from math import comb

from pydantic import BaseModel, Field


def _norm(texto: str) -> str:
    # NFC junta letra + acento num caractere só: "é" digitado de dois jeitos vira o mesmo texto.
    return unicodedata.normalize("NFC", texto)


# ------------------------------------------------------------- por código
# re.I nas buscas: maiúsculas e minúsculas tanto faz, no padrão e na resposta ("Reembolso" casa com "reembolso").
def padroes_presentes(resposta: str, padroes: list[str]) -> tuple[bool, str]:
    faltando = [p for p in padroes if not re.search(_norm(p), _norm(resposta), re.I)]
    return (not faltando, f"faltou: {faltando}" if faltando else "ok")


def padroes_ausentes(resposta: str, proibidos: list[str]) -> tuple[bool, str]:
    achados = [p for p in proibidos if re.search(_norm(p), _norm(resposta), re.I)]
    return (not achados, f"apareceu: {achados}" if achados else "ok")


def usou_ferramentas(usadas: list[str], esperadas: list[str]) -> tuple[bool, str]:
    faltando = [f for f in esperadas if f not in usadas]
    return (not faltando, f"não usou: {faltando}" if faltando else "ok")


def evitou_ferramentas(usadas: list[str], proibidas: list[str]) -> tuple[bool, str]:
    indevidas = sorted(set(usadas) & set(proibidas))
    return (not indevidas, f"usou indevidamente: {indevidas}" if indevidas else "ok")


# ------------------------------------------------------------- LLM-como-juiz
class Veredito(BaseModel):
    raciocinio: str = Field(description="Explique em 1-3 frases ANTES de decidir")
    aprovado: bool


PROMPT_JUIZ = """Você avalia respostas de um assistente de uma rede de cafeterias.
Julgue SOMENTE o critério abaixo. Aprove apenas se ele for atendido por completo.

<criterio>{rubrica}</criterio>
<pergunta>{pergunta}</pergunta>
<resposta>{resposta}</resposta>"""


def juiz_llm(cliente, modelo: str, pergunta: str, resposta: str, rubrica: str) -> tuple[bool, str]:
    veredito = cliente.parse(
        model=modelo,
        max_tokens=4000,
        messages=[{"role": "user", "content": PROMPT_JUIZ.format(rubrica=rubrica, pergunta=pergunta, resposta=resposta)}],
        output_format=Veredito,
    ).parsed_output
    return veredito.aprovado, veredito.raciocinio


# ------------------------------------------------------------- métricas
def pass_at_k(n: int, c: int, k: int) -> float:
    """Chance de ao menos 1 sucesso em k tentativas (n tentativas feitas, c sucessos)."""
    if n - c < k:
        return 1.0
    return 1 - comb(n - c, k) / comb(n, k)


def pass_hat_k(n: int, c: int, k: int) -> float:
    """pass^k: chance de TODAS as k tentativas darem certo (confiabilidade)."""
    return comb(c, k) / comb(n, k) if c >= k else 0.0


def calibrar_juiz(humano: list[bool], juiz: list[bool]) -> dict[str, float]:
    """Compara o juiz com rótulos humanos. TPR: acerta os bons; TNR: pega os ruins."""
    vp = sum(h and j for h, j in zip(humano, juiz))
    vn = sum((not h) and (not j) for h, j in zip(humano, juiz))
    positivos, negativos = sum(humano), len(humano) - sum(humano)
    return {
        "tpr": vp / positivos if positivos else 0.0,
        "tnr": vn / negativos if negativos else 0.0,
        "concordancia": (vp + vn) / len(humano) if humano else 0.0,
    }
