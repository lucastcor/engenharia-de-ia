"""Exemplo 07 — três workflows clássicos (o código decide o caminho, não o modelo).

1. Encadeamento (prompt chaining): a saída de um passo é a entrada do próximo.
2. Roteamento (routing): um classificador barato escolhe o caminho.
3. Paralelização: tarefas independentes rodam ao mesmo tempo.
"""

from concurrent.futures import ThreadPoolExecutor
from typing import Literal

import anthropic
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()
client = anthropic.Anthropic()


def llm(prompt: str, modelo: str = "claude-opus-5-5", esforco: str = "low") -> str:
    r = client.messages.create(
        model=modelo, max_tokens=2000, output_config={"effort": esforco},
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(b.text for b in r.content if b.type == "text")


# 1) ENCADEAMENTO: tópicos -> rascunho -> revisão. Cada passo é simples e verificável.
topicos = llm("Liste 3 tópicos curtos para um e-mail aos clientes sobre o novo horário de domingo (8h às 14h).")
rascunho = llm(f"Escreva um e-mail de até 120 palavras cobrindo estes tópicos:\n{topicos}")
assert len(rascunho.split()) < 200, "portão de qualidade: rascunho longo demais"  # checagem no código
final = llm(f"Revise o e-mail: tom acolhedor, sem erros. Devolva só o e-mail.\n\n{rascunho}")
print("=== ENCADEAMENTO ===\n" + final)


# 2) ROTEAMENTO: modelo pequeno classifica; cada categoria tem seu tratamento.
class Rota(BaseModel):
    categoria: Literal["reclamacao", "duvida", "elogio"]


def rotear(mensagem: str) -> str:
    r = client.messages.parse(
        model="claude-haiku-5-5", max_tokens=2000, output_config={"effort": "low"},
        messages=[{"role": "user", "content": f"Classifique a mensagem do cliente:\n{mensagem}"}],
        output_format=Rota,
    )
    return r.parsed_output.categoria


TRATAMENTO = {
    "reclamacao": "Peça desculpas, ofereça solução concreta e contato do gerente.",
    "duvida": "Responda objetivamente em 2 frases.",
    "elogio": "Agradeça com carinho em 1 frase.",
}
msg = "Pedi um latte sem lactose e veio com leite normal. Passei mal."
cat = rotear(msg)
print(f"\n=== ROTEAMENTO: {cat} ===\n" + llm(f"{TRATAMENTO[cat]}\n\nMensagem: {msg}"))


# 3) PARALELIZAÇÃO (seccionamento): três análises independentes ao mesmo tempo.
comentario = "Café ótimo, mas a música estava alta demais e o banheiro sujo."
aspectos = ["produto", "ambiente", "limpeza"]
with ThreadPoolExecutor() as pool:
    notas = list(pool.map(lambda a: llm(f"Em 1 frase, o que o comentário diz sobre {a}?\n{comentario}", "claude-haiku-5-5"), aspectos))
print("\n=== PARALELIZAÇÃO ===")
for a, n in zip(aspectos, notas):
    print(f"{a}: {n}")
