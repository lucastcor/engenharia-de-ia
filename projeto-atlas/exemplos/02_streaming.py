"""Exemplo 02 — streaming: mostrar a resposta enquanto ela é gerada.

Sem streaming, o usuário espera a resposta inteira (pode levar segundos).
Com streaming, o primeiro pedaço aparece assim que o modelo começa a escrever.
O Opus 5.5 sempre raciocina antes; com esforço baixo, esse raciocínio é curto.
"""

import anthropic
from dotenv import load_dotenv

load_dotenv()
client = anthropic.Anthropic()

with client.messages.stream(
    model="claude-opus-5-5",
    max_tokens=2000,
    output_config={"effort": "low"},   # pouco raciocínio: tarefa simples, resposta rápida
    messages=[{"role": "user", "content": "Escreva um parágrafo convidando clientes para o Café Aurora."}],
) as stream:
    for evento in stream:
        if evento.type == "text":              # um pedaço de texto chegou
            print(evento.text, end="", flush=True)
    final = stream.get_final_message()         # a mensagem completa, igual ao create()

print(f"\n\n({final.usage.output_tokens} tokens gerados)")
