"""Exemplo 03 — saída estruturada: o modelo devolve dados, não só texto.

Definimos o formato com Pydantic. A API garante que a resposta segue o esquema,
e o SDK já entrega o objeto Python pronto em .parsed_output.
"""

from typing import Literal

import anthropic
from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()
client = anthropic.Anthropic()


class Avaliacao(BaseModel):
    sentimento: Literal["positivo", "neutro", "negativo"]
    temas: list[str] = Field(description="assuntos citados, ex.: atendimento, preço, sabor")
    precisa_resposta: bool = Field(description="True se o cliente espera um retorno da loja")


comentario = "O croissant estava ótimo, mas esperei 20 minutos e ninguém me avisou. Alguém pode me explicar?"

resposta = client.messages.parse(
    model="claude-haiku-5-5",              # tarefa simples -> modelo pequeno e barato
    max_tokens=1000,
    messages=[{"role": "user", "content": f"Classifique este comentário de cliente:\n\n{comentario}"}],
    output_format=Avaliacao,
)

avaliacao = resposta.parsed_output         # já é um objeto Avaliacao validado
print(avaliacao)
if avaliacao.precisa_resposta:
    print("-> abrir chamado para a loja")
