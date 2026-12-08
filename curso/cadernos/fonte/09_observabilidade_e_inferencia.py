# %% [markdown]
# # Caderno 9 · Observabilidade e inferência
#
# Neste caderno você abre spans com o tracer do Atlas, roda uma execução inteira do agente sem chave
# e lê o trace que ela grava. Depois tira desse registro os números que importam em produção:
# custo, TTFT, tokens por segundo e percentis. No fim, faz as contas do cache e da API de lotes.
# Tudo roda sem chave e sem custo.
#
# **Como usar**
#
# - Rode uma célula com **Shift + Enter**, na ordem, de cima para baixo.
# - Nos exercícios, escreva o seu código na célula do exercício, rode-a e rode a célula de teste logo abaixo.
#   O teste dá erro enquanto o exercício não estiver pronto: é de propósito.
# - Travou? A solução está na célula escondida logo depois do teste. Leia, apague e tente de novo sem olhar.
#
# Corresponde aos **módulos 12 e 13** do curso.

# %% [markdown]
# ## 1. As peças do tracer
#
# O tracer do Atlas (`src/atlas/tracing.py`) usa três bibliotecas que vêm com o Python:
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `time.perf_counter()` | nada | um número de segundos (`float`). Só a **diferença** entre duas leituras tem sentido |
# | `@contextmanager` (de `contextlib`) | uma função com um único `yield` | uma função que você usa num bloco `with` |
# | `uuid.uuid4().hex` | nada | 32 letras e números sorteados (`str`); o Atlas usa os 12 primeiros como `trace_id` |
#
# E estas são as peças do próprio Atlas:
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `Tracer(pasta=None)` | a pasta dos arquivos `.jsonl` (`Path`), ou nada para guardar só na memória | um tracer com `trace_id` e a lista `spans` |
# | `with tracer.span(tipo, nome, **atributos) as s:` | o tipo (`"execucao"`, `"llm"` ou `"ferramenta"`), o nome e atributos com nome | dentro do bloco, `s` é um `Span`; ao sair, a duração é medida e o span é guardado |
#
# Os dois asteriscos em `**atributos` juntam todos os argumentos com nome que sobrarem num dicionário:
# `tracer.span("llm", "opus", passo=1)` vira `atributos = {"passo": 1}`.

# %%
from atlas.tracing import Tracer

tracer = Tracer()               # sem pasta: os spans ficam só na lista tracer.spans
print("O trace_id sorteado tem", len(tracer.trace_id), "caracteres")
tracer.trace_id = "estudo01"    # fixamos à mão, para a saída ser sempre a mesma

with tracer.span("execucao", "agente", pergunta="Meta da Loja Jardins?"):
    with tracer.span("llm", "claude-opus-5-5", passo=1) as llm:
        llm.atributos["stop_reason"] = "tool_use"        # o span é um objeto: dá para anotar dentro do bloco
    with tracer.span("ferramenta", "consultar_vendas", entrada={"sql": "SELECT ..."}) as ferramenta:
        ferramenta.atributos["erro"] = False

for s in tracer.spans:
    print(f"{s.tipo:<10} {s.nome:<17} trace={s.trace_id}  {s.atributos}")   # :<10 alinha à esquerda em 10 casas
print("Todas as durações foram medidas:", all(s.duracao_ms >= 0 for s in tracer.spans))

# %% [markdown]
# Repare na ordem: o span `execucao` foi **aberto primeiro**, mas aparece **por último**. Cada span entra
# na lista quando o seu bloco `with` termina, e o de fora termina depois dos de dentro.
# As durações não aparecem na tela porque mudam a cada vez que você roda.
#
# E se a operação quebrar no meio? O `Tracer.span` grava o span dentro de um `finally`,
# que roda **sempre**, com ou sem erro:

# %%
try:
    with tracer.span("ferramenta", "calcular", entrada={"expressao": "1/0"}):
        1 / 0                                            # a "ferramenta" quebra aqui dentro
except ZeroDivisionError as e:
    print("O erro saiu do bloco:", type(e).__name__)

ultimo = tracer.spans[-1]                                # [-1] é o último item da lista
print("Mas o span ficou registrado:", ultimo.tipo, ultimo.nome, ultimo.atributos)

# %% [markdown]
# ### Exercício 1 · Um cronômetro com `with`
#
# Escreva `cronometro(nome, registro, relogio=time.perf_counter)`, decorada com `@contextmanager`:
#
# - **Recebe** `nome` (`str`), `registro` (uma `list` onde guardar o resultado) e `relogio`
#   (uma função sem argumentos que devolve segundos, `float`).
# - Não entrega nada ao bloco (use `yield` sozinho). Ao sair do bloco, **mesmo com erro**, acrescenta
#   ao `registro` a tupla `(nome, milissegundos)`, com os milissegundos arredondados a 1 casa.
#
# Para o teste ser exato, ele usa um relógio falso: `relogio_falso(10.0, 10.25)` devolve `10.0`
# na primeira chamada e `10.25` na segunda. Receber o relógio como parâmetro é o que permite isso.
#
# Dica: copie a forma do `Tracer.span`: leia o relógio, `try: yield`, e no `finally` leia de novo e guarde.

# %% tags=["exercicio"]
import time
from contextlib import contextmanager


@contextmanager
def cronometro(nome, registro, relogio=time.perf_counter):
    ...  # escreva aqui

# %%
# Teste
def relogio_falso(*instantes):
    """Um relógio de mentira: cada chamada devolve o próximo número da lista."""
    proximos = iter(instantes)
    return lambda: next(proximos)          # lambda: uma função curta, sem nome, numa linha

registro = []
with cronometro("buscar_documentos", registro, relogio_falso(10.0, 10.25)):
    pass                                   # o trabalho "levou" 0,25 s
try:
    with cronometro("calcular", registro, relogio_falso(3.0, 3.5)):
        raise ValueError("deu errado")
except ValueError:
    pass

assert registro == [("buscar_documentos", 250.0), ("calcular", 500.0)], f"Veio {registro!r}"
print("Certo:", registro)

# %% tags=["solucao"]
import time
from contextlib import contextmanager


@contextmanager
def cronometro(nome, registro, relogio=time.perf_counter):
    """Mede o tempo do bloco with e guarda (nome, ms) no registro, mesmo se der erro."""
    inicio = relogio()
    try:
        yield                    # aqui roda o corpo do bloco with
    finally:                     # roda sempre, com ou sem erro
        registro.append((nome, round((relogio() - inicio) * 1000, 1)))

# %% [markdown]
# ## 2. O trace de uma execução inteira, sem chave
#
# O `Agente` do Atlas não fala direto com a API: ele chama `cliente.create(...)`. Qualquer objeto com esse
# método serve. Aqui usamos um **cliente roteirizado**, que devolve respostas montadas à mão com os tipos
# do SDK, como nos testes do projeto. São respostas de estudo, mas o loop, a ferramenta de vendas e o
# tracer rodam de verdade.
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `tempfile.TemporaryDirectory()` | nada | usado com `with ... as pasta`: o caminho (`str`) de uma pasta nova, apagada ao sair do bloco |
# | `replace(settings, campo=valor)` (de `dataclasses`) | um objeto de dataclass e os campos a trocar | uma cópia com esses campos trocados |
# | `Agente(cliente, registro, settings, tracer=...)` | o cliente do modelo, as ferramentas, a configuração e o tracer | um agente pronto |
# | `agente.executar(pergunta)` | a pergunta (`str`) | um `ResultadoAgente` com `resposta`, `motivo_parada`, `passos`, `custo_usd` e `trace_id` |
# | `Path(pasta).glob("*.jsonl")` | um padrão de nome | os arquivos da pasta que combinam com o padrão |
# | `json.loads(linha)` | uma linha de texto em JSON | o dicionário que ela representa |

# %%
import json
import tempfile
from dataclasses import replace
from pathlib import Path

from anthropic.types import Message, TextBlock, ToolUseBlock, Usage
from atlas.agente import Agente
from atlas.config import Settings
from atlas.tools import criar_registro


class ClienteRoteirizado:
    """Faz o papel do ModelClient: devolve as respostas da lista, em ordem, sem rede."""

    def __init__(self, respostas):
        self.respostas = list(respostas)

    def create(self, *, on_text=None, **params):     # **params junta model, messages, tools... num dict
        return self.respostas.pop(0)                 # pop(0) tira e devolve o primeiro item


SQL = "SELECT ROUND(SUM(total), 2) FROM vendas WHERE loja = 'Loja Jardins' AND data LIKE '2026-05%'"
passo1 = Message(
    id="msg_estudo_1", type="message", role="assistant", model="claude-opus-5-5",
    content=[ToolUseBlock(type="tool_use", id="toolu_1", name="consultar_vendas", input={"sql": SQL})],
    stop_reason="tool_use", stop_sequence=None,
    usage=Usage(input_tokens=900, output_tokens=120, cache_creation_input_tokens=7000, cache_read_input_tokens=0),
)
passo2 = Message(
    id="msg_estudo_2", type="message", role="assistant", model="claude-opus-5-5",
    content=[TextBlock(type="text", text="Em maio de 2026, a Loja Jardins vendeu R$ 72.903,50 [vendas].")],
    stop_reason="end_turn", stop_sequence=None,
    usage=Usage(input_tokens=1150, output_tokens=60, cache_creation_input_tokens=0, cache_read_input_tokens=7000),
)

with tempfile.TemporaryDirectory() as pasta:
    settings = replace(Settings(), dir_saidas=Path(pasta) / "saidas", fallback_recusa=False)
    tracer = Tracer(Path(pasta) / "traces")
    agente = Agente(ClienteRoteirizado([passo1, passo2]), criar_registro(settings), settings, tracer=tracer)
    resultado = agente.executar("Quanto a Loja Jardins vendeu em maio de 2026?")
    arquivos = list((Path(pasta) / "traces").glob("*.jsonl"))
    linhas = [json.loads(l) for l in arquivos[0].read_text(encoding="utf-8").splitlines()]

print("Resposta:", resultado.resposta)
print("Motivo:", resultado.motivo_parada, "| passos:", resultado.passos, "| custo: US$", resultado.custo_usd)
print("Arquivos de trace:", len(arquivos), "| linhas:", len(linhas))
print("Todas as linhas têm o mesmo trace_id:", len({l["trace_id"] for l in linhas}) == 1)   # {...}: um conjunto
print()
ESCONDER = {"quando", "trace_id", "duracao_ms"}      # mudam a cada execução
for linha in linhas:
    print(json.dumps({k: v for k, v in linha.items() if k not in ESCONDER}, ensure_ascii=False))

# %% [markdown]
# Cada linha do arquivo é um span. Na ordem: o modelo no passo 1 (pediu `consultar_vendas`),
# a ferramenta (com a entrada e o começo da saída), o modelo no passo 2 (respondeu) e, por último,
# o span `execucao`, que envolve tudo. Com isso você reconstrói a história sem rodar nada de novo.
#
# ## 3. Quanto custou
#
# O custo de cada span `llm` sai do `usage` da resposta. O Atlas faz a conta em `llm.py`:
#
# | Função | Recebe | Devolve |
# |---|---|---|
# | `custo_usd(modelo, usage)` | o nome do modelo (`str`) e o `usage` | o custo em dólares (`float`). Modelo fora da tabela usa o preço mais caro |
# | `custo_resposta(resposta, modelo_pedido)` | a resposta inteira e o modelo que você pediu | uma tupla `(custo, modelo_real)` |
#
# A fórmula, com preços por milhão de tokens: entrada × preço de entrada + escrita de cache × preço de entrada × 1,25
# \+ leitura de cache × preço de leitura + saída × preço de saída, tudo dividido por 1.000.000.
#
# Com o fallback de recusa (módulo 14), outro modelo pode responder no lugar do pedido. Aí a lista
# `usage.iterations` traz uma entrada por tentativa, cada uma com o seu `model`, e o `usage` principal
# cobre **só a última**. A resposta abaixo foi montada para estudo com os tipos beta do SDK.

# %%
from anthropic.types.beta import (
    BetaFallbackMessageIterationUsage, BetaMessage, BetaMessageIterationUsage, BetaTextBlock, BetaUsage,
)
from atlas.llm import PRECOS, custo_resposta, custo_usd

print("Preços por milhão de tokens:", PRECOS["claude-opus-5-5"])
print(f"Passo 1: US$ {custo_usd('claude-opus-5-5', passo1.usage):.6f}  (grava 7.000 tokens no cache)")
print(f"Passo 2: US$ {custo_usd('claude-opus-5-5', passo2.usage):.6f}  (lê os 7.000 tokens do cache)")

com_fallback = BetaMessage(
    id="msg_estudo_3", type="message", role="assistant", model="claude-opus-5",   # quem escreveu de fato
    content=[BetaTextBlock(type="text", text="Resposta escrita pelo modelo de reserva.")],
    stop_reason="end_turn", stop_sequence=None,
    usage=BetaUsage(
        input_tokens=2000, output_tokens=300,          # o usage principal: só a última tentativa
        iterations=[
            BetaMessageIterationUsage(type="message", model="claude-opus-5-5", input_tokens=2000,
                                      output_tokens=40, cache_creation_input_tokens=0, cache_read_input_tokens=0),
            BetaFallbackMessageIterationUsage(type="fallback_message", model="claude-opus-5", input_tokens=2000,
                                              output_tokens=300, cache_creation_input_tokens=0, cache_read_input_tokens=0),
        ],
    ),
)
custo, modelo_real = custo_resposta(com_fallback, "claude-opus-5-5")   # a tupla vira duas variáveis
print("\nCom fallback, quem respondeu foi:", modelo_real)
print(f"Contando só o usage principal: US$ {custo_usd(com_fallback.model, com_fallback.usage):.4f}")
print(f"Somando as duas tentativas:    US$ {custo:.4f}")

# %% [markdown]
# Olhar só o `usage` principal esconderia a primeira tentativa, que também foi cobrada.
#
# ### Exercício 2 · O custo de várias chamadas
#
# Escreva `custo_total(chamadas)` **sem usar** `custo_usd`:
#
# - **Recebe** uma lista de pares `(modelo, usage)`.
# - **Devolve** a soma dos custos em dólares (`float`), usando a tabela `PRECOS` e a fórmula acima.
#
# Dica: os campos de cache podem vir como `None` (quando a resposta não usou cache).
# `usage.cache_read_input_tokens or 0` troca `None` por `0`.

# %% tags=["exercicio"]
def custo_total(chamadas):
    ...  # escreva aqui

# %%
# Teste
chamadas = [
    ("claude-opus-5-5", passo1.usage),
    ("claude-opus-5-5", passo2.usage),
    ("claude-haiku-5-5", Usage(input_tokens=400, output_tokens=20)),   # um roteador; campos de cache = None
]
total = custo_total(chamadas)
assert total is not None, "A função ainda não devolve nada (falta o return?)"
esperado = sum(custo_usd(m, u) for m, u in chamadas)
assert abs(total - esperado) < 1e-12, f"Veio {total}, esperado {esperado}"
print(f"Certo: US$ {total:.6f} nas {len(chamadas)} chamadas")

# %% tags=["solucao"]
def custo_total(chamadas) -> float:
    """Soma o custo (US$) de uma lista de pares (modelo, usage)."""
    total = 0.0
    for modelo, usage in chamadas:                 # cada item é uma tupla: desempacota em duas variáveis
        preco = PRECOS[modelo]
        entrada = usage.input_tokens * preco["entrada"]
        escrita = (usage.cache_creation_input_tokens or 0) * preco["entrada"] * 1.25   # None vira 0
        leitura = (usage.cache_read_input_tokens or 0) * preco["cache_leitura"]
        saida = usage.output_tokens * preco["saida"]
        total += (entrada + escrita + leitura + saida) / 1_000_000
    return total

# %% [markdown]
# ## 4. Latência: TTFT e tokens por segundo
#
# Com streaming, a resposta chega em pedaços. Se você anotar o instante de cada evento, as medidas do
# módulo 13 saem de conta:
#
# - **TTFT** = instante do primeiro pedaço de texto − instante do envio.
# - **Velocidade de geração** ≈ tokens de saída ÷ (instante do fim − instante do primeiro texto).
#
# Os instantes abaixo são simulados, em segundos contados do envio, para a saída ser sempre a mesma.
# Num programa de verdade, cada um viria de `time.perf_counter()`, e os tokens de saída viriam de
# `usage.output_tokens` da mensagem final.
#
# `next(e for e in lista if condicao)` devolve o **primeiro** item que satisfaz a condição.

# %%
eventos = [
    {"t": 0.00, "tipo": "envio"},
    {"t": 0.80, "tipo": "texto", "texto": "O cappuccino"},
    {"t": 0.95, "tipo": "texto", "texto": " leva mais espuma"},
    {"t": 1.40, "tipo": "texto", "texto": " e menos leite que o latte."},
    {"t": 3.80, "tipo": "texto", "texto": " (...)"},
    {"t": 3.80, "tipo": "fim", "tokens_saida": 150},
]


def ttft(eventos) -> float:
    """Segundos entre o envio e o primeiro pedaço de texto."""
    envio = next(e["t"] for e in eventos if e["tipo"] == "envio")
    primeiro = next(e["t"] for e in eventos if e["tipo"] == "texto")
    return primeiro - envio


print(f"TTFT: {ttft(eventos):.2f} s | tempo total: {eventos[-1]['t']:.2f} s")

# %% [markdown]
# ### Exercício 3 · Tokens por segundo
#
# Escreva `tokens_por_segundo(eventos)`:
#
# - **Recebe** uma lista de eventos como a de cima: dicionários com `"t"` e `"tipo"`; o evento `"fim"`
#   traz também `"tokens_saida"`.
# - **Devolve** a velocidade de geração (`float`): tokens de saída ÷ (instante do fim − instante do primeiro texto).
#
# Dica: use `next(...)` duas vezes, uma para o primeiro evento `"texto"` e outra para o evento `"fim"`.

# %% tags=["exercicio"]
def tokens_por_segundo(eventos):
    ...  # escreva aqui

# %%
# Teste
v = tokens_por_segundo(eventos)
assert v is not None, "A função ainda não devolve nada (falta o return?)"
assert abs(v - 50.0) < 1e-9, f"Veio {v}"
lento = [{"t": 0.0, "tipo": "envio"}, {"t": 2.0, "tipo": "texto"}, {"t": 6.0, "tipo": "fim", "tokens_saida": 400}]
assert abs(tokens_por_segundo(lento) - 100.0) < 1e-9, f"Veio {tokens_por_segundo(lento)}"
print(f"Certo: {v:.1f} tokens/s")
print(f"Conferindo a fórmula do módulo 13: {ttft(eventos)} + (150 - 1) / {v:.0f} = {ttft(eventos) + 149 / v:.2f} s")

# %% tags=["solucao"]
def tokens_por_segundo(eventos) -> float:
    """Velocidade de geração: tokens de saída por segundo, depois do primeiro texto."""
    primeiro = next(e["t"] for e in eventos if e["tipo"] == "texto")
    fim = next(e for e in eventos if e["tipo"] == "fim")
    return fim["tokens_saida"] / (fim["t"] - primeiro)

# %% [markdown]
# ## 5. Percentis: p50 e p95
#
# A média esconde a cauda. O p95 diz o tempo que 95% das execuções não passaram. Há vários jeitos de
# calcular um percentil; o `metricas.py` do módulo 12 usa o mais simples, o **posto mais próximo**:
# ordene os valores, calcule `posto = teto(p ÷ 100 × n)` e pegue o valor nessa posição (contando de 1).
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `sorted(valores)` | uma lista | uma lista **nova**, em ordem crescente |
# | `math.ceil(x)` | um número | o menor inteiro maior ou igual a ele (`math.ceil(2.1)` dá `3`) |
# | `statistics.mean(valores)` | uma lista de números | a média (`float`) |
# | `statistics.quantiles(valores, n=100, method="inclusive")` | os números e em quantas partes dividir | uma lista com os 99 pontos de corte; o p95 é o item `[94]` |
#
# ### Exercício 4 · O percentil na mão
#
# Escreva `percentil(valores, p)` pelo método do posto mais próximo:
#
# - **Recebe** uma lista de números e `p` (de 0 a 100).
# - **Devolve** o valor da lista que fica no posto `teto(p ÷ 100 × n)`. Se o posto der 0, use o primeiro valor.
#
# Dica: as listas do Python começam na posição 0, então o posto 1 é `ordenados[0]`.

# %% tags=["exercicio"]
import math
import statistics


def percentil(valores, p):
    ...  # escreva aqui

# %%
# Teste: latência (s) de 20 execuções simuladas
latencias = [4.1, 5.0, 3.8, 6.2, 4.4, 5.5, 4.9, 3.9, 41.0, 5.1, 4.6, 6.0, 4.2, 5.8, 4.7, 18.5, 5.3, 4.0, 6.4, 4.8]
assert percentil(latencias, 50) == 4.9, f"p50 veio {percentil(latencias, 50)}"
assert percentil(latencias, 95) == 18.5, f"p95 veio {percentil(latencias, 95)}"
assert percentil([7.0], 95) == 7.0 and percentil(latencias, 0) == 3.8, "Confira os casos de borda"
print(f"Certo: p50 = {percentil(latencias, 50)} s | p95 = {percentil(latencias, 95)} s")

cortes = statistics.quantiles(latencias, n=100, method="inclusive")
print(f"Média: {statistics.mean(latencias):.2f} s   (puxada para cima por 2 execuções lentas)")
print(f"Com statistics (interpola entre vizinhos): p50 = {cortes[49]:.2f} s | p95 = {cortes[94]:.2f} s")

# %% tags=["solucao"]
import math
import statistics


def percentil(valores, p) -> float:
    """Valor abaixo do qual ficam p% das medições (método do posto mais próximo)."""
    ordenados = sorted(valores)
    posto = math.ceil(p / 100 * len(ordenados))
    return ordenados[max(posto, 1) - 1]          # max(posto, 1): o posto nunca fica abaixo de 1

# %% [markdown]
# Os dois métodos dão números um pouco diferentes, e tudo bem: com milhares de execuções, a diferença some.
# O importante é usar **sempre o mesmo** método para comparar um dia com o outro.
#
# ## 6. As contas do módulo 13: cache e lotes
#
# Dois descontos que você aplica no seu código, sem mexer em servidor nenhum:
#
# - **Cache de prompt.** No Opus 5.5, ler do cache custa US$ 0,20 por milhão, contra US$ 4,00 da entrada normal.
#   Gravar no cache custa 1,25 vez a entrada. Um agente reenvia o mesmo começo (sistema + ferramentas) a cada passo.
# - **API de lotes.** 50% de desconto para trabalho sem pressa (resultados em até 24 horas), como as chamadas
#   do juiz nas avaliações.

# %%
opus = PRECOS["claude-opus-5-5"]
passos, prefixo = 6, 8_000                     # 6 voltas do loop, 8.000 tokens de começo fixo
sem_cache = passos * prefixo * opus["entrada"] / 1_000_000
com_cache = (prefixo * opus["entrada"] * 1.25                         # 1ª volta: grava
             + (passos - 1) * prefixo * opus["cache_leitura"]) / 1_000_000   # as outras: leem
print(f"Começo fixo em {passos} passos: sem cache US$ {sem_cache:.3f} | com cache US$ {com_cache:.3f} "
      f"| economia de {1 - com_cache / sem_cache:.0%}")      # :.0% mostra como porcentagem

julgamentos = 2_000                            # um juiz Sonnet 5.5 avaliando 2.000 respostas
uma = custo_usd("claude-sonnet-5-5", Usage(input_tokens=3_000, output_tokens=300))
print(f"{julgamentos} julgamentos: na hora US$ {julgamentos * uma:.2f} | pela API de lotes US$ {julgamentos * uma * 0.5:.2f}")

# %% [markdown]
# ## Resumo
#
# - Um span é aberto com `with tracer.span(...)` e gravado num `finally`, mesmo quando a operação quebra.
#   Todos os spans de uma execução compartilham o `trace_id`.
# - O custo vem do `usage`: quatro partes (entrada, escrita e leitura de cache, saída). Com fallback,
#   some as tentativas de `usage.iterations`.
# - TTFT e tokens por segundo saem dos instantes dos eventos de streaming.
# - Para latência e custo, olhe p50 e p95, não só a média.
# - Cache e lotes são as maiores economias que dependem só do seu código.
#
# **Próximo caderno:** o agente atrás de uma API HTTP, pronto para produção.
