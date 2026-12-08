"""Exemplo 04 — reflexão: rascunho -> crítica -> versão melhor.

Padrão "avaliador-otimizador": um modelo escreve, outro critica com critérios
objetivos (sim/não) e o primeiro revisa. Paramos quando a crítica aprova.
"""

import anthropic
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()
client = anthropic.Anthropic()
MODELO = "claude-opus-5-5"

CRITERIOS = """1. Cita pelo menos um número concreto?
2. Tem no máximo 80 palavras?
3. Termina com uma chamada para ação clara?
4. Evita promessas que a loja não pode cumprir (ex.: 'o melhor café do mundo')?"""


class Critica(BaseModel):
    aprovado: bool
    problemas: list[str]


def gerar(pedido: str) -> str:
    r = client.messages.create(model=MODELO, max_tokens=2000, messages=[{"role": "user", "content": pedido}])
    return "".join(b.text for b in r.content if b.type == "text")


def criticar(texto: str) -> Critica:
    r = client.messages.parse(
        model="claude-sonnet-5-5",   # o crítico pode ser outro modelo
        max_tokens=2000,
        messages=[{"role": "user", "content": f"Avalie o texto pelos critérios.\n<criterios>\n{CRITERIOS}\n</criterios>\n<texto>\n{texto}\n</texto>\nAprovado só se TODOS forem 'sim'."}],
        output_format=Critica,
    )
    return r.parsed_output


MAX_REVISOES = 2                              # limite: reflexão também custa

texto = gerar("Escreva um post curto anunciando o novo cold brew do Café Aurora, R$ 15,00.")
for rodada in range(MAX_REVISOES + 1):        # toda versão passa pelo crítico, inclusive a última
    critica = criticar(texto)
    print(f"--- rodada {rodada + 1}: aprovado={critica.aprovado}")
    if critica.aprovado:
        break
    print("problemas:", *critica.problemas, sep="\n  - ")
    if rodada == MAX_REVISOES:
        print("(limite de revisões atingido: a versão final ainda tem esses problemas)")
        break
    texto = gerar(f"Reescreva o texto corrigindo os problemas.\n<texto>\n{texto}\n</texto>\n<problemas>\n{critica.problemas}\n</problemas>\nDevolva só o texto novo.")

print("\nVERSÃO FINAL:\n" + texto)
