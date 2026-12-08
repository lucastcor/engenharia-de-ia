"""Feature flags e testes A/B: lançar uma mudança de prompt para uma parte dos usuários e medir.

As avaliações do módulo 11 dizem se o prompt novo é melhor nos SEUS casos. O teste
A/B diz se ele é melhor com usuários de verdade. Aqui ficam as três peças:

- `variante`: decide, de forma estável, em que grupo cada usuário cai;
- `Flags`: liga, desliga e dosa o experimento por um arquivo JSON, sem novo deploy;
- `comparar`: diz se a diferença entre os grupos é maior do que o acaso explicaria.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path


def balde(experimento: str, unidade: str) -> float:
    """Um número de 0 a 1 (sem chegar a 1) que é sempre o mesmo para o mesmo par.

    Usa SHA-256 em vez de `random`: sem sorteio, o usuário cai no mesmo grupo em todo
    pedido e em todo servidor. O nome do experimento entra na conta para que quem
    caiu no grupo B de um experimento não caia sempre no B dos outros.
    """
    resumo = hashlib.sha256(f"{experimento}:{unidade}".encode("utf-8")).hexdigest()
    return int(resumo[:8], 16) / 16**8


def variante(experimento: str, unidade: str, pesos: dict[str, float]) -> str:
    """Escolhe uma variante conforme os pesos, por exemplo `{"controle": 90, "candidato": 10}`."""
    ponto = balde(experimento, unidade) * sum(pesos.values())
    acumulado = 0.0
    for nome, peso in pesos.items():
        acumulado += peso
        if ponto < acumulado:
            return nome
    return next(iter(pesos))          # só acontece se todos os pesos forem zero


class Flags:
    """Lê as flags de um arquivo JSON a cada consulta: mudar o arquivo muda o comportamento na hora.

    Formato: `{"prompt_sistema": {"ativo": true, "variantes": {"controle": 90, "candidato": 10}}}`
    """

    def __init__(self, arquivo: Path):
        self.arquivo = arquivo

    def variante(self, nome: str, unidade: str, padrao: str = "controle") -> str:
        try:
            flag = json.loads(self.arquivo.read_text(encoding="utf-8"))[nome]
            if not flag.get("ativo") or not flag.get("variantes"):
                return padrao             # "ativo": false é o botão de desligar
            return variante(nome, unidade, flag["variantes"])
        except (OSError, KeyError, ValueError, TypeError, AttributeError):
            return padrao                 # arquivo sumiu, quebrou ou veio com outra forma? Versão segura.


def comparar(sucessos_a: int, total_a: int, sucessos_b: int, total_b: int) -> dict[str, float]:
    """Teste z para duas proporções: a diferença entre A e B pode ser só sorte?

    `p_valor` é a chance de ver uma diferença deste tamanho (ou maior) se A e B fossem
    iguais. Abaixo de 0,05 é o costume para dizer "provavelmente não é acaso".
    """
    taxa_a, taxa_b = sucessos_a / total_a, sucessos_b / total_b
    conjunta = (sucessos_a + sucessos_b) / (total_a + total_b)
    erro = math.sqrt(conjunta * (1 - conjunta) * (1 / total_a + 1 / total_b))
    z = (taxa_b - taxa_a) / erro if erro else 0.0
    p_valor = math.erfc(abs(z) / math.sqrt(2))        # as duas caudas da curva normal
    return {"taxa_a": round(taxa_a, 4), "taxa_b": round(taxa_b, 4), "diferenca": round(taxa_b - taxa_a, 4),
            "z": round(z, 3), "p_valor": round(p_valor, 4)}
