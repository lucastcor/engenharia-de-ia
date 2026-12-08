"""Exemplo 05 — o loop do agente escrito à mão (o coração de todo agente).

O modelo NÃO executa nada. Ele PEDE uma ferramenta (bloco tool_use); o SEU
código executa e devolve o resultado (bloco tool_result). Repetimos até o
modelo responder sem pedir ferramentas.

    pergunta -> [modelo] -> pede ferramenta? -- sim --> [seu código executa] --+
                    ^                       |                                   |
                    |                       não -> resposta final               |
                    +-----------------------------------------------------------+
"""

import json

import anthropic
from dotenv import load_dotenv

load_dotenv()
client = anthropic.Anthropic()

# 1) As ferramentas: nome + descrição (o modelo lê!) + esquema JSON da entrada.
FERRAMENTAS = [
    {
        "name": "preco_produto",
        "description": "Devolve o preço em reais de um produto do cardápio do Café Aurora.",
        "input_schema": {
            "type": "object",
            "properties": {"produto": {"type": "string", "description": "nome do produto, ex.: 'cappuccino'"}},
            "required": ["produto"],
        },
    },
    {
        "name": "multiplicar",
        "description": "Multiplica dois números. Use sempre para contas em vez de calcular de cabeça.",
        "input_schema": {
            "type": "object",
            "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
            "required": ["a", "b"],
        },
    },
]

CARDAPIO = {"espresso": 7.00, "cappuccino": 12.50, "pão de queijo": 9.00, "cold brew": 15.00}


# 2) As funções de verdade. Erros viram texto: o modelo lê e pode corrigir o pedido.
def executar(nome: str, entrada: dict) -> tuple[str, bool]:
    if nome == "preco_produto":
        preco = CARDAPIO.get(entrada["produto"].lower())
        if preco is None:
            return f"Produto não encontrado. Opções: {', '.join(CARDAPIO)}", True
        return f"R$ {preco:.2f}", False
    if nome == "multiplicar":
        return str(entrada["a"] * entrada["b"]), False
    return f"Ferramenta desconhecida: {nome}", True


# 3) O loop.
mensagens = [{"role": "user", "content": "Quanto custam 3 cappuccinos e 2 pães de queijo?"}]

for passo in range(10):                                  # SEMPRE tenha um limite de passos
    resposta = client.messages.create(
        model="claude-opus-5-5", max_tokens=4000, tools=FERRAMENTAS, messages=mensagens,
    )
    # Guarde a resposta INTEIRA no histórico (inclui blocos de raciocínio e tool_use).
    mensagens.append({"role": "assistant", "content": resposta.content})

    if resposta.stop_reason == "tool_use":
        resultados = []
        for bloco in resposta.content:
            if bloco.type == "tool_use":
                print(f"[passo {passo}] modelo pediu {bloco.name}({json.dumps(bloco.input, ensure_ascii=False)})")
                texto, erro = executar(bloco.name, bloco.input)
                resultados.append({
                    "type": "tool_result",
                    "tool_use_id": bloco.id,     # liga o resultado ao pedido
                    "content": texto,
                    "is_error": erro,
                })
        # Todos os resultados vão JUNTOS, numa única mensagem do usuário.
        mensagens.append({"role": "user", "content": resultados})
        continue

    if resposta.stop_reason == "pause_turn":         # turno longo pausado pelo servidor: só continue
        continue
    if resposta.stop_reason == "max_tokens":
        print("Resposta cortada: aumente max_tokens.")
    if resposta.stop_reason == "refusal":
        print("O modelo recusou o pedido.")
    break

print("\nResposta:", "".join(b.text for b in resposta.content if b.type == "text"))
