# %% [markdown]
# # Caderno 10 · API e produção
#
# Neste caderno você escreve uma API HTTP do zero, com validação, testes e uma rota de streaming.
# Depois testa a API real do Atlas com um cliente falso e lê a configuração pelo ambiente.
# Nada aqui chama o modelo: tudo roda sem chave, sem servidor e sem custo.
#
# **Como usar**
#
# - Rode uma célula com **Shift + Enter**. Rode na ordem, de cima para baixo.
# - Nos exercícios, escreva o seu código na célula do exercício, rode-a e rode a célula de teste logo abaixo.
#   O teste dá erro enquanto o exercício não estiver pronto: é de propósito.
# - Travou? A solução está na célula escondida logo depois do teste (clique na barra ou nos três pontinhos para abrir).
#   Rodar a solução substitui a sua função; leia, apague e tente escrever de novo sem olhar.
#
# Corresponde aos **módulos 14 e 15** do curso.

# %% [markdown]
# ## 1. O formato do pedido e da resposta
#
# Uma API recebe e devolve JSON. Antes de escrever as rotas, descrevemos esse JSON com classes do
# **Pydantic** (instalado pelo `uv sync`). O FastAPI usa essas classes para validar cada pedido sozinho.
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `class Pedido(BaseModel): campo: tipo` | os campos, cada um com seu tipo | uma classe de modelo |
# | `Field(min_length=1, max_length=500)` | limites e, opcional, o valor padrão como primeiro argumento | a regra do campo; use como valor padrão: `campo: str = Field(...)` |
# | `Pedido.model_validate(dados)` | um `dict` | um objeto `Pedido` validado, ou levanta `ValidationError` |
# | `objeto.model_dump()` | nada | um `dict` com os campos |
# | `erro.errors(include_url=False)` | nada | a lista de problemas, um `dict` por campo errado |
#
# `str | None = None` quer dizer "texto ou nada; se não vier, fica `None`".

# %%
import json

from pydantic import BaseModel, Field, ValidationError


class PedidoPergunta(BaseModel):
    mensagem: str = Field(min_length=1, max_length=500)   # obrigatória, de 1 a 500 caracteres
    sessao_id: str | None = None                          # opcional


class RespostaPergunta(BaseModel):
    resposta: str
    passos: int


pedido = PedidoPergunta.model_validate({"mensagem": "Qual o horário da loja?"})
print(pedido)
print(pedido.model_dump())

try:
    PedidoPergunta.model_validate({"mensagem": ""})
except ValidationError as erro:
    for problema in erro.errors(include_url=False):
        print(problema["loc"], problema["type"], "-", problema["msg"])

# %% [markdown]
# ## 2. A API: uma função por rota
#
# O **FastAPI** (instalado pelo `uv sync`) transforma funções Python em rotas HTTP.
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `FastAPI(title=..., version=...)` | opcionais: título e versão | o app, onde as rotas são registradas |
# | `@app.get("/caminho")` | o caminho | um **decorator** que registra a função logo abaixo como a resposta a `GET /caminho` |
# | `@app.post("/caminho", response_model=Modelo)` | o caminho e o modelo da resposta | idem, para `POST`; o corpo JSON do pedido chega no parâmetro com tipo Pydantic |
#
# Um decorator é o `@algo` em cima de uma função: ele recebe a função e faz alguma coisa com ela.
# Aqui, guarda a função na lista de rotas do app.
#
# No lugar do agente, usamos um **agente de mentira**: uma função que responde na hora, sem modelo.
# As rotas ficam **dentro** de `criar_app`, como no Atlas.

# %%
from fastapi import FastAPI


def agente_de_mentira(mensagem: str) -> str:
    """Faz o papel do agente: responde na hora, sem modelo e sem custo."""
    return f"Você perguntou: {mensagem}"


def criar_app() -> FastAPI:
    app = FastAPI(title="Mini Atlas", version="0.1.0")

    @app.get("/saude")                     # GET /saude chama esta função
    def saude() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/perguntar", response_model=RespostaPergunta)
    def perguntar(pedido: PedidoPergunta) -> RespostaPergunta:
        # Quando esta linha roda, o FastAPI já validou o JSON e montou o PedidoPergunta.
        return RespostaPergunta(resposta=agente_de_mentira(pedido.mensagem), passos=1)

    return app


app = criar_app()
print([rota.path for rota in app.routes])   # as rotas registradas; /docs e /openapi.json o FastAPI cria sozinho

# %% [markdown]
# ## 3. Testar sem subir servidor
#
# O `TestClient` (de `fastapi.testclient`; precisa do `httpx`, que está no grupo `dev`) conversa com o app
# **sem abrir porta nenhuma**. É assim que os testes do Atlas testam a API.
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `TestClient(app)` | o app | um cliente de teste |
# | `api.get(caminho)` | o caminho | uma resposta |
# | `api.post(caminho, json={...})` | o caminho e o corpo como `dict` | uma resposta |
# | `resposta.status_code` | — | o código HTTP (`int`): 200 deu certo, 422 dados inválidos, 404 rota inexistente |
# | `resposta.json()` | nada | o corpo da resposta convertido em `dict` |

# %%
from fastapi.testclient import TestClient

api = TestClient(app)

r = api.get("/saude")
print(r.status_code, r.json())

r = api.post("/perguntar", json={"mensagem": "Qual o horário da loja?"})
print(r.status_code, r.json())

r = api.post("/perguntar", json={"mensagem": ""})   # a função nem chega a rodar
print(r.status_code)
for problema in r.json()["detail"]:
    print(problema["loc"], problema["type"], "-", problema["msg"])

# %% [markdown]
# Repare no `loc`: `['body', 'mensagem']` quer dizer "no corpo do pedido, campo `mensagem`".
# Com um corpo inválido, o FastAPI devolve 422 antes de chamar `perguntar`. Num agente, isso quer dizer
# que nenhum token é gasto com um pedido malformado.
#
# ### Exercício 1 · Uma rota nova: GET /versao
#
# Escreva `adicionar_rota_versao(app)`:
#
# - **Recebe** um app do FastAPI.
# - **Não devolve** nada: registra no app a rota `GET /versao`, que responde `{"versao": ...}` com a versão do app.
#
# Dica: dentro da função, escreva uma função de rota com `@app.get("/versao")` em cima.
# A versão passada em `FastAPI(version=...)` fica em `app.version`.

# %% tags=["exercicio"]
def adicionar_rota_versao(app):
    ...  # escreva aqui

# %%
# Teste: rode depois de escrever a sua função
app_v = criar_app()
adicionar_rota_versao(app_v)
r = TestClient(app_v).get("/versao")
assert r.status_code == 200, f"Veio status {r.status_code} (a rota foi registrada?)"
assert r.json() == {"versao": "0.1.0"}, f"Veio {r.json()!r}"
print("Certo:", r.json())

# %% tags=["solucao"]
def adicionar_rota_versao(app: FastAPI) -> None:
    """Registra GET /versao no app recebido."""

    @app.get("/versao")
    def versao() -> dict[str, str]:
        return {"versao": app.version}   # a versão que foi passada em FastAPI(version=...)

# %% [markdown]
# ### Exercício 2 · Validação que devolve 422
#
# Escreva a classe `PedidoBusca`, o corpo de uma rota de busca:
#
# - `consulta`: texto obrigatório, de 1 a 100 caracteres.
# - `limite`: inteiro de 1 a 8, com padrão 3.
#
# O teste monta uma rota `POST /buscar` com a sua classe e confere que pedidos fora das regras voltam com 422.
#
# Dica: `Field(3, ge=1, le=8)` dá o padrão 3 e os limites (`ge` é "maior ou igual"; `le`, "menor ou igual").

# %% tags=["exercicio"]
class PedidoBusca(BaseModel):
    ...  # escreva aqui: consulta (texto de 1 a 100 caracteres) e limite (inteiro de 1 a 8, padrão 3)

# %%
# Teste
app_busca = FastAPI()


@app_busca.post("/buscar")
def buscar(pedido: PedidoBusca) -> dict:
    return pedido.model_dump()


api_busca = TestClient(app_busca)
ok = api_busca.post("/buscar", json={"consulta": "reembolso"})
assert ok.status_code == 200 and ok.json() == {"consulta": "reembolso", "limite": 3}, f"Veio {ok.status_code}: {ok.json()!r}"
for corpo in [{"consulta": ""}, {"consulta": "reembolso", "limite": 50}, {"limite": 2}]:
    r = api_busca.post("/buscar", json=corpo)
    assert r.status_code == 422, f"{corpo} deveria dar 422, veio {r.status_code}"
    print(corpo, "->", r.status_code, r.json()["detail"][0]["type"])
print("Certo: a API recusa sozinha o que está fora das regras.")

# %% tags=["solucao"]
class PedidoBusca(BaseModel):
    consulta: str = Field(min_length=1, max_length=100)
    limite: int = Field(3, ge=1, le=8)   # padrão 3; ge = maior ou igual, le = menor ou igual

# %% [markdown]
# ## 4. Eventos no formato SSE
#
# Para mostrar o texto chegando aos pedaços, a API do Atlas envia **eventos** no formato SSE (*Server-Sent Events*).
# Cada evento é uma linha que começa com `data: `, seguida de um JSON e de uma **linha em branco**.
# No texto, isso quer dizer que cada evento termina com `\n\n`:
#
# ```
# data: {"tipo": "texto", "dados": {"delta": "O faturamento"}}
#
# data: {"tipo": "fim", "dados": {"motivo_parada": "fim"}}
#
# ```
#
# ### Exercício 3 · Formate um evento
#
# Escreva `formatar_sse(evento, dados)`:
#
# - **Recebe** o tipo do evento (`str`, como `"texto"`) e os dados (`dict`).
# - **Devolve** um `str`: `"data: "`, o JSON de `{"tipo": evento, "dados": dados}` e `"\n\n"`.
#
# Dica: `json.dumps(objeto, ensure_ascii=False)` devolve o JSON como texto e mantém os acentos.

# %% tags=["exercicio"]
def formatar_sse(evento, dados):
    ...  # escreva aqui

# %%
# Teste
linha = formatar_sse("texto", {"delta": "Olá"})
esperado = 'data: {"tipo": "texto", "dados": {"delta": "Olá"}}\n\n'
assert linha == esperado, f"Veio {linha!r}"
assert formatar_sse("fim", {}).endswith("\n\n"), "Todo evento termina com uma linha em branco"
print("Certo:", repr(linha))   # repr mostra o \n em vez de pular a linha

# %% tags=["solucao"]
def formatar_sse(evento: str, dados: dict) -> str:
    """Um evento no formato SSE: 'data: ' + JSON + linha em branco."""
    corpo = json.dumps({"tipo": evento, "dados": dados}, ensure_ascii=False)
    return f"data: {corpo}\n\n"

# %% [markdown]
# ## 5. Uma rota de streaming com um gerador
#
# Uma função com `yield` é um **gerador**. Chamar a função não roda nada: só devolve um objeto. Cada vez que
# alguém pede o próximo valor (com `next()` ou com um `for`), ela roda até o próximo `yield`, entrega o valor e pausa ali.
# A `StreamingResponse` faz exatamente isso: pede um valor de cada vez e manda cada um para o cliente assim que sai.
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `StreamingResponse(gerador, media_type="text/event-stream")` | um gerador de textos e o tipo do conteúdo | uma resposta enviada aos pedaços |
# | `with api.stream("POST", caminho, json={...}) as resp:` | o método, o caminho e o corpo | uma resposta lida aos pedaços, dentro do `with` |
# | `resp.iter_lines()` | nada | as linhas do corpo, uma por vez (`str`), sem o `\n` |
#
# Esta célula usa o `formatar_sse` do Exercício 3. Se você ainda não o resolveu, rode a célula da solução antes.

# %%
from typing import Iterator

from fastapi.responses import StreamingResponse


def pedacos_da_resposta(mensagem: str) -> Iterator[str]:
    """Um gerador: entrega a resposta do agente de mentira em pedaços, um por yield."""
    for palavra in agente_de_mentira(mensagem).split():
        yield formatar_sse("texto", {"delta": palavra + " "})
    yield formatar_sse("fim", {"motivo_parada": "fim"})


gerador = pedacos_da_resposta("oi")
print(type(gerador).__name__)   # chamar a função não rodou nada: devolveu um gerador
print(repr(next(gerador)))      # next() pede o próximo valor: roda até o primeiro yield


@app.post("/perguntar/stream")
def perguntar_stream(pedido: PedidoPergunta) -> StreamingResponse:
    return StreamingResponse(pedacos_da_resposta(pedido.mensagem), media_type="text/event-stream")


with api.stream("POST", "/perguntar/stream", json={"mensagem": "Qual o horário?"}) as resp:
    print(resp.status_code, resp.headers["content-type"])
    for linha in resp.iter_lines():
        if linha.startswith("data: "):   # as linhas vazias só separam os eventos
            print(linha)

# %% [markdown]
# ## 6. Fila e thread: como o Atlas liga o agente ao gerador
#
# O agente do Atlas não tem `yield`. Ele trabalha até o fim e, a cada acontecimento, chama uma função `ao_evento`.
# Para virar streaming, a API roda o agente numa **thread** (uma linha de execução ao lado do resto do programa)
# e usa uma **fila** como esteira: a thread põe os eventos, o gerador tira e envia. O `None` no fim avisa que acabou.
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `queue.Queue()` | nada | uma fila vazia, segura entre threads (vem com o Python) |
# | `fila.put(item)` | qualquer objeto | nada; põe no fim da fila |
# | `fila.get()` | nada | o item mais antigo; se a fila estiver vazia, **espera** chegar um |
# | `threading.Thread(target=funcao, daemon=True).start()` | a função a rodar | nada; a função começa a rodar em outra thread, e o programa segue |
#
# `while (evento := fila.get()) is not None:` usa o `:=`, que guarda o valor e já o usa na condição:
# "pegue o próximo da fila, chame de `evento` e continue enquanto ele não for `None`".

# %%
import queue
import threading


def agente_que_avisa(ao_evento) -> None:
    """Imita o Atlas: trabalha e chama ao_evento a cada acontecimento (sem yield)."""
    ao_evento({"tipo": "ferramenta", "dados": {"nome": "consultar_vendas"}})
    ao_evento({"tipo": "texto", "dados": {"delta": "O faturamento de março foi "}})
    ao_evento({"tipo": "texto", "dados": {"delta": "R$ 178.415,00."}})


fila = queue.Queue()


def trabalhar() -> None:
    try:
        agente_que_avisa(ao_evento=fila.put)   # passamos o próprio método put: cada evento vai direto para a fila
        fila.put({"tipo": "fim", "dados": {}})
    finally:
        fila.put(None)                         # o aviso de "acabou", mesmo se o agente quebrar


def eventos() -> Iterator[str]:
    while (evento := fila.get()) is not None:
        yield formatar_sse(evento["tipo"], evento["dados"])


threading.Thread(target=trabalhar, daemon=True).start()
for texto_sse in eventos():
    print(texto_sse, end="")

# %% [markdown]
# Sem o `finally`, um erro no agente deixaria a fila sem o `None`, e o gerador esperaria para sempre.
#
# ## 7. A API real do Atlas, com um cliente falso
#
# A função `criar_app(fabrica)` do Atlas recebe a **fábrica** que cria o agente de cada sessão. Na produção, é a `criar_atlas`
# com o cliente real. Aqui, passamos uma fábrica que usa um **cliente roteirizado**: uma classe com os mesmos métodos
# do cliente real (`create` e `parse`) que devolve respostas montadas à mão, com os tipos do SDK. São respostas montadas
# para estudo, no mesmo formato das reais.
#
# | Peça | O que faz aqui |
# |---|---|
# | `Message`, `TextBlock`, `ToolUseBlock`, `Usage` | os tipos do SDK `anthropic` para montar as respostas |
# | `criar_atlas(settings, cliente=..., aprovador=..., tracer=...)` | a fábrica real do Atlas, com o nosso cliente no lugar do real |
# | `replace(Settings(), ...)` | uma configuração com as pastas de gravação numa pasta temporária |
# | `tempfile.TemporaryDirectory()` | cria uma pasta temporária; `.cleanup()` apaga |
#
# A primeira célula abaixo monta as peças. A segunda faz duas perguntas na mesma conversa, mandando de volta,
# na segunda, o `sessao_id` que veio na primeira. Como o `sessao_id` e o `trace_id` são aleatórios, não os imprimimos: só comparamos.
# Se a sessão funcionar, o modelo recebe 1 mensagem na primeira chamada e 3 na segunda: a primeira pergunta,
# a primeira resposta e a pergunta nova. O custo de 0,006 é a conta do Opus 5.5 para 1.000 tokens de entrada e 100 de saída.
# No fim, um `sessao_id` que a API nunca entregou volta com 404, sem chamar o modelo.
#
# A terceira célula testa o streaming. O roteiro pede a ferramenta `calcular` e depois responde; a ferramenta roda de verdade,
# pelo registro do Atlas.

# %%
import tempfile
from dataclasses import replace
from pathlib import Path

from anthropic.types import Message, TextBlock, ToolUseBlock, Usage

from atlas.api import criar_app as criar_app_atlas
from atlas.config import Settings
from atlas.fabrica import criar_atlas
from atlas.tracing import Tracer


def msg_texto(texto: str) -> Message:
    """Resposta montada para estudo: o modelo só escreve texto e termina."""
    return Message(id="msg_estudo", type="message", role="assistant", model="claude-opus-5-5",
                   content=[TextBlock(type="text", text=texto)], stop_reason="end_turn",
                   stop_sequence=None, usage=Usage(input_tokens=1000, output_tokens=100))


def msg_ferramenta(nome: str, entrada: dict) -> Message:
    """Resposta montada para estudo: o modelo pede uma ferramenta."""
    return Message(id="msg_estudo", type="message", role="assistant", model="claude-opus-5-5",
                   content=[ToolUseBlock(type="tool_use", id="toolu_1", name=nome, input=entrada)],
                   stop_reason="tool_use", stop_sequence=None, usage=Usage(input_tokens=1000, output_tokens=50))


class ClienteRoteirizado:
    """Faz o papel do ModelClient: devolve as respostas da lista, em ordem, sem rede."""

    def __init__(self, respostas: list[Message]):
        self.respostas = list(respostas)
        self.recebidas: list[int] = []        # quantas mensagens chegaram em cada chamada

    def create(self, *, on_text=None, **params):
        self.recebidas.append(len(params["messages"]))
        resposta = self.respostas.pop(0)
        if on_text:                            # o agente quer o texto aos pedaços (streaming)
            for bloco in resposta.content:
                if bloco.type == "text":
                    on_text(bloco.text)
        return resposta

    def parse(self, **params):
        raise NotImplementedError("este caderno não usa saída estruturada")


pasta_temp = tempfile.TemporaryDirectory()    # traces, relatórios e memória iriam para cá
tmp = Path(pasta_temp.name)
settings = replace(Settings(), dir_saidas=tmp / "saidas", dir_traces=tmp / "traces",
                   arquivo_memoria=tmp / "memoria.json", fallback_recusa=False)


def montar_api(respostas: list[Message]) -> tuple[TestClient, ClienteRoteirizado]:
    """A API real do Atlas, com uma fábrica que usa o cliente roteirizado."""
    cliente = ClienteRoteirizado(respostas)

    def fabrica(aprovador=None):              # a API chama fabrica(aprovador=NegarSempre())
        return criar_atlas(settings, cliente=cliente, aprovador=aprovador, tracer=Tracer())

    return TestClient(criar_app_atlas(fabrica)), cliente


print("Pronto. Modelo do agente:", settings.modelo)

# %%
api_atlas, cliente = montar_api([msg_texto("Olá! Sou o Atlas."), msg_texto("Você perguntou de março.")])
print(api_atlas.get("/saude").json())

primeira = api_atlas.post("/chat", json={"mensagem": "oi"}).json()
print({k: primeira[k] for k in ["resposta", "motivo_parada", "passos", "ferramentas", "custo_usd"]})

segunda = api_atlas.post("/chat", json={"mensagem": "e março?", "sessao_id": primeira["sessao_id"]}).json()
print("mesma sessão:", segunda["sessao_id"] == primeira["sessao_id"])
print("mensagens que o modelo recebeu em cada chamada:", cliente.recebidas)

inventada = api_atlas.post("/chat", json={"mensagem": "oi", "sessao_id": "abc123"})   # um id que a API nunca deu
print("id inventado:", inventada.status_code, inventada.json()["detail"])

# %%
# Streaming: o modelo pede a ferramenta calcular e depois responde
api_atlas, cliente = montar_api([msg_ferramenta("calcular", {"expressao": "2+2"}), msg_texto("2 + 2 = 4.")])

with api_atlas.stream("POST", "/chat/stream", json={"mensagem": "Quanto é 2 + 2?"}) as resp:
    recebidos = [json.loads(linha[6:]) for linha in resp.iter_lines() if linha.startswith("data: ")]   # [6:] tira o "data: "

for evento in recebidos:
    dados = {k: v for k, v in evento["dados"].items() if k not in ("sessao_id", "trace_id")}   # sem os ids aleatórios
    print(f'{evento["tipo"]:>10}: {dados}')   # :>10 alinha o texto à direita em 10 casas

pasta_temp.cleanup()   # apaga a pasta temporária

# %% [markdown]
# Quatro tipos de evento, na ordem em que aconteceram: o pedido da ferramenta, o resultado (com uma prévia),
# o texto da resposta e o fim, com o custo das duas chamadas somado. É isso que uma tela de chat recebe para mostrar
# "consultando..." e o texto chegando.
#
# ## 8. Configuração vem do ambiente
#
# `Settings.do_ambiente()` lê o arquivo `.env` e as variáveis `ATLAS_*`. Para estudar sem depender do seu `.env`,
# usamos `patch`, da biblioteca `unittest.mock` (vem com o Python), que troca algo **só dentro de um bloco `with`**:
#
# | Chamada | Recebe | Faz |
# |---|---|---|
# | `patch.dict(os.environ, {...})` | o dicionário e os valores novos | põe as variáveis dentro do bloco e restaura o ambiente na saída |
# | `patch("atlas.config.load_dotenv")` | o caminho completo de uma função | troca a função por uma que não faz nada; aqui, o `.env` não é lido |
#
# Variáveis de ambiente são sempre texto. Repare como `do_ambiente` converte cada uma para o tipo do campo.

# %%
import os
from unittest.mock import patch

variaveis = {"ATLAS_ESFORCO": "low", "ATLAS_MAX_PASSOS": "5", "ATLAS_ORCAMENTO_USD": "0.20",
             "ATLAS_FALLBACK_RECUSA": "nao"}

with patch.dict(os.environ, variaveis), patch("atlas.config.load_dotenv"):   # dois "with" numa linha só
    configurado = Settings.do_ambiente()
    print("dentro do with:", repr(os.environ["ATLAS_MAX_PASSOS"]))         # texto

print(configurado.esforco, configurado.max_passos, configurado.orcamento_usd, configurado.fallback_recusa)
print("depois do with:", os.environ.get("ATLAS_MAX_PASSOS"))               # o ambiente voltou ao que era
print("padrão, sem ambiente:", Settings().max_passos)

# %% [markdown]
# É o mesmo mecanismo do Docker: `docker run -e ATLAS_ESFORCO=low ... atlas` muda a configuração sem mudar a imagem.
#
# ## Resumo
#
# - Um modelo Pydantic descreve o corpo do pedido; o FastAPI valida sozinho e devolve 422 quando os dados estão errados.
# - Cada rota é uma função com um decorator (`@app.get`, `@app.post`). O `TestClient` testa tudo sem abrir porta.
# - Streaming é um gerador entregando eventos `data: {json}\n\n` a uma `StreamingResponse`; com fila e thread, um agente sem `yield` também vira streaming.
# - A API do Atlas recebe a fábrica como parâmetro, e por isso dá para testá-la com um cliente falso, sem chave.
# - Tudo o que muda entre ambientes vem de variáveis de ambiente, convertidas para o tipo certo em `Settings.do_ambiente()`.
#
# **Próximo:** o Caderno 11 parte do Atlas pronto e mostra como operá-lo: estado em checkpoints, avaliação da busca e painel.
# Antes, volte ao módulo 15 do curso e use estas peças para montar o seu próprio agente.
