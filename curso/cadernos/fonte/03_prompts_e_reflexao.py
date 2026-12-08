# %% [markdown]
# # Caderno 3 · Prompts e reflexão
#
# Neste caderno você monta prompts com dados, vê como o Atlas carrega o prompt de sistema, põe o cache no lugar
# certo do pedido, calcula quanto ele economiza e escreve um ciclo de reflexão (gerar → criticar → revisar)
# com funções de mentira. Tudo o que não chama a API roda sem chave e sem custo.
#
# **Como usar**
#
# - Rode uma célula com **Shift + Enter**. Rode na ordem, de cima para baixo.
# - A célula com o comentário `# chama o modelo` precisa da sua chave no arquivo `.env` e custa frações de centavo.
#   Sem chave, pule essa célula: nada depois dela depende do que ela cria.
# - Nos exercícios, escreva o seu código na célula do exercício, rode-a e rode a célula de teste logo abaixo.
#   O teste dá erro enquanto o exercício não estiver pronto: é de propósito.
# - Travou? A solução está na célula escondida logo depois do teste. Rodar a solução substitui a sua função.
#
# Corresponde aos **módulos 3 e 4** do curso.

# %% [markdown]
# ## 1. Um prompt é um texto montado com dados
#
# Quase todo prompt de um agente junta um texto fixo com dados que mudam: a pergunta, os documentos, os problemas
# que o crítico apontou. Três peças de Python fazem esse trabalho:
#
# | Peça | Recebe | Devolve |
# |---|---|---|
# | `f"...{variavel}..."` (f-string) | um texto com variáveis entre chaves | o texto com cada `{...}` trocado pelo valor |
# | `"\n".join(lista)` | uma lista de textos | um texto só, com o separador (aqui, a quebra de linha) entre os itens |
# | `"""..."""` (aspas triplas) | um texto em várias linhas | o mesmo texto, com as quebras de linha |
#
# As **tags XML** são só texto: `<comentarios>` e `</comentarios>` marcam onde os dados começam e terminam,
# para o modelo não confundir material de consulta com instrução.

# %%
comentarios = [
    "Café ótimo, mas a música estava alta demais.",
    "O cold brew acabou às 15h de novo.",
]
lista = "\n".join(comentarios)   # junta os itens, um por linha
prompt = f"""Resuma os comentários abaixo em 3 tópicos.

<comentarios>
{lista}
</comentarios>"""
print(prompt)

# %% [markdown]
# ### Exercício 1 · Um prompt com documentos
#
# Escreva a função `montar_prompt(tarefa, documentos)`:
#
# - **Recebe** `tarefa` (`str`) e `documentos`, um `dict` que liga o id de cada documento ao texto dele.
# - **Devolve** um `str`: cada documento dentro de `<documento id="...">`, todos dentro de `<documentos>`, uma linha
#   em branco e a tarefa dentro de `<tarefa>`. Cada tag fica sozinha na sua linha.
#
# Dica: `for nome, texto in documentos.items()` percorre os pares (chave, valor) do dicionário. Monte uma f-string
# para cada documento, guarde numa lista e junte com `"\n".join(...)`.

# %% tags=["exercicio"]
def montar_prompt(tarefa, documentos):
    ...  # escreva aqui

# %%
# Teste: rode depois de escrever a sua função
docs = {"politicas": "Reembolso em até 7 dias.", "lojas": "A Loja Praia abre às 7h."}
p = montar_prompt("Qual o prazo para pedir reembolso?", docs)
assert p is not None, "A função ainda não devolve nada (falta o return?)"
esperado = (
    "<documentos>\n"
    '<documento id="politicas">\nReembolso em até 7 dias.\n</documento>\n'
    '<documento id="lojas">\nA Loja Praia abre às 7h.\n</documento>\n'
    "</documentos>\n\n"
    "<tarefa>\nQual o prazo para pedir reembolso?\n</tarefa>"
)
assert p == esperado, f"Veio:\n{p}"
print(p)

# %% tags=["solucao"]
def montar_prompt(tarefa: str, documentos: dict[str, str]) -> str:
    """Documentos marcados com tags XML primeiro; a tarefa no fim."""
    partes = [f'<documento id="{nome}">\n{texto}\n</documento>' for nome, texto in documentos.items()]
    blocos = "\n".join(partes)
    return f"<documentos>\n{blocos}\n</documentos>\n\n<tarefa>\n{tarefa}\n</tarefa>"

# Aspas simples por fora da f-string deixam usar aspas duplas dentro dela, em id="...".

# %% [markdown]
# ## 2. Como o Atlas carrega o prompt de sistema
#
# O Atlas não escreve prompts no meio do código Python. Eles ficam em arquivos `.md` dentro de `atlas/prompts/`,
# com um comentário de versão na primeira linha, como `<!-- versao: 1.3 -->`. O módulo `atlas.prompts` tem duas funções:
#
# | Função | Recebe | Devolve |
# |---|---|---|
# | `prompts.carregar(nome)` | o nome do arquivo sem `.md`, como `"sistema"` | o texto do prompt, **sem** o comentário de versão |
# | `prompts.versao(nome)` | o mesmo nome | o número da versão, como `"1.3"`, ou `"?"` |
#
# Por dentro, as duas usam três bibliotecas que vêm com o Python. `importlib.resources` acha o arquivo dentro do
# pacote. `functools.cache` guarda o resultado: cada arquivo é lido uma vez só. E `re`, de expressões regulares,
# acha a versão e apaga o comentário:
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `re.search(padrao, texto)` | um padrão e um texto | um `Match` com o primeiro trecho que bate, ou `None` |
# | `achou.group(1)` | o número do grupo (cada par de parênteses do padrão) | o texto daquele grupo |
# | `re.sub(padrao, troca, texto, count=1, flags=re.S)` | o padrão, a troca, o texto e as opções | um texto novo, com a troca feita |
# | `re.findall(padrao, texto)` | um padrão e um texto | a lista de tudo o que bateu |

# %%
import re

from atlas import prompts

sistema = prompts.carregar("sistema")
print("versão:", prompts.versao("sistema"), "| caracteres:", len(sistema))
print("primeira linha:", sistema.splitlines()[0])   # splitlines() devolve a lista de linhas
print("seções:", re.findall(r"^<(\w+)>", sistema, flags=re.M))   # re.M: o ^ vale no começo de cada linha

# %%
# O mesmo trabalho, feito à mão, num texto pequeno
bruto = "<!-- versao: 1.4 | nova regra -->\nVocê é o Atlas.\n"
achou = re.search(r"versao:\s*([\d.]+)", bruto)    # \s* = espaços; [\d.]+ = dígitos e pontos; ( ) = o grupo 1
print("versão:", achou.group(1))
print("texto:", repr(re.sub(r"^<!--.*?-->\s*", "", bruto, count=1, flags=re.S).strip()))   # repr mostra as aspas

# O @cache: a segunda chamada não lê o arquivo de novo e devolve o MESMO objeto
de_novo = prompts.carregar("sistema")
print(prompts.carregar.cache_info())               # hits = acertos no cache; misses = leituras de verdade
print("mesmo objeto:", de_novo is sistema)         # is: é literalmente o mesmo objeto na memória

# %% [markdown]
# ## 3. Onde vai o `cache_control`
#
# A API monta o prompt sempre na mesma ordem: **ferramentas → sistema → mensagens**. O cache vale para o maior
# começo (prefixo) que for idêntico, byte a byte, ao de uma chamada recente. O Atlas marca o cache em dois lugares:
#
# | Onde | Como | Para quê |
# |---|---|---|
# | no bloco de sistema | `"cache_control": {"type": "ephemeral"}` dentro do bloco | guardar ferramentas e sistema |
# | no nível da chamada | o parâmetro `cache_control={"type": "ephemeral"}` | guardar o histórico, que cresce a cada volta |
#
# Vamos montar o pedido do jeito que `Agente._chamar_modelo` monta, mas sem enviar. As ferramentas vêm do registro
# do Atlas (`criar_registro`), sempre em ordem alfabética. Para caber na tela, a função `resumir` corta os textos longos.

# %%
import json

from atlas.config import Settings
from atlas.tools import criar_registro

registro = criar_registro(Settings())    # Settings() usa os valores padrão; não lê o .env

# {**f, ...}: copia o dicionário f e acrescenta uma chave, sem mudar o original
ferramentas = [{**f, "eager_input_streaming": True} for f in registro.schemas()]
pedido = {
    "model": "claude-opus-5-5",
    "max_tokens": 2000,
    "tools": ferramentas,
    "system": [{"type": "text", "text": sistema, "cache_control": {"type": "ephemeral"}}],
    "messages": [{"role": "user", "content": "Qual loja faturou mais em março de 2026?"}],
    "cache_control": {"type": "ephemeral"},
}


def resumir(valor, limite=50):
    """Corta textos longos; percorre dicionários e listas (a função chama a si mesma)."""
    if isinstance(valor, dict):
        return {k: resumir(v, limite) for k, v in valor.items()}
    if isinstance(valor, list):
        return [resumir(v, limite) for v in valor]
    if isinstance(valor, str) and len(valor) > limite:
        return valor[:limite] + f"... ({len(valor)} caracteres)"
    return valor


vista = {**pedido, "tools": [f["name"] for f in ferramentas]}   # só os nomes das ferramentas
print(json.dumps(resumir(vista), indent=2, ensure_ascii=False))

# %% [markdown]
# ### O que quebra o cache
#
# O começo do pedido que o cache compara é o texto das ferramentas e do sistema. A função `prefixo` transforma
# esse começo em texto com `json.dumps` para comparar dois pedidos. Veja três casos: a conversa crescendo
# (o começo continua igual), um relógio no prompt de sistema e as ferramentas em outra ordem.

# %%
def prefixo(p: dict) -> str:
    """O começo do pedido, como texto: ferramentas e sistema."""
    return json.dumps([p["tools"], p["system"]], ensure_ascii=False)


def com_sistema(texto: str) -> dict:
    """O mesmo pedido, com outro texto de sistema."""
    return {**pedido, "system": [{"type": "text", "text": texto, "cache_control": {"type": "ephemeral"}}]}


conversa_maior = {**pedido, "messages": pedido["messages"] + [
    {"role": "assistant", "content": "A Loja Jardins."},
    {"role": "user", "content": "E em fevereiro?"},
]}
relogio_1 = com_sistema("Agora são 14:32:05.\n" + sistema)
relogio_2 = com_sistema("Agora são 14:32:06.\n" + sistema)
outra_ordem = {**pedido, "tools": list(reversed(ferramentas))}

print("conversa maior, mesmo começo? ", prefixo(conversa_maior) == prefixo(pedido))
print("relógio no sistema, começo igual?", prefixo(relogio_1) == prefixo(relogio_2))
print("ferramentas em outra ordem?    ", prefixo(outra_ordem) == prefixo(pedido))

# %% tags=["requer-chave"]
# chama o modelo (duas vezes): a segunda chamada deve ler o começo do pedido do cache
import anthropic
from dotenv import load_dotenv

load_dotenv()
cliente = anthropic.Anthropic()
for i in (1, 2):
    r = cliente.messages.create(**pedido)   # **pedido: cada chave do dicionário vira um parâmetro com nome
    u = r.usage
    print(f"chamada {i}: gravados={u.cache_creation_input_tokens} lidos={u.cache_read_input_tokens} normais={u.input_tokens}")

# %% [markdown]
# ## 4. Quanto o cache economiza
#
# A resposta da API conta os tokens de entrada em três partes, no objeto `usage`:
#
# | Campo | O que conta | Preço no Opus 5.5 (US$ por milhão) |
# |---|---|---|
# | `input_tokens` | o que veio depois do último ponto de cache | 4,00 (preço cheio) |
# | `cache_creation_input_tokens` | o que foi gravado no cache nesta chamada | 5,00 (1,25 × a entrada) |
# | `cache_read_input_tokens` | o que foi lido do cache | 0,20 (0,05 × a entrada) |
#
# O Atlas guarda os preços em `PRECOS` e faz a conta em `custo_usd(modelo, usage)`, que **recebe** o nome do modelo
# e o `usage` e **devolve** o custo em dólares. Vamos simular 10 voltas de um agente com um começo de 3.200 tokens,
# montando cada `usage` à mão com a classe `Usage` do SDK. Para isolar o efeito do cache, as outras contagens ficam em zero.

# %%
from anthropic.types import Usage

from atlas.llm import PRECOS, custo_usd

opus = PRECOS["claude-opus-5-5"]
print("Opus 5.5:", opus)
print(f"leitura do cache = {opus['cache_leitura'] / opus['entrada']:.2f} × o preço de entrada")

PREFIXO, VOLTAS = 3200, 10
sem_cache = [Usage(input_tokens=PREFIXO, output_tokens=0) for _ in range(VOLTAS)]
com_cache = [Usage(input_tokens=0, cache_creation_input_tokens=PREFIXO, output_tokens=0)]   # 1ª volta: grava
com_cache += [Usage(input_tokens=0, cache_read_input_tokens=PREFIXO, output_tokens=0) for _ in range(VOLTAS - 1)]

total_sem = sum(custo_usd("claude-opus-5-5", u) for u in sem_cache)
total_com = sum(custo_usd("claude-opus-5-5", u) for u in com_cache)
print(f"sem cache: US$ {total_sem:.4f}")
print(f"com cache: US$ {total_com:.4f}  (economia de {1 - total_com / total_sem:.0%})")   # :.0% = porcentagem

# %% [markdown]
# ### Exercício 2 · A conta do cache na mão
#
# Escreva `custo_com_cache(prefixo, voltas, preco_entrada, preco_leitura)`:
#
# - **Recebe** o tamanho do começo repetido, em tokens (`int`), o número de voltas (`int`) e os preços por milhão
#   de tokens de entrada e de leitura do cache (`float`).
# - **Devolve** o custo em dólares (`float`): a primeira volta **grava** no cache (1,25 × o preço de entrada) e as
#   outras **leem** (preço de leitura).
#
# Dica: calcule a gravação e as leituras separadamente, some e divida por `1_000_000` (o `_` só facilita a leitura).

# %% tags=["exercicio"]
def custo_com_cache(prefixo, voltas, preco_entrada, preco_leitura):
    ...  # escreva aqui

# %%
# Teste: a sua conta deve bater com a do Atlas, modelo por modelo
for modelo in ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"]:
    preco = PRECOS[modelo]
    sua = custo_com_cache(PREFIXO, VOLTAS, preco["entrada"], preco["cache_leitura"])
    assert sua is not None, "A função ainda não devolve nada (falta o return?)"
    do_atlas = sum(custo_usd(modelo, u) for u in com_cache)
    assert abs(sua - do_atlas) < 1e-12, f"{modelo}: veio {sua}, o Atlas calcula {do_atlas}"
    sem = VOLTAS * PREFIXO * preco["entrada"] / 1_000_000
    print(f"{modelo:18} sem cache: US$ {sem:.5f} | com cache: US$ {sua:.5f}")   # :18 ocupa 18 colunas

# %% tags=["solucao"]
def custo_com_cache(prefixo: int, voltas: int, preco_entrada: float, preco_leitura: float) -> float:
    """Custo do começo repetido em todas as voltas: grava uma vez, lê nas outras."""
    gravacao = prefixo * preco_entrada * 1.25            # 1ª volta: grava no cache (5 minutos)
    leituras = (voltas - 1) * prefixo * preco_leitura    # as outras voltas: leem do cache
    return (gravacao + leituras) / 1_000_000

# %% [markdown]
# ## 5. Reflexão: gerar, criticar, revisar
#
# No módulo 4, o crítico do Atlas devolve uma `Revisao`, uma classe Pydantic com dois campos:
#
# | Campo | Tipo | O que é |
# |---|---|---|
# | `aprovado` | `bool` | a decisão que o **código** usa para parar ou revisar |
# | `problemas` | `list[str]` | o que corrigir; vazia quando aprovado |
#
# Para estudar o ciclo sem gastar tokens, troque os dois modelos por funções de mentira, **determinísticas**:
# o "gerador" devolve versões prontas, em ordem, e o "crítico" confere regras em código, como no módulo 4.
# Checagens em código são grátis e nunca erram; o crítico de verdade fica com o que exige julgamento.

# %%
from atlas.workflows import Revisao


def criticar_em_codigo(texto: str) -> Revisao:
    """Um crítico de mentira: duas regras do crítico do Atlas, conferidas em código."""
    problemas = []
    palavras = len(texto.split())                 # split() corta nos espaços; len() conta as palavras
    if palavras > 25:
        problemas.append(f"Tem {palavras} palavras; o limite é 25.")
    if re.search(r"R\$ ?\d", texto) and "[" not in texto:
        problemas.append("Há valor em R$ sem fonte entre colchetes.")
    return Revisao(aprovado=not problemas, problemas=problemas)   # lista vazia conta como False


print(criticar_em_codigo("A Jardins faturou R$ 72.952,50 em março."))
print(criticar_em_codigo("A Jardins faturou R$ 72.952,50 em março [vendas]."))

# %% [markdown]
# ### Exercício 3 · O ciclo de reflexão
#
# Escreva `ciclo_de_reflexao(gerar, criticar, max_rodadas=2)`, o mesmo laço do `refinar_relatorio` do Atlas,
# recebendo as duas etapas como funções:
#
# - **Recebe** `gerar`, uma função que recebe a lista de problemas a corrigir (vazia na primeira vez) e devolve
#   um texto; `criticar`, uma função que recebe um texto e devolve uma `Revisao`; e `max_rodadas` (`int`), o número
#   máximo de revisões.
# - **Devolve** uma tupla `(texto_final, historico)`: o último texto e a lista de `Revisao`, uma por crítica.
# - Para quando o crítico aprova ou quando acabam as revisões. Toda versão passa pelo crítico, inclusive a última.
#
# Dica: gere a primeira versão antes do laço, com `gerar([])`. Dentro de `for rodada in range(max_rodadas + 1):`,
# critique e guarde no histórico. Saia com `break` se aprovou ou se `rodada == max_rodadas`; se não, chame
# `gerar(critica.problemas)`.

# %% tags=["exercicio"]
def ciclo_de_reflexao(gerar, criticar, max_rodadas=2):
    ...  # escreva aqui

# %%
# Teste: três situações, com geradores de mentira
def gerador(*versoes):
    """Devolve uma função que entrega as versões em ordem, e a lista dos problemas que ela recebeu."""
    fila, pedidos = list(versoes), []           # *versoes junta todos os argumentos numa tupla

    def gerar(problemas):
        pedidos.append(list(problemas))
        return fila.pop(0)                      # pop(0) tira e devolve o primeiro item
    return gerar, pedidos


# a) Reprova a 1ª versão e aprova a 2ª
gerar, pedidos = gerador("A Jardins faturou R$ 72.952,50.", "A Jardins faturou R$ 72.952,50 [vendas].")
resultado = ciclo_de_reflexao(gerar, criticar_em_codigo)
assert resultado is not None, "A função ainda não devolve nada (falta o return?)"
final, historico = resultado
assert final == "A Jardins faturou R$ 72.952,50 [vendas].", f"Veio {final!r}"
assert [h.aprovado for h in historico] == [False, True], f"Veio {[h.aprovado for h in historico]}"
assert pedidos == [[], ["Há valor em R$ sem fonte entre colchetes."]], f"gerar recebeu {pedidos}"

# b) Aprova de primeira: nenhuma revisão
gerar, pedidos = gerador("Vendas estáveis em março [vendas].")
final, historico = ciclo_de_reflexao(gerar, criticar_em_codigo)
assert len(historico) == 1 and len(pedidos) == 1, "Aprovado de primeira não deveria revisar"

# c) Nunca aprova: para no limite de revisões, mas critica a última versão também
gerar, pedidos = gerador("R$ 1.", "R$ 2.", "R$ 3.", "R$ 4.")
final, historico = ciclo_de_reflexao(gerar, criticar_em_codigo, max_rodadas=2)
assert len(pedidos) == 3, f"Com max_rodadas=2, esperava 3 versões (a primeira e 2 revisões); vieram {len(pedidos)}"
assert len(historico) == 3, f"Cada versão passa pelo crítico: esperava 3 críticas; vieram {len(historico)}"
print("Certo! Críticas em cada caso: 2, 1 e 3.")
print("Texto final do caso c:", repr(final), "| versões geradas:", len(pedidos))

# %% tags=["solucao"]
def ciclo_de_reflexao(gerar, criticar, max_rodadas: int = 2) -> tuple[str, list[Revisao]]:
    """Gera, critica e revisa até aprovar ou até o limite de rodadas."""
    texto = gerar([])                       # primeira versão: nada a corrigir
    historico = []
    for rodada in range(max_rodadas + 1):   # uma crítica a mais que revisões
        critica = criticar(texto)
        historico.append(critica)
        if critica.aprovado or rodada == max_rodadas:
            break
        texto = gerar(critica.problemas)    # revisa só o que foi apontado
    return texto, historico

# %% [markdown]
# Repare no caso c: o texto final é a **terceira** versão, e a última crítica do histórico fala dela. Assim quem
# chama sabe se o que recebeu foi aprovado: basta olhar `historico[-1].aprovado`. O `refinar_relatorio` do Atlas
# faz igual.
#
# ## 6. O `refinar_relatorio` de verdade, com um cliente falso
#
# A função do Atlas faz o mesmo ciclo, mas fala com o modelo por um **cliente**: `cliente.parse(...)` para o
# crítico (saída estruturada; a `Revisao` vem em `.parsed_output`) e `cliente.create(...)` para a revisão
# (devolve um `Message`). Um cliente falso, com respostas prontas, mostra tudo o que a função manda, sem gastar nada.
#
# | Função | Recebe | Devolve |
# |---|---|---|
# | `refinar_relatorio(cliente, settings, pergunta, rascunho, max_rodadas=2)` | o cliente, a configuração, o pedido e o rascunho | `(texto_final, historico)` |
#
# Abaixo, a resposta do revisor é **montada à mão para estudo**, com as classes do SDK (`Message`, `TextBlock`, `Usage`).

# %%
from anthropic.types import Message, TextBlock

from atlas.tracing import Tracer
from atlas.workflows import refinar_relatorio


class Parseado:
    """O que o parse devolve: a resposta validada em parsed_output e a contagem de tokens."""

    def __init__(self, saida):
        self.parsed_output = saida
        self.usage = Usage(input_tokens=500, output_tokens=60)


class ClienteDeEstudo:
    """Devolve respostas prontas, na ordem, e anota cada chamada (como o ClienteFalso dos testes)."""

    def __init__(self, criticas, revisoes):
        self.criticas, self.revisoes, self.chamadas = list(criticas), list(revisoes), []

    def parse(self, **params):                  # **params: todos os parâmetros com nome, num dicionário
        self.chamadas.append(("parse", params))
        return Parseado(self.criticas.pop(0))

    def create(self, **params):
        self.chamadas.append(("create", params))
        return Message(id="msg_estudo", type="message", role="assistant", model=params["model"],
                       content=[TextBlock(type="text", text=self.revisoes.pop(0))],
                       stop_reason="end_turn", stop_sequence=None,
                       usage=Usage(input_tokens=900, output_tokens=120))


cliente = ClienteDeEstudo(
    criticas=[Revisao(aprovado=False, problemas=["O valor de março está sem fonte."]), Revisao(aprovado=True)],
    revisoes=["Março: a Jardins faturou R$ 72.952,50 [vendas]."],
)
tracer = Tracer()   # sem pasta: guarda os spans só na memória
final, historico = refinar_relatorio(cliente, Settings(), "Quem faturou mais em março?",
                                     "Março: a Jardins faturou R$ 72.952,50.", tracer=tracer)
print("final:", final)
print("histórico:", [h.aprovado for h in historico])
print("spans (nome, custo em US$):", [(s.nome, s.atributos.get("custo_usd")) for s in tracer.spans])
for tipo, params in cliente.chamadas:
    print(f"\n[{tipo}] modelo={params['model']}\n{params['messages'][0]['content']}")

# %% [markdown]
# Repare em três coisas. O crítico usa `modelo_juiz` (Sonnet) e a revisão usa `modelo` (Opus): com as mesmas
# respostas montadas, cada crítica custa US$ 0,0016 e a revisão, US$ 0,006. Pergunta e rascunho vão dentro de
# tags XML. E a revisão recebe a ordem de corrigir **só** os problemas listados.
#
# ## Resumo
#
# - Um prompt é texto montado com dados: f-strings, `"\n".join` e tags XML para separar instrução de material.
# - O Atlas guarda os prompts em arquivos versionados e os lê com `prompts.carregar`, uma vez só (`@cache`).
# - O `cache_control` vai no fim do bloco de sistema e no nível da chamada. Qualquer byte diferente no começo
#   do pedido, como um relógio, quebra o cache.
# - No Opus 5.5, ler do cache custa 0,05 × a entrada: 10 voltas com o mesmo começo ficam cerca de 83% mais baratas.
# - O ciclo de reflexão é um laço com limite de rodadas; com funções de mentira, dá para testar a lógica sem gastar nada.
#
# **Próximo caderno:** ferramentas, do esquema Pydantic ao registro que nunca deixa uma exceção escapar.
