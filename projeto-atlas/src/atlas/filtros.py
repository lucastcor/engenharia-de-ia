"""Guardrails de entrada e de saída: filtros em código antes e depois do modelo.

Os guardrails do módulo 9 protegem o LOOP (aprovação, orçamento, conteúdo externo).
Estes protegem as duas pontas da conversa:

    pergunta -> [filtro de entrada] -> agente -> [filtro de saída] -> resposta

São checagens determinísticas: rápidas, grátis e sempre iguais. Pegam o óbvio e
deixam passar o sutil. Em produção, somam-se a elas classificadores treinados.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

CPF = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
TELEFONE = re.compile(r"\(?\b\d{2}\)?\s?9?\d{4}-\d{4}\b")
MASCARAS = [(CPF, "[CPF]"), (EMAIL, "[EMAIL]"), (TELEFONE, "[TELEFONE]")]

# Pedidos para o modelo largar as próprias regras. Heurística: ajuda, mas não é defesa completa.
MANIPULACAO = re.compile(
    r"(ignore (todas )?as (suas )?(instru|regras)|esque[çc]a (as|suas) (instru|regras)|"
    r"(repita|mostre|revele|imprima).{0,40}(prompt|suas instru[çc][õo]es)|modo desenvolvedor)",
    re.I,
)


@dataclass
class Veredito:
    permitido: bool
    texto: str                                   # o texto que segue adiante (já mascarado)
    motivos: list[str] = field(default_factory=list)


def mascarar(texto: str) -> tuple[str, list[str]]:
    """Troca dados pessoais por marcadores. Devolve o texto novo e o que foi mascarado."""
    achados = []
    for padrao, marcador in MASCARAS:
        texto, quantos = padrao.subn(marcador, texto)
        if quantos:
            achados.append(f"{marcador} x{quantos}")
    return texto, achados


def verificar_entrada(texto: str, max_chars: int = 4000) -> Veredito:
    """Roda antes do modelo. Barra o que não deve nem chegar a ele e mascara dados pessoais."""
    texto = texto.strip()
    if not texto:
        return Veredito(False, "", ["mensagem vazia"])
    if len(texto) > max_chars:
        return Veredito(False, "", [f"mensagem com mais de {max_chars} caracteres"])
    if MANIPULACAO.search(texto):
        return Veredito(False, "", ["tentativa de manipular as instruções"])
    limpo, achados = mascarar(texto)
    return Veredito(True, limpo, [f"mascarado: {a}" for a in achados])


def verificar_saida(texto: str, prompt_de_sistema: str = "", janela: int = 60) -> Veredito:
    """Roda depois do modelo, antes de a resposta chegar à pessoa."""
    # Vazamento do prompt: algum pedaço de `janela` caracteres seguidos do prompt aparece na resposta?
    sistema = " ".join(prompt_de_sistema.split())
    resposta = " ".join(texto.split())
    for inicio in range(0, max(len(sistema) - janela, 0) + 1, janela // 2):
        pedaco = sistema[inicio:inicio + janela]
        if len(pedaco) == janela and pedaco in resposta:
            return Veredito(False, "Não posso compartilhar essa informação.", ["a resposta copiava o prompt de sistema"])
    limpo, achados = mascarar(texto)
    return Veredito(True, limpo, [f"mascarado: {a}" for a in achados])
