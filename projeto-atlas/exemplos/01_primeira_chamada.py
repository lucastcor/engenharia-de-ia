"""Exemplo 01 — a primeira chamada a um LLM.

Rodar:  uv run python exemplos/01_primeira_chamada.py
Precisa de ANTHROPIC_API_KEY no arquivo .env (custa frações de centavo).
"""

import anthropic
from dotenv import load_dotenv

load_dotenv()                      # lê o .env e coloca a chave no ambiente
client = anthropic.Anthropic()     # pega ANTHROPIC_API_KEY do ambiente

resposta = client.messages.create(
    model="claude-opus-5-5",       # qual modelo usar
    max_tokens=1000,               # teto de tokens na RESPOSTA
    system="Você é um barista experiente. Responda em até 3 frases.",
    messages=[                     # a conversa até agora (a API não lembra nada!)
        {"role": "user", "content": "Qual a diferença entre cappuccino e latte?"},
    ],
)

# A resposta é uma lista de blocos; mostramos só os de texto.
for bloco in resposta.content:
    if bloco.type == "text":
        print(bloco.text)

print("\nMotivo da parada:", resposta.stop_reason)       # end_turn, max_tokens, ...
print("Tokens:", resposta.usage.input_tokens, "entrada /", resposta.usage.output_tokens, "saída")
