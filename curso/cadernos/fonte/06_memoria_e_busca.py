# %% [markdown]
# # Caderno 6 · Memória e busca
#
# Neste caderno você escreve a busca BM25 do zero e confere, número por número, que ela dá o mesmo resultado que a busca
# do Atlas nos documentos do Café Aurora. Depois usa a memória de longo prazo do Atlas numa pasta temporária, vê os fatos
# sobreviverem de uma conversa para outra e entende por que a memória fica **congelada** durante a conversa.
# Nada aqui chama a API: tudo roda sem chave e sem custo.
#
# **Como usar**
#
# - Rode uma célula com **Shift + Enter**. Rode na ordem, de cima para baixo.
# - Nos exercícios, escreva o seu código na célula do exercício, rode-a e rode a célula de teste logo abaixo.
#   O teste dá erro enquanto o exercício não estiver pronto: é de propósito.
# - Travou? A solução está na célula escondida logo depois do teste. Leia, apague e tente escrever de novo sem olhar.
#
# Corresponde ao **módulo 8** do curso.

# %% [markdown]
# ## 1. Normalizar o texto
#
# Para a busca, "Política", "política" e "politica" precisam virar a mesma palavra. As peças, todas da biblioteca padrão:
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `texto.lower()` | nada | o texto em minúsculas |
# | `unicodedata.normalize("NFKD", texto)` | a forma `"NFKD"` e um `str` | o texto com cada letra acentuada separada em letra + acento solto |
# | `texto.encode("ascii", "ignore")` | o padrão `"ascii"` e o que fazer com o resto (`"ignore"`: jogar fora) | `bytes` só com letras sem acento |
# | `dados.decode()` | nada | os `bytes` de volta como `str` |
# | `re.findall(padrao, texto)` | uma expressão regular e um texto | a lista de todos os pedaços que casam com o padrão |
#
# O padrão `r"[a-z0-9]{2,}"` quer dizer: 2 ou mais caracteres seguidos, cada um uma letra de `a` a `z` ou um dígito.

# %%
import math
import re
import unicodedata
from collections import Counter

texto = "Política de Reembolso: até 7 dias!"
passo1 = texto.lower()
passo2 = unicodedata.normalize("NFKD", passo1)
passo3 = passo2.encode("ascii", "ignore").decode()
print(passo1)
print(len(passo1), "->", len(passo2), "caracteres: cada acento virou um caractere separado")
print(passo3)
print(re.findall(r"[a-z0-9]{2,}", passo3))   # o "7" sozinho fica de fora: tem só 1 caractere

from atlas.tools.conhecimento import PARADAS   # as palavras vazias do Atlas

print(len(PARADAS), "palavras vazias, por exemplo:", sorted(PARADAS)[:8])   # sorted: em ordem alfabética

# %% [markdown]
# Falta tirar as **palavras vazias**, como "de", "para" e "que". Elas aparecem em todo texto e não dizem nada sobre o assunto.
# O Atlas guarda a lista no conjunto `PARADAS`, em `atlas/tools/conhecimento.py`, que a célula acima importou.
#
# ### Exercício 1 · normalizar
#
# Escreva `normalizar(texto)`:
#
# - **Recebe** um `str`.
# - **Devolve** uma `list[str]`: as palavras em minúsculas, sem acento, com 2 ou mais letras ou dígitos, sem as que estão em `PARADAS`.
#
# Dica: junte as quatro linhas da primeira célula de código e termine com uma *list comprehension*:
# `[p for p in palavras if p not in PARADAS]`.

# %% tags=["exercicio"]
def normalizar(texto):
    ...  # escreva aqui

# %%
# Teste: compara com a função do Atlas
from atlas.tools import conhecimento

for frase in ["Qual é a política de reembolso?", "Wi-Fi grátis por 2 horas", "Promoção: CAFÉ + pão de queijo"]:
    meu, do_atlas = normalizar(frase), conhecimento.normalizar(frase)
    assert meu == do_atlas, f"{frase!r}: veio {meu}, o Atlas devolve {do_atlas}"
    print(f"{frase!r} -> {meu}")

# %% tags=["solucao"]
def normalizar(texto: str) -> list[str]:
    """Minúsculas, sem acento, só palavras com 2+ letras ou dígitos e sem palavras vazias."""
    sem_acento = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return [p for p in re.findall(r"[a-z0-9]{2,}", sem_acento) if p not in PARADAS]

# %% [markdown]
# ## 2. Os documentos viram trechos
#
# A base do Café Aurora fica em `data/docs/`. O caderno roda dentro de `notebooks/`, então o caminho é `../data/docs`.
# A função `fatiar` do Atlas corta cada documento em trechos, um por seção `## `:
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `pasta.glob("*.md")` | um padrão de nome | os caminhos (`Path`) que casam, em qualquer ordem; por isso usamos `sorted` |
# | `fatiar(doc_id, texto)` | o nome do documento e o texto inteiro | uma `list[Trecho]`, cada um com `doc_id`, `secao`, `texto` e `termos` (um `Counter`) |
# | `Counter(itens)` | algo que dá para percorrer | um dicionário que conta quantas vezes cada item aparece |
# | `contador.most_common(n)` | quantos | os `n` itens mais frequentes, em pares `(item, contagem)` |

# %%
from pathlib import Path

from atlas.tools.conhecimento import fatiar

PASTA = Path("../data/docs")
trechos = []
for arquivo in sorted(PASTA.glob("*.md")):
    trechos += fatiar(arquivo.stem, arquivo.read_text(encoding="utf-8"))   # stem: o nome sem o ".md"

print(len(trechos), "trechos")
print(Counter(t.doc_id for t in trechos))

reembolso = next(t for t in trechos if t.secao == "Reembolso")   # next(...): o primeiro que cumpre a condição
print("\n" + reembolso.texto)
print("\n", reembolso.termos.most_common(5))

# %% [markdown]
# ## 3. Quanto vale cada palavra: o IDF
#
# Uma palavra que aparece em quase todos os trechos, como "loja", ajuda pouco a escolher um. Uma rara, como "reembolso", ajuda muito.
# O BM25 mede isso com o **IDF** de cada palavra:
#
# `idf = log(1 + (n - df + 0,5) / (df + 0,5))`
#
# em que `n` é o número de trechos e `df` é **em quantos trechos** a palavra aparece (não quantas vezes).
# Para usar as suas funções, cada trecho vira uma lista de palavras normalizadas: o título da seção mais o texto, como o Atlas faz.

# %%
documentos = [normalizar(t.secao + " " + t.texto) for t in trechos]
df = Counter(palavra for doc in documentos for palavra in set(doc))   # set(doc): cada trecho conta 1 vez por palavra

print("trechos:", len(documentos))
for palavra in ["reembolso", "cappuccino", "loja"]:
    print(f"{palavra:>10} aparece em {df[palavra]} trechos")

# %% [markdown]
# ### Exercício 2 · idf
#
# Escreva `idf(termo, documentos)`:
#
# - **Recebe** uma palavra já normalizada (`str`) e a lista de documentos (`list[list[str]]`).
# - **Devolve** o IDF (`float`), pela fórmula acima.
#
# Dica: `n = len(documentos)`; para o `df`, conte os documentos em que `termo in documento`, por exemplo com
# `sum(1 for d in documentos if termo in d)`. Depois, `math.log(...)`.

# %% tags=["exercicio"]
def idf(termo, documentos):
    ...  # escreva aqui

# %%
# Teste: o Indice do Atlas calcula o IDF de todas as palavras quando é criado
from atlas.tools.conhecimento import Indice

indice = Indice(PASTA)
for termo in ["reembolso", "cappuccino", "loja"]:
    meu, do_atlas = idf(termo, documentos), indice.idf[termo]
    assert meu is not None, "A função ainda não devolve nada (falta o return?)"
    assert abs(meu - do_atlas) < 1e-9, f"{termo}: veio {meu}, o Atlas calcula {do_atlas}"
    print(f"{termo:>10}: {meu:.2f}")
print("Certo: igual ao Atlas. A palavra rara vale mais que o dobro da comum.")

# %% tags=["solucao"]
def idf(termo: str, documentos: list[list[str]]) -> float:
    n = len(documentos)
    df = sum(1 for d in documentos if termo in d)   # em quantos documentos a palavra aparece
    return math.log(1 + (n - df + 0.5) / (df + 0.5))

# %% [markdown]
# ## 4. A nota de um trecho: BM25
#
# Para cada palavra da consulta que aparece no trecho, o BM25 soma:
#
# `idf × f × (k1 + 1) / (f + k1 × (1 - b + b × tam / tam_medio))`
#
# - `f`: quantas vezes a palavra aparece **neste** trecho. Repetir ajuda, mas cada vez menos (`k1` controla isso).
# - `tam`: o tamanho do trecho, em palavras; `tam_medio`: a média de todos. Trechos longos perdem um pouco (`b` controla isso).
# - O Atlas usa `k1 = 1.5` e `b = 0.75`, valores clássicos.
#
# ### Exercício 3 · bm25
#
# Escreva `bm25(consulta, documento, documentos, k1=1.5, b=0.75)`:
#
# - **Recebe** a consulta em texto livre (`str`), o documento que vai receber a nota (`list[str]`), todos os documentos
#   (`list[list[str]]`, para o IDF e o tamanho médio) e os dois parâmetros.
# - **Devolve** a nota (`float`). Zero se nenhuma palavra da consulta aparece no documento.
#
# Dica: normalize a consulta com a sua `normalizar`; conte as palavras do documento com `Counter(documento)`;
# `tam_medio = sum(len(d) for d in documentos) / len(documentos)`. Para cada palavra com `f > 0`, some a fórmula usando a sua `idf`.

# %% tags=["exercicio"]
def bm25(consulta, documento, documentos, k1=1.5, b=0.75):
    ...  # escreva aqui

# %%
# Teste: a mesma nota que o Atlas dá ao melhor trecho
for consulta in ["política de reembolso", "horário de domingo", "meta da loja Centro"]:
    nota_atlas, trecho_atlas = indice.buscar(consulta)[0]
    posicao = indice.trechos.index(trecho_atlas)       # o mesmo trecho na sua lista (a ordem é a mesma)
    minha = bm25(consulta, documentos[posicao], documentos)
    assert minha is not None, "A função ainda não devolve nada (falta o return?)"
    assert abs(minha - nota_atlas) < 1e-9, f"{consulta!r}: veio {minha}, o Atlas dá {nota_atlas}"
    print(f"{consulta!r}: {minha:.2f} em [{trecho_atlas.doc_id} > {trecho_atlas.secao}]")
assert bm25("reembolso", ["cafe", "leite"], documentos) == 0, "Sem palavras em comum, a nota é zero"
print("Certo: as notas batem com as do Atlas")

# %% tags=["solucao"]
def bm25(consulta: str, documento: list[str], documentos: list[list[str]],
         k1: float = 1.5, b: float = 0.75) -> float:
    contagem = Counter(documento)
    tam = len(documento)
    tam_medio = sum(len(d) for d in documentos) / len(documentos)
    nota = 0.0
    for termo in normalizar(consulta):
        f = contagem[termo]          # num Counter, palavra ausente dá 0 (sem erro)
        if f:
            nota += idf(termo, documentos) * f * (k1 + 1) / (f + k1 * (1 - b + b * tam / tam_medio))
    return nota

# %% [markdown]
# ### A sua busca contra a do Atlas
#
# Com o `bm25` pronto, buscar é dar nota a todos os trechos e ficar com os melhores.
# `sorted(..., key=lambda x: -x[0])` ordena pela nota, da maior para a menor (o sinal de menos inverte a ordem).
# Repare em dois casos: "cappuccino" põe o programa de fidelidade **acima** do cardápio, porque o trecho do cardápio é mais longo;
# e "devolução" não acha nada, porque o documento diz "reembolso". É o ponto fraco da busca por palavras.

# %%
def buscar(consulta: str, limite: int = 3) -> list[tuple[float, str]]:
    notas = [(bm25(consulta, doc, documentos), f"{t.doc_id} > {t.secao}") for t, doc in zip(trechos, documentos)]
    com_nota = [par for par in notas if par[0] > 0]
    return sorted(com_nota, key=lambda x: -x[0])[:limite]

for consulta in ["wi-fi notebook", "cappuccino", "devolução"]:
    minha = buscar(consulta)
    do_atlas = [(nota, f"{t.doc_id} > {t.secao}") for nota, t in indice.buscar(consulta)]
    print(f"{consulta!r}:")
    for nota, onde in minha:
        print(f"   {nota:.2f}  {onde}")
    if not minha:
        print("   (nada encontrado)")
    print("   mesma ordem que o Atlas:", [o for _, o in minha] == [o for _, o in do_atlas])

# %% [markdown]
# ## 5. Uma memória que sobrevive entre conversas
#
# A `MemoriaLongoPrazo` do Atlas guarda fatos num arquivo JSON. Vamos usá-la numa pasta temporária, criada por
# `tempfile.TemporaryDirectory()` e apagada no fim do caderno, para não mexer no `data/memoria.json` do projeto.
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `MemoriaLongoPrazo(arquivo)` | o caminho do JSON (`Path`) | a memória; o arquivo só é criado no primeiro fato |
# | `memoria.adicionar(fato, categoria)` | o fato e a categoria (`str`) | `"Memória salva."` ou `"Já estava na memória."` |
# | `memoria.buscar(consulta)` | o assunto (`str`) | uma lista de `Memoria` (`fato`, `categoria`, `criada_em`), com mais palavras em comum primeiro |
# | `memoria.como_bloco()` | nada | os fatos recentes, um por linha, prontos para o prompt |

# %%
import json
import tempfile

from atlas.memoria import MemoriaLongoPrazo

pasta_temporaria = tempfile.TemporaryDirectory()
arquivo = Path(pasta_temporaria.name) / "memoria.json"   # nunca imprimimos o caminho inteiro, só o nome

conversa_1 = MemoriaLongoPrazo(arquivo)
print(conversa_1.adicionar("Marina quer valores sem centavos", "preferencia"))
print(conversa_1.adicionar("Usuário prefere respostas em tópicos", "preferencia"))
print(conversa_1.adicionar("marina quer valores SEM centavos"))   # o mesmo fato, com outra caixa
print("arquivo:", arquivo.name, "| existe:", arquivo.exists())

# %% [markdown]
# Agora finja que é outro dia: um objeto **novo**, apontando para o mesmo arquivo. Nada vem da memória do Python;
# tudo vem do disco. É isso que acontece quando você fecha o Atlas e abre de novo.

# %%
conversa_2 = MemoriaLongoPrazo(arquivo)
print(conversa_2.como_bloco())
print("\nbusca:", [m.fato for m in conversa_2.buscar("como a Marina prefere os valores?")])

dados = json.loads(arquivo.read_text(encoding="utf-8"))
print("campos guardados de cada fato:", list(dados[0]))   # não imprimimos criada_em: a data muda a cada execução

# %% [markdown]
# ## 6. Por que a memória fica congelada durante a conversa
#
# O agente do Atlas não lê o arquivo de memória a cada chamada. Quando a conversa começa, `congelar_memoria()` tira uma
# "foto" com `como_bloco()`, e o prompt de sistema usa essa foto até o fim. Dois motivos:
#
# - **Cache.** O cache de prompt só vale se o começo do pedido for igual ao da chamada anterior. Uma memória que muda no meio
#   quebraria o cache de tudo o que vem depois dela, inclusive do histórico.
# - **Raciocínio preservado.** Nos modelos atuais, os blocos de raciocínio (`thinking`) das voltas anteriores só continuam
#   válidos se ferramentas, sistema e mensagens antigas não mudarem.
#
# Para ver isso acontecer, o cliente de mentira abaixo devolve respostas montadas à mão, em ordem, e guarda o `system`
# de cada chamada. Na primeira conversa, o modelo "pede" a ferramenta `lembrar`; na segunda, só cumprimenta.

# %%
from anthropic.types import Message, TextBlock, ToolUseBlock, Usage

from atlas.agente import Agente
from atlas.config import Settings
from atlas.tools import criar_registro

def resposta(*blocos, parada="end_turn") -> Message:
    """Uma resposta montada à mão, no formato do SDK, só para estudo."""
    return Message(id="msg_estudo", type="message", role="assistant", model="claude-opus-5-5",
                   content=list(blocos), stop_reason=parada, stop_sequence=None,
                   usage=Usage(input_tokens=1000, output_tokens=50))

class ClienteRoteirizado:
    """Devolve as respostas da lista, em ordem, e guarda o prompt de sistema de cada chamada."""
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.sistemas = []

    def create(self, *, on_text=None, **params):
        self.sistemas.append(params["system"])
        return self.respostas.pop(0)   # pop(0) tira e devolve o primeiro da lista

memoria = MemoriaLongoPrazo(arquivo)
cliente = ClienteRoteirizado([
    resposta(ToolUseBlock(type="tool_use", id="toolu_1", name="lembrar",
                          input={"fato": "Prefere gráficos de barras", "categoria": "preferencia"}), parada="tool_use"),
    resposta(TextBlock(type="text", text="Anotado! Vou usar gráficos de barras.")),
    resposta(TextBlock(type="text", text="Bom dia! Em que posso ajudar?")),
])
settings = Settings()
agente = Agente(cliente, criar_registro(settings, extras=memoria.ferramentas()), settings, memoria=memoria)

r = agente.executar("Lembre que prefiro gráficos de barras.")
print("resposta:", r.resposta, "| ferramentas:", r.ferramentas_usadas)
print("o fato novo já está no arquivo:", "gráficos" in memoria.como_bloco())
print("sistema idêntico nas duas chamadas desta conversa:", cliente.sistemas[0] == cliente.sistemas[1])
print("a foto desta conversa tem o fato novo:", "gráficos" in cliente.sistemas[1][1]["text"])

lido_de_novo = f"<memoria_longo_prazo>\n{memoria.como_bloco()}\n</memoria_longo_prazo>"
print("ler o arquivo de novo mudaria o sistema no meio da conversa:", lido_de_novo != cliente.sistemas[1][1]["text"])

# %% [markdown]
# O fato não se perdeu: está no arquivo, e o modelo desta conversa já sabe dele, porque o pedido de `lembrar` está no histórico.
# Ele entra no prompt de sistema na **próxima** conversa. `executar` sem histórico começa uma conversa nova e tira uma foto nova:

# %%
agente.executar("Bom dia!")
print("conversas: a 1ª fez 2 chamadas, a 2ª fez 1 ->", len(cliente.sistemas), "prompts de sistema guardados")
print("a parte fixa (com cache) nunca mudou:", cliente.sistemas[0][0] == cliente.sistemas[2][0])
print("\nfoto da conversa nova:")
print(cliente.sistemas[2][1]["text"])

pasta_temporaria.cleanup()   # fim do estudo: apaga a pasta temporária e o memoria.json de teste
print("\npasta temporária apagada:", not arquivo.exists())

# %% [markdown]
# ## Resumo
#
# - **Normalizar** (minúsculas, sem acento, sem palavras vazias) faz palavras escritas de jeitos diferentes virarem a mesma.
# - **IDF** dá mais peso às palavras raras; o **BM25** soma, para cada palavra da consulta, o IDF ajustado pela frequência
#   no trecho e pelo tamanho dele.
# - A busca por palavras não entende sinônimos: "devolução" não acha "reembolso". Em produção, combine com embeddings.
# - A memória de longo prazo é só um arquivo que o harness lê e reinsere no prompt. Ela sobrevive entre conversas,
#   mas fica **congelada** durante cada uma, para o cache e o raciocínio continuarem valendo.
#
# **Próximo caderno:** guardrails e harness, com permissões, limites e verificações de segurança.
