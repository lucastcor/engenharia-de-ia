# %% [markdown]
# # Caderno 5 · Workflows e multiagentes
#
# Neste caderno você monta quatro dos cinco workflows do curso (o quinto, avaliador-otimizador, você fez no Caderno 3): **encadeamento** com portão de qualidade,
# **roteamento**, **paralelização** e **orquestrador → trabalhadores**. No lugar do modelo entram funções
# de mentira, que esperam um pouco (como uma chamada de verdade) e devolvem sempre o mesmo texto.
# Assim tudo roda sem chave, sem custo, e você vê só o desenho do fluxo.
#
# **Como usar**
#
# - Rode uma célula com **Shift + Enter**. Rode na ordem, de cima para baixo.
# - Células com o comentário `# chama o modelo` precisam da sua chave no arquivo `.env` e custam frações de centavo.
# - Nos exercícios, escreva o seu código na célula do exercício, rode-a e rode a célula de teste logo abaixo.
#   O teste dá erro enquanto o exercício não estiver pronto: é de propósito.
# - Travou? A solução está na célula escondida logo depois do teste. Leia, apague e tente escrever de novo sem olhar.
#
# Corresponde aos **módulos 6 e 7** do curso.

# %% [markdown]
# ## 1. As peças
#
# Três bibliotecas que vêm com o Python:
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `time.sleep(segundos)` | quanto esperar (`float`) | nada; o programa fica parado esse tempo |
# | `time.perf_counter()` | nada | um relógio em segundos (`float`); só serve para medir a **diferença** entre dois momentos |
# | `ThreadPoolExecutor(max_workers=n)` | quantas linhas de execução (*threads*) usar; sem `n`, ele escolhe | um *pool*, usado dentro de um bloco `with` |
# | `pool.map(funcao, itens)` | uma função e uma lista | os resultados de `funcao(item)`, **na ordem dos itens**, calculados ao mesmo tempo |
# | `Callable[[str], str]` | — | uma dica de tipo: "uma função que recebe um `str` e devolve um `str`" |
#
# `ThreadPoolExecutor` vem de `concurrent.futures`, e `Callable`, de `typing`.

# %%
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Callable

ESPERA = 0.2   # segundos: faz de conta que é o tempo de uma chamada à API

inicio = time.perf_counter()
time.sleep(ESPERA)
duracao = time.perf_counter() - inicio
print("esperou pelo menos 0,2 s:", duracao >= ESPERA)   # nunca imprimimos o tempo cru: ele muda a cada execução

# %% [markdown]
# ## 2. Encadeamento com portão
#
# No encadeamento, a saída de um passo é a entrada do próximo. Entre dois passos, o **seu código** pode conferir
# o resultado: é o portão de qualidade. As três primeiras funções abaixo fingem ser chamadas ao modelo.
#
# | Função | Recebe | Devolve |
# |---|---|---|
# | `gerar_topicos(tema)` | o tema (`str`) | 3 tópicos, um por linha (`str`) |
# | `escrever_email(topicos)` | os tópicos (`str`) | o rascunho do e-mail (`str`) |
# | `revisar(texto)` | o rascunho (`str`) | o texto revisado (`str`) |
# | `portao_tamanho(texto, maximo=60)` | o texto e o limite de palavras | o **mesmo** texto, se passou; levanta `ValueError`, se não |

# %%
def gerar_topicos(tema: str) -> str:
    time.sleep(ESPERA)
    return f"1. novo horário: {tema}\n2. vale para todas as lojas\n3. a Loja Praia fecha às 18h"

def escrever_email(topicos: str) -> str:
    time.sleep(ESPERA)
    itens = [linha[3:] for linha in topicos.splitlines()]   # linha[3:] tira o "1. " do começo
    return "Olá! Novidades no Café Aurora: " + "; ".join(itens) + "."

def revisar(texto: str) -> str:
    time.sleep(ESPERA)
    return texto.replace("Olá!", "Olá, cliente querido!")

def portao_tamanho(texto: str, maximo: int = 60) -> str:
    palavras = len(texto.split())   # split() sem argumento corta nos espaços
    if palavras > maximo:
        raise ValueError(f"portão: {palavras} palavras, o máximo é {maximo}")
    return texto

topicos = gerar_topicos("domingo, das 8h às 14h")
rascunho = escrever_email(topicos)
portao_tamanho(rascunho)            # passou? segue. Não passou? o fluxo para aqui.
final = revisar(rascunho)
print(final)

# %% [markdown]
# Agora um rascunho comprido demais. O portão levanta um erro, e o `try/except` mostra a mensagem em vez de parar o caderno.
# Sem o portão, o fluxo gastaria mais uma chamada para revisar um texto que já estava ruim.

# %%
try:
    portao_tamanho(rascunho * 5)    # o mesmo texto repetido 5 vezes
except ValueError as erro:
    print("O fluxo parou ->", erro)

# %% [markdown]
# ### Exercício 1 · Encadear
#
# Escreva `encadear(etapas, entrada)`:
#
# - **Recebe** `etapas`, uma lista de funções que recebem um `str` e devolvem um `str`, e `entrada` (`str`).
# - **Devolve** o texto (`str`) que sai da última etapa. A saída de cada etapa é a entrada da próxima.
# - Com a lista vazia, devolve a própria entrada.
#
# Dica: guarde o texto numa variável e, num `for`, troque o valor dela pelo resultado de cada etapa.
# O portão entra na lista como qualquer outra etapa.

# %% tags=["exercicio"]
def encadear(etapas, entrada):
    ...  # escreva aqui

# %%
# Teste
resultado = encadear([gerar_topicos, escrever_email, portao_tamanho, revisar], "domingo, das 8h às 14h")
assert resultado == final, f"Veio {resultado!r}"
assert encadear([], "igual") == "igual", "Sem etapas, devolva a entrada"
print("Certo:", resultado)

# %% tags=["solucao"]
def encadear(etapas: list[Callable[[str], str]], entrada: str) -> str:
    """Passa a entrada por cada etapa, em ordem. Um portão que levanta erro para o fluxo."""
    texto = entrada
    for etapa in etapas:
        texto = etapa(texto)   # a saída de uma etapa é a entrada da próxima
    return texto

# %% [markdown]
# No Atlas, o encadeamento aparece no exemplo `exemplos/07_workflows.py`, com chamadas de verdade e um `assert` como portão.
#
# ## 3. Roteamento
#
# O roteador do Atlas é a função `rotear`, em `atlas/workflows.py`. Ela pede ao modelo rápido uma `Rota`
# (`categoria` igual a `"conversa"` ou `"pesquisa"`, mais um `motivo`).
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `workflows.rotear(cliente, settings, mensagem)` | um cliente com o método `parse`, as configurações e o texto | um objeto `Rota` |
# | `Settings()` | nada (usa os valores padrão, sem ler o `.env`) | as configurações do Atlas |
#
# Para rodar sem a API, criamos um **cliente de mentira**: ele guarda o pedido que recebeu e devolve uma `Rota` pronta.
# O `rotear` só lê `resposta.parsed_output`, então basta um objeto com esse campo.
# Importamos o módulo inteiro (`from atlas import workflows`) porque você vai escrever a sua própria `rotear` mais abaixo.

# %%
from atlas import workflows
from atlas.config import Settings
from atlas.workflows import Rota

class RespostaParse:
    """O mínimo de uma resposta de `parse`: o campo parsed_output. Sem `usage`, o custo conta como zero."""
    def __init__(self, saida):
        self.parsed_output = saida

class ClienteDeMentira:
    """Imita o cliente do Atlas: guarda os pedidos e devolve sempre a mesma Rota."""
    def __init__(self, rota: Rota):
        self.rota = rota
        self.pedidos = []

    def parse(self, **params):          # **params junta todos os parâmetros com nome num dicionário
        self.pedidos.append(params)
        return RespostaParse(self.rota)

settings = Settings()
cliente = ClienteDeMentira(Rota(categoria="conversa", motivo="é um cumprimento"))
rota = workflows.rotear(cliente, settings, "bom dia, Atlas!")
print("categoria:", rota.categoria, "| motivo:", rota.motivo)

pedido = cliente.pedidos[0]             # o que o rotear mandaria para a API
print("modelo:", pedido["model"])
print("esforço:", pedido["output_config"])
print("formato:", pedido["output_format"].__name__)

# %% [markdown]
# Repare que o roteador usa o modelo **rápido** (o Haiku) com esforço baixo: classificar é simples, e o roteador
# precisa ser barato para valer a pena.
#
# ### Exercício 2 · Um roteador com saída segura
#
# Agora sem saída estruturada. Escreva `rotear(pergunta, rotas, classificar, seguro="pesquisa")`:
#
# - **Recebe** a `pergunta` (`str`); `rotas`, um `dict` de categoria para uma função que responde;
#   `classificar`, uma função que recebe a pergunta e devolve o nome de uma categoria; e `seguro`, a rota usada
#   quando a categoria não existe em `rotas`.
# - **Devolve** a resposta (`str`) da rota escolhida.
#
# Dica: `rotas[categoria]` é uma função; chame-a com a pergunta. Antes, troque a categoria por `seguro` se ela não estiver em `rotas`.
#
# Para testar, usamos um classificador de mentira, que só procura cumprimentos:

# %%
def classificar_por_palavras(mensagem: str) -> str:
    cumprimentos = {"oi", "olá", "bom dia", "boa tarde", "obrigado"}
    texto = mensagem.lower().strip(" !?.")   # strip tira esses caracteres das pontas
    return "conversa" if texto in cumprimentos else "pesquisa"

rotas = {
    "conversa": lambda p: "Oi! Em que posso ajudar?",          # lambda: uma função de uma linha, sem nome
    "pesquisa": lambda p: f"[agente completo pesquisa: {p}]",
}
for msg in ["Bom dia!", "qual o faturamento de março?"]:
    print(f"{msg!r} -> {classificar_por_palavras(msg)}")

# %% tags=["exercicio"]
def rotear(pergunta, rotas, classificar, seguro="pesquisa"):
    ...  # escreva aqui

# %%
# Teste
r = rotear("Bom dia!", rotas, classificar_por_palavras)
assert r == "Oi! Em que posso ajudar?", f"Veio {r!r}"
r = rotear("faturamento de março?", rotas, classificar_por_palavras)
assert r == "[agente completo pesquisa: faturamento de março?]", f"Veio {r!r}"
r = rotear("oi", rotas, lambda p: "Conversa.")   # o classificador respondeu algo fora da lista
assert r == "[agente completo pesquisa: oi]", f"Sem saída segura? Veio {r!r}"
print("Certo: a categoria estranha caiu na rota segura ->", r)

# %% tags=["solucao"]
def rotear(pergunta: str, rotas: dict[str, Callable[[str], str]],
           classificar: Callable[[str], str], seguro: str = "pesquisa") -> str:
    categoria = classificar(pergunta)
    if categoria not in rotas:     # "Conversa." ou "acho que é pesquisa": vai para o lado seguro
        categoria = seguro
    return rotas[categoria](pergunta)

# %% [markdown]
# ## 4. Paralelização
#
# No seccionamento, cada chamada cuida de uma parte independente. Abaixo, `analisar(aspecto)` finge uma chamada que
# lê um comentário de cliente e diz o que ele fala sobre um aspecto. Primeiro rodamos um de cada vez, depois todos juntos,
# e comparamos o tempo.
#
# Funciona porque a função passa o tempo **esperando** (como uma chamada à API). Enquanto uma espera, as outras também esperam,
# em paralelo.

# %%
def analisar(aspecto: str) -> str:
    """Finge uma chamada ao modelo sobre um aspecto do comentário."""
    time.sleep(ESPERA)
    achados = {"produto": "café ótimo", "ambiente": "música alta demais", "limpeza": "banheiro sujo"}
    return achados.get(aspecto, "não mencionado")   # .get devolve o padrão quando a chave não existe

aspectos = ["produto", "ambiente", "limpeza", "atendimento"]

inicio = time.perf_counter()
em_sequencia = [analisar(a) for a in aspectos]
tempo_sequencia = time.perf_counter() - inicio

inicio = time.perf_counter()
with ThreadPoolExecutor() as pool:
    juntos = list(pool.map(analisar, aspectos))
tempo_paralelo = time.perf_counter() - inicio

for a, r in zip(aspectos, juntos):   # zip junta as duas listas em pares
    print(f"{a:>11}: {r}")            # :>11 alinha o texto à direita em 11 casas
print("\nmesmos resultados, na mesma ordem:", juntos == em_sequencia)
print("paralelo levou menos da metade:", tempo_paralelo < tempo_sequencia / 2)

# %% [markdown]
# ### Exercício 3 · Em paralelo
#
# Escreva `em_paralelo(funcao, itens)`:
#
# - **Recebe** uma `funcao` de um argumento e uma lista `itens`.
# - **Devolve** uma lista com `funcao(item)` de cada item, na mesma ordem de `itens`, calculados ao mesmo tempo.
#
# Dica: é a célula acima, sem os relógios: um `with ThreadPoolExecutor() as pool:` e um `list(pool.map(...))`.

# %% tags=["exercicio"]
def em_paralelo(funcao, itens):
    ...  # escreva aqui

# %%
# Teste
inicio = time.perf_counter()
resultado = em_paralelo(analisar, aspectos)
tempo = time.perf_counter() - inicio
assert resultado == em_sequencia, f"Veio {resultado!r}"
assert tempo < tempo_sequencia / 2, "Ainda está rodando um de cada vez?"
print("Certo: mesmos resultados e menos da metade do tempo")

# %% tags=["solucao"]
def em_paralelo(funcao: Callable, itens: list) -> list:
    with ThreadPoolExecutor() as pool:
        return list(pool.map(funcao, itens))   # pool.map mantém a ordem dos itens

# %% [markdown]
# ## 5. Orquestrador → trabalhadores, com o código do Atlas
#
# No modo equipe, quem divide o trabalho é o **modelo**: o planejador devolve um `Plano` com 1 a 4 subperguntas.
# Cada subpergunta vai para um `Agente` novo, com o modelo rápido, e todos rodam em paralelo. No fim, o sintetizador
# junta os achados.
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `pesquisar_em_equipe(cliente, registro, settings, pergunta)` | um cliente com `parse` e `create`, as ferramentas, as configurações e a pergunta | um `ResultadoEquipe` com `resposta`, `subperguntas`, `parciais` e `custo_usd` |
# | `criar_registro(settings)` | as configurações | o `RegistroDeFerramentas` com todas as ferramentas do Atlas |
#
# O cliente de mentira abaixo responde **pelo conteúdo do pedido**, e não por uma lista em ordem. Como os trabalhadores
# rodam ao mesmo tempo, a ordem em que chegam ao cliente muda a cada execução; o conteúdo, não.
# As respostas são montadas à mão com as classes do SDK (`Message`, `TextBlock`, `Usage`), só para estudo.

# %%
from anthropic.types import Message, TextBlock, Usage

from atlas.equipe import Plano, pesquisar_em_equipe
from atlas.tools import criar_registro

def resposta_de_texto(texto: str, modelo: str) -> Message:
    """Uma resposta montada à mão, no formato do SDK: 1.000 tokens de entrada e 100 de saída."""
    return Message(id="msg_estudo", type="message", role="assistant", model=modelo,
                   content=[TextBlock(type="text", text=texto)], stop_reason="end_turn",
                   stop_sequence=None, usage=Usage(input_tokens=1000, output_tokens=100))

class EquipeDeMentira:
    def __init__(self, subperguntas: list[str]):
        self.subperguntas = subperguntas
        self.chamadas = []                  # (papel, modelo) de cada chamada

    def parse(self, **params):              # o planejador
        self.chamadas.append(("planejador", params["model"]))
        return RespostaParse(Plano(subperguntas=self.subperguntas))

    def create(self, *, on_text=None, **params):   # trabalhadores e sintetizador
        time.sleep(ESPERA)
        pedido = params["messages"][-1]["content"]
        if pedido.startswith("Pergunta original"):
            self.chamadas.append(("sintetizador", params["model"]))
            texto = f"Síntese de {pedido.count('<achado')} achados, com as fontes."
        else:
            self.chamadas.append(("trabalhador", params["model"]))
            texto = f"Achado: {pedido.splitlines()[0]} [vendas]"
        return resposta_de_texto(texto, params["model"])

# %%
subperguntas = [
    "Qual foi o faturamento da loja Centro do Café Aurora em março de 2026?",
    "Qual foi o faturamento da loja Praia do Café Aurora em março de 2026?",
    "Qual é a meta mensal das lojas Centro e Praia do Café Aurora?",
]
equipe = EquipeDeMentira(subperguntas)

inicio = time.perf_counter()
r = pesquisar_em_equipe(equipe, criar_registro(settings), settings,
                        "Compare as lojas Centro e Praia em março de 2026 com a meta.")
tempo = time.perf_counter() - inicio

for parcial in r.parciais:              # na mesma ordem das subperguntas
    print("-", parcial.resposta)
print("\nResposta final:", r.resposta)
print(f"Custo somado: US$ {r.custo_usd:.5f}")
for papel, modelo in sorted(equipe.chamadas):
    print(f"  {papel:>12}: {modelo}")
print("\ntrabalhadores rodaram em paralelo:", tempo < (len(subperguntas) + 1) * ESPERA)

# %% [markdown]
# Leia o custo: 3 trabalhadores no Haiku (US$ 0,00015 cada) mais o sintetizador no Opus (US$ 0,006).
# O planejador entra com zero porque a resposta de mentira não tem `usage`. Com o modelo de verdade, ele também custaria.
# Repare que quase todo o custo está nas pontas, no modelo caro, mesmo com só uma chamada.
#
# Com a sua chave, a célula abaixo roda o modo equipe de verdade. São várias chamadas: o planejador, cada trabalhador
# (que pode usar ferramentas e dar várias voltas) e o sintetizador.

# %% tags=["requer-chave"]
# chama o modelo (várias vezes: planejador, trabalhadores e sintetizador)
from atlas.llm_aberto import criar_cliente   # Claude, ou o modelo aberto se ATLAS_BASE_URL existir

settings_reais = Settings.do_ambiente()
real = pesquisar_em_equipe(criar_cliente(settings_reais), criar_registro(settings_reais), settings_reais,
                           "Compare as três lojas em março de 2026 e diga qual ficou mais longe da meta.")
print(real.subperguntas)
print(real.resposta)
print(f"US$ {real.custo_usd:.4f}")

# %% [markdown]
# ## Resumo
#
# - **Encadeamento:** a saída de um passo é a entrada do próximo, e um portão em código pode parar o fluxo.
# - **Roteamento:** um classificador barato escolhe o caminho. Sempre defina uma rota segura para quando a classificação falha.
# - **Paralelização:** tarefas independentes que passam o tempo esperando rodam juntas com `ThreadPoolExecutor`; `pool.map` mantém a ordem.
# - **Orquestrador → trabalhadores:** o modelo divide o trabalho; o seu código roda os trabalhadores em paralelo e junta os achados.
#   O custo se concentra nas pontas, no modelo caro.
#
# **Próximo caderno:** memória e busca. Você escreve o BM25 do zero e vê uma memória que sobrevive entre conversas.
