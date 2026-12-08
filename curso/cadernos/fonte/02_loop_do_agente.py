# %% [markdown]
# # Caderno 2 · O loop do agente
#
# Neste caderno você escreve, do zero, o loop que transforma um modelo num agente: chamar o modelo,
# ver se ele pediu ferramentas, executar, devolver os resultados e repetir até ele terminar.
#
# Para não gastar nada, o modelo aqui é **de mentira**: um objeto que devolve respostas escritas por nós,
# montadas com as mesmas classes do SDK. O seu loop não percebe a diferença. No fim, duas células rodam
# o mesmo loop com o modelo de verdade.
#
# **Como usar:** igual ao caderno 1. Rode as células na ordem, com **Shift + Enter**. Nos exercícios, escreva
# o seu código na célula com `...  # escreva aqui`, rode-a e rode o teste logo abaixo. A solução fica escondida
# depois do teste.
#
# Corresponde ao **módulo 2** (lição "Anatomia: modelo + harness") e à lição "O loop do agente do zero" do **módulo 5**.

# %% [markdown]
# ## 1. As peças de uma resposta
#
# No caderno 1 você viu o `Message` com blocos de texto. Quando o modelo quer usar uma ferramenta,
# aparece um bloco novo: o `ToolUseBlock`, um **pedido de ferramenta**.
#
# | Classe (de `anthropic.types`) | O que representa | Campos que o loop usa |
# |---|---|---|
# | `Message` | a resposta inteira | `content` (lista de blocos), `stop_reason`, `usage` |
# | `TextBlock` | um pedaço de texto | `type` (`"text"`), `text` |
# | `ToolUseBlock` | um pedido de ferramenta | `type` (`"tool_use"`), `id`, `name`, `input` (um `dict` com os argumentos) |
# | `Usage` | a contagem de tokens | `input_tokens`, `output_tokens` |
#
# O `id` de cada pedido é o que liga o pedido ao resultado que você vai devolver.

# %%
from anthropic.types import Message, TextBlock, ToolUseBlock, Usage

pedido = ToolUseBlock(type="tool_use", id="toolu_01", name="preco_produto", input={"produto": "cappuccino"})
print("type: ", pedido.type)
print("id:   ", pedido.id)
print("name: ", pedido.name)
print("input:", pedido.input)

# %% [markdown]
# ## 2. Respostas roteirizadas
#
# Para o "modelo de mentira" precisamos de respostas prontas. Estas três funções ajudam:
#
# | Função | Recebe | Devolve |
# |---|---|---|
# | `resposta_texto(texto, stop="end_turn")` | o texto final e, se quiser, outro `stop_reason` | um `Message` com um `TextBlock` |
# | `resposta_ferramentas(*pedidos, antes="", primeiro_id=1)` | um ou mais pares `(nome, entrada)`, um texto opcional antes dos pedidos e o número do primeiro id | um `Message` com `stop_reason="tool_use"` e um `ToolUseBlock` por pedido |
# | `texto_da_resposta(resposta)` | um `Message` | o texto dos blocos `text`, juntos (é a função do exercício 1 do caderno 1) |
#
# Construções novas:
#
# - `*pedidos`, com um asterisco, junta todos os argumentos posicionais numa **tupla**. Você pode passar um pedido, dois ou dez.
# - `enumerate(lista, start=1)` devolve pares `(número, item)`, contando a partir de 1.
# - `f"toolu_{n:02d}"` escreve o número com 2 dígitos: `1` vira `01`.
# - `[TextBlock(...)] if antes else []` é um `if` numa linha só: vale a lista com o bloco se `antes` tiver texto, e a lista vazia se não.

# %%
def resposta_texto(texto: str, stop: str = "end_turn") -> Message:
    """Uma resposta só com texto. Use stop="max_tokens" para simular um corte."""
    return Message(
        id="msg_texto", type="message", role="assistant", model="claude-opus-5-5",
        content=[TextBlock(type="text", text=texto)],
        stop_reason=stop, stop_sequence=None,
        usage=Usage(input_tokens=900, output_tokens=60),
    )


def resposta_ferramentas(*pedidos: tuple[str, dict], antes: str = "", primeiro_id: int = 1) -> Message:
    """Uma resposta que pede ferramentas. Cada pedido é um par (nome, entrada)."""
    blocos = [TextBlock(type="text", text=antes)] if antes else []
    for n, (nome, entrada) in enumerate(pedidos, start=primeiro_id):
        blocos.append(ToolUseBlock(type="tool_use", id=f"toolu_{n:02d}", name=nome, input=entrada))
    return Message(
        id="msg_ferramentas", type="message", role="assistant", model="claude-opus-5-5",
        content=blocos, stop_reason="tool_use", stop_sequence=None,
        usage=Usage(input_tokens=800, output_tokens=40),
    )


def texto_da_resposta(resposta: Message) -> str:
    return "".join(b.text for b in resposta.content if b.type == "text")


exemplo = resposta_ferramentas(
    ("preco_produto", {"produto": "cappuccino"}),
    ("preco_produto", {"produto": "pão de queijo"}),
    antes="Vou consultar os dois preços.",
)
print("stop_reason:", exemplo.stop_reason)
for bloco in exemplo.content:
    if bloco.type == "text":
        print("  text    ", repr(bloco.text))       # repr mostra o texto entre aspas
    else:
        print("  tool_use", bloco.id, bloco.name, bloco.input)
print("texto da resposta:", texto_da_resposta(exemplo))

# %% [markdown]
# Repare: a mesma resposta tem texto **e** dois pedidos. Os modelos atuais pedem várias ferramentas de uma vez
# quando os pedidos não dependem um do outro.
#
# ### Exercício 1 · Quais ferramentas o modelo pediu?
#
# Escreva `pedidos_de_ferramenta(resposta)`:
#
# - **Recebe** um `Message`.
# - **Devolve** uma `list` com os blocos de `content` cujo `type` é `"tool_use"`, na ordem em que vieram.
#   Se não houver nenhum, devolve uma lista vazia.
#
# Dica: é o mesmo `for` com `if` do `texto_da_resposta`, mas guardando o **bloco inteiro**, não o texto.

# %% tags=["exercicio"]
def pedidos_de_ferramenta(resposta):
    ...  # escreva aqui

# %%
# Teste: rode depois de escrever a sua função
pedidos = pedidos_de_ferramenta(exemplo)
assert pedidos is not None, "A função ainda não devolve nada (falta o return?)"
assert [p.id for p in pedidos] == ["toolu_01", "toolu_02"], f"Veio {pedidos!r}"
assert pedidos_de_ferramenta(resposta_texto("Oi!")) == [], "Uma resposta só com texto não tem pedidos"
print("Certo:", [(p.name, p.input) for p in pedidos])

# %% tags=["solucao"]
def pedidos_de_ferramenta(resposta) -> list:
    """Os blocos tool_use da resposta, na ordem. Lista vazia se o modelo não pediu nada."""
    return [bloco for bloco in resposta.content if bloco.type == "tool_use"]

# A linha do return é uma "list comprehension": monta a lista num passo só. É o mesmo que:
#     pedidos = []
#     for bloco in resposta.content:
#         if bloco.type == "tool_use":
#             pedidos.append(bloco)
#     return pedidos

# %% [markdown]
# ## 3. Devolvendo o resultado
#
# Para cada pedido, o seu código executa a ferramenta e devolve um **resultado**. O resultado não é um objeto
# do SDK: é um dicionário simples, que vai dentro de uma mensagem com `"role": "user"`.
#
# | Chave | Valor |
# |---|---|
# | `"type"` | sempre `"tool_result"` |
# | `"tool_use_id"` | o `id` do pedido que este resultado responde |
# | `"content"` | o texto que o modelo vai ler |
# | `"is_error"` | `True` se deu errado. O modelo lê o erro e pode tentar de outro jeito |
#
# ### Exercício 2 · Monte um tool_result
#
# Escreva `montar_tool_result(id_pedido, conteudo, erro=False)`:
#
# - **Recebe** o id do pedido (`str`), o texto do resultado (`str`) e se houve erro (`bool`, com padrão `False`).
# - **Devolve** um `dict` com as quatro chaves da tabela.
#
# Dica: um `return` com um dicionário escrito entre `{ }` resolve.

# %% tags=["exercicio"]
def montar_tool_result(id_pedido, conteudo, erro=False):
    ...  # escreva aqui

# %%
# Teste
r = montar_tool_result("toolu_01", "R$ 12.50")
assert r == {"type": "tool_result", "tool_use_id": "toolu_01", "content": "R$ 12.50", "is_error": False}, f"Veio {r!r}"
r_erro = montar_tool_result("toolu_02", "Produto não encontrado", erro=True)
assert r_erro is not None and r_erro["is_error"] is True, f"Veio {r_erro!r}"
print("Certo:   ", r)
print("Com erro:", r_erro)

# %% tags=["solucao"]
def montar_tool_result(id_pedido: str, conteudo: str, erro: bool = False) -> dict:
    """O resultado de uma ferramenta, no formato que a API espera."""
    return {"type": "tool_result", "tool_use_id": id_pedido, "content": conteudo, "is_error": erro}

# %% [markdown]
# ## 4. As ferramentas de verdade
#
# Agora as funções que o seu código executa, inspiradas no exemplo 05 do projeto: o preço de um produto do
# cardápio e uma multiplicação. Cada ferramenta tem duas partes, guardadas juntas numa tupla
# `(esquema, função)` dentro do dicionário `ferramentas`:
#
# - o **esquema**, que vai para o modelo: nome, descrição e o JSON Schema da entrada;
# - a **função** Python, que só o seu código conhece.
#
# A função `executar_ferramenta(pedido, ferramentas)` já vem pronta. Ela **recebe** um bloco `tool_use` e o
# dicionário de ferramentas e **devolve** o `tool_result`, usando a sua `montar_tool_result`. Três detalhes:
#
# - `funcao(**pedido.input)`: os dois asteriscos passam cada chave do dicionário como um argumento com nome.
#   `{"a": 3, "b": 12.5}` vira `multiplicar(a=3, b=12.5)`.
# - `try` / `except Exception`: se a função levantar um erro, ele vira texto com `is_error=True`, e o loop segue.
# - Um nome que não existe também vira erro, com a lista das ferramentas que existem.

# %%
CARDAPIO = {"espresso": 7.00, "cappuccino": 12.50, "pão de queijo": 9.00, "cold brew": 15.00}


def preco_produto(produto: str) -> str:
    preco = CARDAPIO.get(produto.lower())     # .get devolve None se a chave não existe
    if preco is None:
        raise ValueError(f"Produto não encontrado. Opções: {', '.join(CARDAPIO)}")
    return f"R$ {preco:.2f}"                  # :.2f mostra duas casas decimais


def multiplicar(a: float, b: float) -> str:
    return str(a * b)


ferramentas = {
    "preco_produto": (
        {"name": "preco_produto",
         "description": "Devolve o preço em reais de um produto do cardápio do Café Aurora.",
         "input_schema": {"type": "object",
                          "properties": {"produto": {"type": "string", "description": "ex.: 'cappuccino'"}},
                          "required": ["produto"]}},
        preco_produto,
    ),
    "multiplicar": (
        {"name": "multiplicar",
         "description": "Multiplica dois números. Use sempre para contas em vez de calcular de cabeça.",
         "input_schema": {"type": "object",
                          "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
                          "required": ["a", "b"]}},
        multiplicar,
    ),
}


def executar_ferramenta(pedido, ferramentas: dict) -> dict:
    """Executa um bloco tool_use e devolve o tool_result. Nenhuma exceção escapa."""
    if pedido.name not in ferramentas:
        return montar_tool_result(pedido.id, f"Ferramenta desconhecida. Existem: {', '.join(ferramentas)}", erro=True)
    _esquema, funcao = ferramentas[pedido.name]          # desempacota a tupla em duas variáveis
    try:
        return montar_tool_result(pedido.id, funcao(**pedido.input))
    except Exception as e:
        return montar_tool_result(pedido.id, f"{type(e).__name__}: {e}", erro=True)


for p in pedidos_de_ferramenta(exemplo):
    print(executar_ferramenta(p, ferramentas))
produto_errado = ToolUseBlock(type="tool_use", id="toolu_99", name="preco_produto", input={"produto": "chocolate quente"})
print(executar_ferramenta(produto_errado, ferramentas))

# %% [markdown]
# ## 5. O modelo de mentira
#
# `ClienteDeMentira` imita o `anthropic.Anthropic()`: tem `cliente.messages.create(...)`, que aceita os mesmos
# parâmetros. Mas, em vez de ir à internet, devolve a próxima resposta de um **roteiro** que você escreve.
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `ClienteDeMentira(roteiro)` | uma lista de `Message`, na ordem em que o "modelo" vai responder | o cliente |
# | `cliente.messages.create(**pedido)` | os parâmetros de sempre (`model`, `max_tokens`, `tools`, `messages`...) | a próxima resposta do roteiro |
# | `mostrar(mensagens)` | o histórico (lista de mensagens) | nada; imprime uma linha por mensagem |
#
# A cada chamada, o cliente imprime quantas mensagens recebeu. É assim que você vai ver o histórico crescer.
#
# - `self.messages = self` é um truque: faz `cliente.messages.create` chamar o próprio `create` do objeto.
# - `lista.pop(0)` tira o primeiro item da lista e o devolve.
# - `isinstance(x, str)` devolve `True` se `x` é um texto.

# %%
class ClienteDeMentira:
    """Finge ser o modelo: devolve as respostas do roteiro, uma por chamada."""

    def __init__(self, roteiro: list[Message]):
        self.roteiro = list(roteiro)     # uma cópia: vamos tirar itens dela
        self.chamadas = 0
        self.messages = self             # cliente.messages.create(...) chama o create abaixo

    def create(self, **pedido) -> Message:
        self.chamadas += 1
        papeis = [m["role"] for m in pedido["messages"]]
        n = len(papeis)
        print(f"[chamada {self.chamadas}] o modelo recebe {n} {'mensagem' if n == 1 else 'mensagens'}: {', '.join(papeis)}")
        return self.roteiro.pop(0)


def resumo_conteudo(conteudo) -> str:
    """Uma linha curta para o conteúdo de uma mensagem: um texto ou uma lista de blocos."""
    if isinstance(conteudo, str):
        return repr(conteudo)
    partes = []
    for b in conteudo:
        tipo = b["type"] if isinstance(b, dict) else b.type   # tool_result é dict; os blocos do SDK são objetos
        if tipo == "text":
            partes.append(f"texto {b.text!r}")
        elif tipo == "tool_use":
            partes.append(f"tool_use {b.id} {b.name}({b.input})")
        elif tipo == "tool_result":
            partes.append(f"tool_result {b['tool_use_id']} {b['content']!r}" + (" ERRO" if b["is_error"] else ""))
    return " | ".join(partes)


def mostrar(mensagens: list) -> None:
    for i, m in enumerate(mensagens):
        print(f"{i}. {m['role']:9} {resumo_conteudo(m['content'])}")   # :9 ocupa 9 espaços, para alinhar

# %% [markdown]
# ## 6. Exercício 3 · O loop
#
# Agora a peça principal. Escreva `loop(cliente, mensagens, ferramentas, max_passos=5)`:
#
# - **Recebe** o cliente (de mentira ou de verdade), a lista `mensagens` com a pergunta do usuário,
#   o dicionário `ferramentas` e o limite de voltas (`int`).
# - **Devolve** um `str` com a resposta final.
# - **Efeito:** a lista `mensagens` cresce, porque você faz `append` nela. Depois do loop, dá para ver o histórico inteiro.
#
# Em cada volta, de 1 até `max_passos`:
#
# 1. Chame `cliente.messages.create(model="claude-opus-5-5", max_tokens=2000, tools=esquemas, messages=mensagens)`,
#    em que `esquemas` é a lista dos esquemas guardados no dicionário `ferramentas`.
# 2. Guarde a resposta **inteira** no histórico: `{"role": "assistant", "content": resposta.content}`.
# 3. Decida pelo `stop_reason`:
#    - `"tool_use"`: execute cada pedido com `executar_ferramenta`, junte **todos** os resultados numa única
#      mensagem `{"role": "user", "content": resultados}` e volte ao começo do loop;
#    - `"max_tokens"`: a resposta foi cortada. **Não execute nada.** Devolva o texto seguido de `" [resposta cortada]"`;
#    - qualquer outro (`"end_turn"`, por exemplo): devolva o texto da resposta.
# 4. Se as voltas acabarem, devolva `"[limite de passos atingido]"`.
#
# Dica: a estrutura é um `for passo in range(1, max_passos + 1):` com `if`, `continue` e `return` dentro,
# e o `return` do limite **depois** do `for`, fora dele. Para os esquemas:
# `[esquema for esquema, funcao in ferramentas.values()]`.

# %% tags=["exercicio"]
def loop(cliente, mensagens, ferramentas, max_passos=5):
    ...  # escreva aqui

# %%
# Teste: o "modelo" pede os dois preços, depois as duas contas, depois responde.
roteiro = [
    resposta_ferramentas(("preco_produto", {"produto": "cappuccino"}),
                         ("preco_produto", {"produto": "pão de queijo"}),
                         antes="Vou consultar os dois preços."),
    resposta_ferramentas(("multiplicar", {"a": 3, "b": 12.5}),
                         ("multiplicar", {"a": 2, "b": 9.0}), primeiro_id=3),
    resposta_texto("3 cappuccinos custam R$ 37,50 e 2 pães de queijo, R$ 18,00. Total: R$ 55,50."),
]
mensagens = [{"role": "user", "content": "Quanto custam 3 cappuccinos e 2 pães de queijo?"}]
final = loop(ClienteDeMentira(roteiro), mensagens, ferramentas)

assert final is not None, "A função ainda não devolve nada (falta o return?)"
assert final.startswith("3 cappuccinos"), f"Veio {final!r}"
assert len(mensagens) == 6, f"O histórico deveria ter 6 mensagens, tem {len(mensagens)}"
assert [b["tool_use_id"] for b in mensagens[2]["content"]] == ["toolu_01", "toolu_02"], "Os dois resultados vão juntos, na ordem"
print("\nResposta:", final, "\n")
mostrar(mensagens)

# %% tags=["solucao"]
def loop(cliente, mensagens: list, ferramentas: dict, max_passos: int = 5) -> str:
    """Chama o modelo, executa as ferramentas pedidas e repete até ele terminar."""
    esquemas = [esquema for esquema, _funcao in ferramentas.values()]
    for passo in range(1, max_passos + 1):
        resposta = cliente.messages.create(
            model="claude-opus-5-5", max_tokens=2000, tools=esquemas, messages=mensagens,
        )
        mensagens.append({"role": "assistant", "content": resposta.content})   # a resposta INTEIRA

        if resposta.stop_reason == "tool_use":
            resultados = [executar_ferramenta(p, ferramentas) for p in pedidos_de_ferramenta(resposta)]
            mensagens.append({"role": "user", "content": resultados})          # todos juntos, numa mensagem
            continue                                                           # volta ao começo do for
        if resposta.stop_reason == "max_tokens":
            return texto_da_resposta(resposta) + " [resposta cortada]"         # cortada: não executa nada
        return texto_da_resposta(resposta)                                     # end_turn (e os outros)
    return "[limite de passos atingido]"                                       # fora do for: as voltas acabaram

# %% [markdown]
# Leia a saída do teste de cima para baixo. A cada chamada o modelo recebe **tudo** de novo: a pergunta,
# as respostas anteriores e os resultados. É por isso que os tokens de entrada se somam a cada volta.
#
# ## 7. Os outros jeitos de parar
#
# O loop trata dois finais além do `end_turn`. Vamos provocar os dois com roteiros:
#
# - **Resposta cortada** (`max_tokens`): o "modelo" começa um pedido e é interrompido. Repare que a entrada
#   veio incompleta (`{"a": 3}`, sem o `b`). O loop **não** executa nada e devolve o texto com o aviso.
# - **Limite de passos:** o "modelo" pede uma conta atrás da outra e nunca termina. Sem o limite, o loop
#   giraria para sempre e, com um modelo de verdade, cada volta custaria dinheiro.
#
# `resposta.model_copy(update={"stop_reason": "max_tokens"})` copia a resposta trocando só um campo.

# %%
print("--- resposta cortada ---")
cortada = resposta_ferramentas(("multiplicar", {"a": 3}), antes="Vou multiplicar.")
cortada = cortada.model_copy(update={"stop_reason": "max_tokens"})
historico = [{"role": "user", "content": "Quanto é 3 vezes 12,5?"}]
print(loop(ClienteDeMentira([cortada]), historico, ferramentas))
print("mensagens no histórico:", len(historico), "(nenhum tool_result)")

print("\n--- modelo que nunca termina ---")
teimoso = [resposta_ferramentas(("multiplicar", {"a": 2, "b": 2}), primeiro_id=n) for n in range(1, 4)]
print(loop(ClienteDeMentira(teimoso), [{"role": "user", "content": "Multiplique para sempre"}], ferramentas, max_passos=3))

# %% [markdown]
# ## 8. O loop de verdade: `Agente.executar`
#
# O loop do Atlas, em `src/atlas/agente.py`, é este mesmo loop com mais proteções:
#
# | No seu loop | No `Agente.executar` do Atlas |
# |---|---|
# | `for passo in range(1, max_passos + 1)` | o mesmo, com `settings.max_passos` (12) |
# | (não tem) | `orcamento.verificar()` antes de cada chamada: para se o custo passar de US$ 0,50 |
# | `cliente.messages.create(...)` | `self._chamar_modelo(...)`: streaming, cache, esforço e um registro (span) por chamada |
# | `executar_ferramenta` | `_executar_ferramentas`: valida com Pydantic, pede aprovação, roda leituras em paralelo, corta saídas longas |
# | `end_turn` e `max_tokens` | também `refusal` e `pause_turn` |
# | devolve um `str` | devolve um `ResultadoAgente`, com resposta, motivo da parada, passos, custo e o histórico |
#
# Para rodar o Atlas sem chave, usamos o mesmo truque do roteiro. Só muda o formato: o Atlas fala com o modelo
# pelo próprio cliente (`ModelClient`, módulo 1), que tem `create(on_text=..., **parametros)` em vez de
# `messages.create(...)`. As ferramentas, porém, são **as de verdade**: a consulta SQL abaixo roda nos dados
# de vendas do projeto, sem internet.
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `Settings()` | nada: usa os valores padrão de `config.py` | a configuração |
# | `criar_registro(settings)` | a configuração | o registro com todas as ferramentas do Atlas |
# | `Agente(cliente, registro, settings)` | o cliente do modelo, o registro e a configuração | o agente |
# | `agente.executar(pergunta)` | a pergunta (`str`) | um `ResultadoAgente` |

# %%
from atlas.agente import Agente
from atlas.config import Settings
from atlas.tools import criar_registro


class RoteiroParaAtlas:
    """O mesmo roteiro, no formato do cliente do Atlas: create(on_text=..., **parametros)."""

    def __init__(self, roteiro: list[Message]):
        self.roteiro = list(roteiro)

    def create(self, *, on_text=None, **parametros) -> Message:
        return self.roteiro.pop(0)


settings = Settings()                       # valores padrão; não lê o .env
sql = ("SELECT loja, ROUND(SUM(total), 2) AS faturamento FROM vendas "
       "WHERE data LIKE '2026-03%' GROUP BY loja ORDER BY faturamento DESC")
roteiro_atlas = [
    resposta_ferramentas(("consultar_vendas", {"sql": sql})),
    resposta_texto("A Loja Jardins faturou mais em março: R$ 72.952,50 [vendas]."),
]
agente = Agente(RoteiroParaAtlas(roteiro_atlas), criar_registro(settings), settings)
r = agente.executar("Qual loja faturou mais em março?")

print("resposta:", r.resposta)
print("motivo da parada:", r.motivo_parada, "| passos:", r.passos, "| ferramentas:", r.ferramentas_usadas)
print(f"custo calculado com o usage das respostas roteirizadas: US$ {r.custo_usd:.4f}")
print("\nO tool_result que a ferramenta de verdade devolveu:")
print(r.mensagens[2]["content"][0]["content"])

# %% [markdown]
# A estrutura do histórico é a mesma do seu loop: `user`, `assistant` com o pedido, `user` com o resultado,
# `assistant` com a resposta. Abra `src/atlas/agente.py` e procure as linhas que você escreveu no exercício 3.
#
# ## 9. Com o modelo de verdade
#
# As duas células abaixo chamam a API: precisam da chave no `.env`. A primeira roda o **seu** `loop` com o
# cliente de verdade, trocando só o cliente; custa frações de centavo. A segunda roda o Atlas completo,
# montado por `criar_atlas`; custa alguns centavos. Nenhuma célula depois delas depende do que elas criam.

# %% tags=["requer-chave"]
# chama o modelo
import anthropic
from dotenv import load_dotenv

load_dotenv()
cliente_real = anthropic.Anthropic()
conversa = [{"role": "user", "content": "Quanto custam 3 cappuccinos e 2 pães de queijo?"}]
print(loop(cliente_real, conversa, ferramentas, max_passos=6))
print()
mostrar(conversa)

# %% tags=["requer-chave"]
# chama o modelo (o Atlas completo, com as ferramentas de verdade)
from atlas.fabrica import criar_atlas

agente_real = criar_atlas()
r = agente_real.executar("Qual loja faturou mais em março? Ela bateu a meta?")
print(r.resposta)
print(f"\n({r.passos} passos, US$ {r.custo_usd:.4f}, parada: {r.motivo_parada}, ferramentas: {r.ferramentas_usadas})")

# %% [markdown]
# ## Resumo
#
# - O modelo só **pede** ferramentas: blocos `tool_use`, com `stop_reason="tool_use"`. Quem executa é o seu código.
# - Cada pedido recebe um `tool_result` com o mesmo `tool_use_id`, e **todos** os resultados de uma resposta
#   voltam juntos, numa única mensagem `user`.
# - O histórico só cresce: a resposta inteira do modelo e os resultados entram em `mensagens`, e tudo é reenviado a cada chamada.
# - O loop sempre tem saída: `end_turn`, `max_tokens` (sem executar nada) e um limite de passos.
# - `Agente.executar`, do Atlas, é este loop com orçamento, registros, aprovação e paralelismo.
#
# **Próximo caderno:** prompts com tags, cache e um ciclo de autocrítica (caderno 3).
