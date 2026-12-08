"""Exemplo 06 — o mesmo agente do exemplo 05, mas com o Tool Runner do SDK.

O Tool Runner escreve o loop por você: gera o esquema a partir da função
(tipos + docstring), executa as ferramentas e devolve os resultados.
Ótimo para começar: aprovação humana e logs cabem dentro das funções. Escreva o loop à mão
quando precisar controlar o loop inteiro (orçamento, tracing, paralelismo), como no Atlas.
"""

import anthropic
from anthropic import beta_tool
from dotenv import load_dotenv

load_dotenv()
client = anthropic.Anthropic()

CARDAPIO = {"espresso": 7.00, "cappuccino": 12.50, "pão de queijo": 9.00, "cold brew": 15.00}


@beta_tool
def preco_produto(produto: str) -> str:
    """Devolve o preço em reais de um produto do cardápio do Café Aurora.

    Args:
        produto: nome do produto, ex.: 'cappuccino'.
    """
    preco = CARDAPIO.get(produto.lower())
    return f"R$ {preco:.2f}" if preco is not None else f"Não encontrado. Opções: {', '.join(CARDAPIO)}"


@beta_tool
def multiplicar(a: float, b: float) -> str:
    """Multiplica dois números.

    Args:
        a: primeiro número.
        b: segundo número.
    """
    return str(a * b)


runner = client.beta.messages.tool_runner(
    model="claude-opus-5-5",
    max_tokens=4000,
    tools=[preco_produto, multiplicar],
    messages=[{"role": "user", "content": "Quanto custam 3 cappuccinos e 2 pães de queijo?"}],
    max_iterations=10,
)

for mensagem in runner:                      # cada volta do loop entrega uma mensagem
    for bloco in mensagem.content:
        if bloco.type == "tool_use":
            print(f"-> {bloco.name}({bloco.input})")
        elif bloco.type == "text":
            print(bloco.text)
