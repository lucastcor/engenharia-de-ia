# %% [markdown]
# # Caderno 1 · A primeira chamada ao modelo
#
# Neste caderno você monta um pedido ao modelo, lê a resposta peça por peça e calcula quanto ela custou.
# Tudo o que não chama a API roda sem chave e sem custo.
#
# **Como usar**
#
# - Rode uma célula com **Shift + Enter**. Rode na ordem, de cima para baixo.
# - Células com o comentário `# chama o modelo` precisam da sua chave no arquivo `.env` e custam frações de centavo.
# - Nos exercícios, escreva o seu código na célula do exercício, rode-a e rode a célula de teste logo abaixo.
#   O teste dá erro enquanto o exercício não estiver pronto: é de propósito.
# - Travou? A solução está na célula escondida logo depois do teste (clique na barra ou nos três pontinhos para abrir).
#   Rodar a solução substitui a sua função; leia, apague e tente escrever de novo sem olhar.
#
# Corresponde ao **módulo 1** do curso.

# %% [markdown]
# ## 1. As bibliotecas
#
# **`anthropic`** é o SDK oficial do Claude: um pacote Python que monta os pedidos HTTP para a API e
# transforma as respostas em objetos Python. Instalado pelo `uv sync`.
#
# **`python-dotenv`** lê o arquivo `.env` e coloca cada linha `NOME=valor` nas variáveis de ambiente do programa.
# É assim que a chave chega ao SDK sem aparecer no código.
#
# | Função | Recebe | Devolve |
# |---|---|---|
# | `load_dotenv()` | nada (procura o `.env` nesta pasta e nas pastas acima) | `True` se achou o arquivo, `False` se não |
# | `os.environ.get(nome)` | o nome de uma variável de ambiente | o valor (texto) ou `None` |

# %%
import json
import os

import anthropic
from dotenv import load_dotenv

achou = load_dotenv()
tem_chave = os.environ.get("ANTHROPIC_API_KEY") is not None   # só olhamos SE existe; nunca imprima a chave
print("Arquivo .env encontrado:", achou)
print("Chave disponível:", tem_chave)

# %% [markdown]
# Se a chave não estiver disponível, tudo bem: pule as células que chamam o modelo e continue.
#
# ## 2. Montando o pedido
#
# Um pedido ao modelo é só um conjunto de parâmetros com nome. Vamos guardá-los num **dicionário**
# para olhar antes de enviar:
#
# - `model`: qual modelo usar (texto).
# - `max_tokens`: o teto de tokens **da resposta** (número inteiro).
# - `system`: o prompt de sistema, com as instruções que valem para a conversa toda (texto).
# - `messages`: a conversa até agora, uma **lista de dicionários**, cada um com `role` (`"user"` ou `"assistant"`) e `content`.

# %%
pedido = {
    "model": "claude-opus-5-5",
    "max_tokens": 1000,
    "system": "Você é um barista experiente. Responda em até 3 frases.",
    "messages": [
        {"role": "user", "content": "Qual a diferença entre cappuccino e latte?"},
    ],
}
print(json.dumps(pedido, indent=2, ensure_ascii=False))   # indent: formata; ensure_ascii=False: mantém os acentos

# %% [markdown]
# `json.dumps(objeto, indent=2)` **recebe** um objeto Python (dicionário, lista, texto, número) e
# **devolve** um texto no formato JSON. É praticamente isso que o SDK manda pela internet.
#
# ## 3. Enviando de verdade
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `anthropic.Anthropic()` | opcionais: `api_key` (se não vier, lê `ANTHROPIC_API_KEY`), `max_retries`, `timeout` | um cliente, que guarda a chave e a conexão |
# | `cliente.messages.create(**pedido)` | os parâmetros do pedido | um objeto `Message` com a resposta |
#
# Os dois asteriscos em `**pedido` **desempacotam** o dicionário: cada chave vira um parâmetro com nome.
# É o mesmo que escrever `create(model="claude-opus-5-5", max_tokens=1000, ...)`.

# %% tags=["requer-chave"]
# chama o modelo
cliente = anthropic.Anthropic()
resposta_real = cliente.messages.create(**pedido)
for bloco in resposta_real.content:
    if bloco.type == "text":
        print(bloco.text)
print("\nstop_reason:", resposta_real.stop_reason)
print("tokens:", resposta_real.usage.input_tokens, "de entrada,", resposta_real.usage.output_tokens, "de saída")

# %% [markdown]
# ## 4. A anatomia da resposta, sem gastar nada
#
# Para estudar a resposta com calma, vamos **montar uma à mão**, com as mesmas classes que o SDK usa.
# O formato é idêntico ao de uma resposta real; só o conteúdo foi escrito por nós.
#
# | Classe | O que representa | Campos principais |
# |---|---|---|
# | `Message` | a resposta inteira | `content` (lista de blocos), `stop_reason`, `usage`, `model` |
# | `ThinkingBlock` | o raciocínio do modelo antes de responder | `thinking` (texto), `signature` |
# | `TextBlock` | um pedaço de texto da resposta | `text` |
# | `Usage` | a contagem de tokens | `input_tokens`, `output_tokens` e os de cache |

# %%
from anthropic.types import Message, TextBlock, ThinkingBlock, Usage

resposta = Message(
    id="msg_estudo", type="message", role="assistant", model="claude-opus-5-5",
    content=[
        ThinkingBlock(type="thinking", thinking="A pessoa quer comparar duas bebidas...", signature="sig-estudo"),
        TextBlock(type="text", text="O cappuccino tem mais espuma e menos leite. "),
        TextBlock(type="text", text="O latte é mais cremoso e suave."),
    ],
    stop_reason="end_turn", stop_sequence=None,
    usage=Usage(input_tokens=38, output_tokens=61),
)

for i, bloco in enumerate(resposta.content):   # enumerate devolve pares (posição, item)
    print(i, bloco.type)
print("stop_reason:", resposta.stop_reason)
print("tokens de entrada:", resposta.usage.input_tokens, "| de saída:", resposta.usage.output_tokens)

# %% [markdown]
# Repare: o primeiro bloco **não é texto**, é raciocínio. Por isso o código nunca deve fazer
# `resposta.content[0].text`. O certo é olhar o `type` de cada bloco.
#
# ### Exercício 1 · Junte o texto da resposta
#
# Escreva a função `texto_da_resposta(resposta)`:
#
# - **Recebe** um `Message`.
# - **Devolve** um `str` com todos os blocos de texto juntos, na ordem, ignorando os outros tipos.
#
# Dica: percorra `resposta.content` com `for` e use `bloco.type == "text"`.

# %% tags=["exercicio"]
def texto_da_resposta(resposta):
    ...  # escreva aqui

# %%
# Teste: rode depois de escrever a sua função
esperado = "O cappuccino tem mais espuma e menos leite. O latte é mais cremoso e suave."
assert texto_da_resposta(resposta) == esperado, f"Veio {texto_da_resposta(resposta)!r}"
print("Certo:", texto_da_resposta(resposta))

# %% tags=["solucao"]
def texto_da_resposta(resposta) -> str:
    """Junta os blocos de texto de uma resposta, ignorando raciocínio e pedidos de ferramenta."""
    partes = []
    for bloco in resposta.content:
        if bloco.type == "text":
            partes.append(bloco.text)
    return "".join(partes)   # "".join(lista) cola os textos sem nada entre eles

# Versão curta, com uma expressão geradora: "".join(b.text for b in resposta.content if b.type == "text")

# %% [markdown]
# `assert condição` não faz nada se a condição for verdadeira e para o programa com erro se for falsa.
# É o jeito mais simples de testar uma função.
#
# ## 5. Quanto custou
#
# O preço é cobrado por **milhão de tokens**, com valores diferentes para entrada e saída.
# No Claude Opus 5.5 (tabela de dez/2026): US$ 4,00 por milhão de tokens de entrada e US$ 20,00 por milhão de saída.
#
# O Atlas guarda a tabela em `PRECOS` e faz a conta em `custo_usd`:
#
# | Função | Recebe | Devolve |
# |---|---|---|
# | `custo_usd(modelo, usage)` | o nome do modelo (`str`) e o objeto `usage` da resposta | o custo em dólares (`float`) |

# %%
from atlas.llm import PRECOS, custo_usd

print(PRECOS["claude-opus-5-5"])
custo = custo_usd("claude-opus-5-5", resposta.usage)
print(f"Custo desta resposta: US$ {custo:.6f}")   # :.6f mostra 6 casas decimais

# %% [markdown]
# ### Exercício 2 · A conta na mão
#
# Escreva `custo_simples(entrada, saida, preco_entrada, preco_saida)`:
#
# - **Recebe** os tokens de entrada e de saída (`int`) e os dois preços **por milhão** (`float`).
# - **Devolve** o custo em dólares (`float`).
#
# A fórmula: `(entrada × preço de entrada + saída × preço de saída) ÷ 1.000.000`.

# %% tags=["exercicio"]
def custo_simples(entrada, saida, preco_entrada, preco_saida):
    ...  # escreva aqui

# %%
# Teste
resultado = custo_simples(38, 61, 4.00, 20.00)
assert resultado is not None, "A função ainda não devolve nada (falta o return?)"
assert abs(resultado - custo_usd("claude-opus-5-5", resposta.usage)) < 1e-12, f"Veio {resultado}"
print(f"Uma tarefa com 5 chamadas de 4.000 tokens de entrada e 400 de saída: US$ {5 * custo_simples(4000, 400, 4.00, 20.00):.3f}")

# %% tags=["solucao"]
def custo_simples(entrada: int, saida: int, preco_entrada: float, preco_saida: float) -> float:
    """Custo em dólares, com preços dados por milhão de tokens."""
    return (entrada * preco_entrada + saida * preco_saida) / 1_000_000

# %% [markdown]
# Compare com o quiz do módulo 1: 5 chamadas desse tamanho custam cerca de US$ 0,12, e a maior parte
# vem da **entrada**, que se repete a cada volta. É por isso que o cache de prompt (módulo 3) importa tanto.
#
# ## 6. Streaming: o texto chegando aos pedaços
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `cliente.messages.stream(**pedido)` | os mesmos parâmetros do `create` | um *stream*, usado dentro de um bloco `with` |
# | `for evento in stream` | — | eventos, um por vez; `evento.type == "text"` traz `evento.text` |
# | `stream.get_final_message()` | — | o `Message` completo, igual ao do `create` |
#
# `print(..., end="", flush=True)` imprime sem pular linha e mostra na hora, sem esperar.

# %% tags=["requer-chave"]
# chama o modelo
with cliente.messages.stream(**pedido) as stream:
    for evento in stream:
        if evento.type == "text":
            print(evento.text, end="", flush=True)
    final = stream.get_final_message()
print(f"\n\n({final.usage.output_tokens} tokens gerados, US$ {custo_usd(final.model, final.usage):.5f})")

# %% [markdown]
# ## 7. Esforço: quanto o modelo pensa
#
# O parâmetro `output_config={"effort": ...}` aceita `"low"`, `"medium"`, `"high"`, `"xhigh"` e `"max"`.
# Mais esforço quer dizer mais raciocínio, mais tokens de saída e mais custo. A célula abaixo faz a mesma
# pergunta com esforço baixo e alto e compara.

# %% tags=["requer-chave"]
# chama o modelo (duas vezes)
for esforco in ["low", "high"]:
    r = cliente.messages.create(**pedido, output_config={"effort": esforco})
    blocos = [b.type for b in r.content]
    print(f"{esforco:>5}: {r.usage.output_tokens:4} tokens de saída · blocos: {blocos} · US$ {custo_usd(r.model, r.usage):.5f}")

# %% [markdown]
# ## Resumo
#
# - Um pedido é um conjunto de parâmetros: `model`, `max_tokens`, `system`, `messages`.
# - A resposta é um `Message`: leia os blocos de `content` pelo `type`, olhe sempre o `stop_reason` e use `usage` para o custo.
# - O custo é `(entrada × preço + saída × preço) ÷ 1 milhão`, com preços diferentes por modelo.
#
# **Próximo caderno:** você escreve o loop de um agente do zero.
