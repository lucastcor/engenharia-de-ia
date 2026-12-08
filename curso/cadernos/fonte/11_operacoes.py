# %% [markdown]
# # Caderno 11 · Operações: estado, busca e painel
#
# Neste caderno você opera o Atlas como um time de produção faria. Guarda uma conversa em checkpoints
# e a continua depois de um "reinício", volta no tempo para refazer um turno que falhou, mede a busca
# nos documentos, usa o cache semântico, divide usuários num teste A/B e lê um painel feito dos traces.
# Tudo roda sem chave e sem custo.
#
# **Como usar**
#
# - Rode uma célula com **Shift + Enter**, na ordem, de cima para baixo.
# - Nos exercícios, escreva o seu código na célula do exercício, rode-a e rode a célula de teste logo abaixo.
#   O teste dá erro enquanto o exercício não estiver pronto: é de propósito.
# - Travou? A solução está na célula escondida logo depois do teste. Leia, apague e tente de novo sem olhar.
#
# Corresponde aos **módulos 17 e 18** do curso.

# %% [markdown]
# ## 1. Uma conversa que sobrevive ao reinício
#
# As peças desta seção vêm de `src/atlas/checkpoints.py`:
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `Checkpoints(arquivo)` | o caminho de um banco SQLite (`Path`) | o banco de checkpoints, criado se não existir |
# | `SessaoDuravel(agente, checkpoints, conversa_id)` | um agente, o banco e o id da conversa (`str`) | uma conversa cujo histórico mora no banco |
# | `sessao.perguntar(pergunta)` | a pergunta (`str`) | o `ResultadoAgente`; grava um checkpoint quando o turno termina |
# | `checkpoints.listar(conversa_id)` | o id da conversa | a lista de checkpoints, do mais antigo ao mais novo |
#
# No lugar do modelo entra um cliente roteirizado, que devolve respostas montadas à mão com os mesmos
# tipos do SDK. A função `montar_agente` cria um agente novo a cada chamada: é o nosso "reinício".

# %%
import tempfile
from dataclasses import replace
from pathlib import Path

from anthropic.types import Message, TextBlock, ToolUseBlock, Usage
from atlas.agente import Agente
from atlas.checkpoints import Checkpoints, SessaoDuravel, linha_do_tempo, reexecutar
from atlas.config import Settings
from atlas.tools import criar_registro
from atlas.tracing import Tracer


def texto(t):
    return Message(id="msg_t", type="message", role="assistant", model="claude-opus-5-5",
                   content=[TextBlock(type="text", text=t)], stop_reason="end_turn", stop_sequence=None,
                   usage=Usage(input_tokens=1000, output_tokens=100))


def pedir(nome, **argumentos):               # **argumentos junta expressao="..." num dicionário
    return Message(id="msg_f", type="message", role="assistant", model="claude-opus-5-5",
                   content=[ToolUseBlock(type="tool_use", id="toolu_0", name=nome, input=argumentos)],
                   stop_reason="tool_use", stop_sequence=None, usage=Usage(input_tokens=1000, output_tokens=50))


class ClienteRoteirizado:
    """Faz o papel do ModelClient: devolve as respostas da lista, em ordem, sem rede."""

    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.recebido = []                   # guarda as mensagens de cada chamada, para você espiar

    def create(self, *, on_text=None, **params):
        self.recebido.append(list(params["messages"]))
        return self.respostas.pop(0)


pasta = Path(tempfile.mkdtemp())             # uma pasta temporária para o banco e os traces
settings = replace(Settings(), dir_saidas=pasta / "saidas", dir_traces=pasta / "traces",
                   arquivo_memoria=pasta / "memoria.json", fallback_recusa=False)


def montar_agente(*respostas):
    cliente = ClienteRoteirizado(respostas)
    return Agente(cliente, criar_registro(settings), settings, tracer=Tracer(settings.dir_traces)), cliente


banco = pasta / "estado.db"
agente, _ = montar_agente(texto("Anotado: vamos falar da Loja Centro."))
SessaoDuravel(agente, Checkpoints(banco), "ana/1").perguntar("Quero falar da Loja Centro.")

# "Reinício": outro agente, outro objeto Checkpoints. Só o arquivo do banco é o mesmo.
agente, cliente = montar_agente(texto("Você disse que queria falar da Loja Centro."))
resposta = SessaoDuravel(agente, Checkpoints(banco), "ana/1").perguntar("Do que eu queria falar?")

print("Resposta:", resposta.resposta)
print("O modelo recebeu", len(cliente.recebido[0]), "mensagens. A primeira:", cliente.recebido[0][0])
print("Checkpoints da conversa:", [cp.numero for cp in Checkpoints(banco).listar("ana/1")])

# %% [markdown]
# O segundo agente nunca viu a primeira pergunta, e mesmo assim o modelo a recebeu: ela veio do banco.
# Repare que a `SessaoDuravel` não guarda as mensagens em lugar nenhum. A cada pergunta ela carrega
# o último checkpoint, roda e grava o seguinte.
#
# ## 2. Voltar no tempo
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `linha_do_tempo(mensagens)` | o histórico de um checkpoint | uma lista de linhas curtas, uma por acontecimento |
# | `reexecutar(agente, checkpoints, conversa_id, numero)` | um agente e o turno a refazer | um `ResultadoAgente` novo; **não grava nada** |
# | `checkpoints.bifurcar(conversa_id, numero, nova_id)` | até que turno copiar e o id da conversa nova | quantos checkpoints copiou |
#
# No terceiro turno, o modelo vai pedir uma conta impossível.

# %%
cps = Checkpoints(banco)
agente, _ = montar_agente(pedir("calcular", expressao="10/0"), texto("Não consegui calcular."))
SessaoDuravel(agente, cps, "ana/1").perguntar("Divida 10 por 0.")

for linha in linha_do_tempo(cps.carregar("ana/1").mensagens):
    print(linha)

# %% [markdown]
# A linha `<- [ERRO]` mostra onde a execução saiu do trilho. Agora o conserto: rodar de novo o
# turno 3, partindo do estado do checkpoint 2, com um agente que responde de outro jeito.

# %%
agente_novo, cliente_novo = montar_agente(texto("Divisão por zero não existe. Quer dividir por outro número?"))
refeito = reexecutar(agente_novo, cps, "ana/1", numero=3)

print("Resposta nova:", refeito.resposta)
print("Perguntas que o modelo viu:", [m["content"] for m in cliente_novo.recebido[0] if m["role"] == "user"])
print("Checkpoints depois de reexecutar:", len(cps.listar("ana/1")), "(o histórico original não mudou)")

copiados = cps.bifurcar("ana/1", 2, "ana/1-investigacao")
print("Bifurcação:", copiados, "checkpoints copiados para uma conversa nova")

# %% [markdown]
# ### Exercício 1: a chave de uma ação
#
# Para um agente pausar e esperar uma aprovação, cada ação precisa de uma **chave**: aprovar "salvar o
# relatório de março" não pode valer para o relatório de abril. A chave é a impressão digital da
# ferramenta mais os argumentos.
#
# Escreva `chave_da_acao(ferramenta, argumentos)`:
#
# - **Recebe** o nome da ferramenta (`str`) e os argumentos (`dict`).
# - **Devolve** os 16 primeiros caracteres do SHA-256 do texto `ferramenta + "\n" + JSON dos argumentos`.
#   O JSON precisa sair com as chaves em ordem (`sort_keys=True`) e com acentos (`ensure_ascii=False`).
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `json.dumps(d, sort_keys=True, ensure_ascii=False)` | um dicionário | o texto JSON, com as chaves em ordem alfabética |
# | `texto.encode("utf-8")` | um `str` | os bytes do texto |
# | `hashlib.sha256(dados).hexdigest()` | bytes | 64 letras e números: a impressão digital |
#
# Dica: `texto[:16]` pega os 16 primeiros caracteres.

# %% tags=["exercicio"]
import hashlib
import json


def chave_da_acao(ferramenta, argumentos):
    ...  # escreva aqui

# %%
# Teste
from atlas import aprovacoes

a = chave_da_acao("salvar_relatorio", {"titulo": "Março", "conteudo": "ok"})
assert a is not None, "A função ainda não devolve nada (falta o return?)"
assert len(a) == 16, f"A chave deveria ter 16 caracteres, veio {len(a)}"
assert a == chave_da_acao("salvar_relatorio", {"conteudo": "ok", "titulo": "Março"}), "A ordem dos argumentos não pode mudar a chave"
assert a != chave_da_acao("salvar_relatorio", {"titulo": "Abril", "conteudo": "ok"}), "Argumentos diferentes, chaves diferentes"
assert a == aprovacoes.chave_da_acao("salvar_relatorio", {"titulo": "Março", "conteudo": "ok"}), "Não bate com a do Atlas"
print("Certo:", a)

# %% tags=["solucao"]
import hashlib
import json


def chave_da_acao(ferramenta, argumentos):
    texto_da_acao = ferramenta + "\n" + json.dumps(argumentos, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto_da_acao.encode("utf-8")).hexdigest()[:16]

# %% [markdown]
# ## 3. A busca acha o trecho certo?
#
# Antes de culpar o modelo por uma resposta errada, confira se a busca trouxe o trecho certo.
# O script `evals/avaliar_busca.py` faz isso sem chamar modelo nenhum:
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `montar_buscas(pasta_docs)` | a pasta dos documentos | um dicionário `{nome: função de busca}` com `bm25`, `vetorial` e `hibrida` |
# | `avaliar(busca, casos)` | uma busca e a lista de casos | a posição do trecho esperado em cada caso (1, 2, 3...) ou `None` |
#
# Cada caso tem uma `pergunta` e o trecho `esperado`, no formato `"documento > seção"`.

# %%
import sys

from atlas.config import RAIZ

sys.path.insert(0, str(RAIZ / "evals"))      # avaliar_busca.py mora em evals/, fora do pacote atlas
import avaliar_busca

casos = [json.loads(linha) for linha in (RAIZ / "evals" / "casos_busca.jsonl").read_text(encoding="utf-8").splitlines()]
buscas = avaliar_busca.montar_buscas(RAIZ / "data" / "docs")
posicoes = {nome: avaliar_busca.avaliar(busca, casos) for nome, busca in buscas.items()}

print(len(casos), "casos. Posição do trecho certo em cada um (None = não veio):")
for nome, lista in posicoes.items():
    print(f"  {nome:<9}", lista)

# %% [markdown]
# ### Exercício 2: recall@k
#
# Escreva `recall_em_k(posicoes, k)`:
#
# - **Recebe** a lista de posições (inteiros ou `None`) e `k`.
# - **Devolve** a fração dos casos em que o trecho certo ficou entre os `k` primeiros (`float`).
#   Uma lista vazia devolve `0.0`.
#
# Dica: `sum(1 for p in posicoes if ...)` conta os casos que passam numa condição. `None` não pode ser
# comparado com um número, então teste `p is not None` **antes** de `p <= k`.

# %% tags=["exercicio"]
def recall_em_k(posicoes, k):
    ...  # escreva aqui

# %%
# Teste
r = recall_em_k([1, 2, None, 4], 3)
assert r is not None, "A função ainda não devolve nada (falta o return?)"
assert r == 0.5, f"Veio {r}"
assert recall_em_k([1, 2, None, 4], 1) == 0.25 and recall_em_k([], 3) == 0.0
for nome, lista in posicoes.items():
    assert recall_em_k(lista, 3) == avaliar_busca.recall_em_k(lista, 3), f"Não bate com o do Atlas em {nome}"
    print(f"{nome:<9} recall@1 {recall_em_k(lista, 1):.0%} | recall@3 {recall_em_k(lista, 3):.0%}")

# %% tags=["solucao"]
def recall_em_k(posicoes, k):
    if not posicoes:
        return 0.0
    return sum(1 for p in posicoes if p is not None and p <= k) / len(posicoes)

# %% [markdown]
# O BM25 perde nas perguntas em que a palavra não é idêntica à do documento ("reembolsado", "alérgenos").
# A busca vetorial de estudo, que compara pedaços de palavras, acerta essas. Nenhuma das três acerta o
# caso do sinônimo ("devolução do dinheiro"): para isso é preciso um modelo de embeddings.
#
# ## 4. Cache semântico
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `ColecaoEmMemoria()` | nada | um banco vetorial de estudo, com os métodos de uma coleção do Chroma |
# | `CacheSemantico(colecao, limiar=0.92)` | a coleção e a semelhança mínima (0 a 1) | o cache |
# | `cache.guardar(pergunta, resposta, escopo="geral")` | a pergunta, a resposta e quem pode ler | nada |
# | `cache.buscar(pergunta, escopo="geral")` | uma pergunta | a resposta guardada para uma pergunta parecida, ou `None` |
#
# Veja o que o limiar decide.

# %%
from atlas.cache_semantico import CacheSemantico
from atlas.vetores import ColecaoEmMemoria, cosseno, embutir

pares = [
    ("Qual o horário de funcionamento aos domingos?", "qual horário de funcionamento no domingo"),
    ("Qual foi o faturamento de março?", "Qual foi o faturamento de maio?"),
]
for guardada, nova in pares:
    print(f"semelhança {cosseno(embutir(guardada), embutir(nova)):.2f} | {guardada!r} x {nova!r}")

for limiar in (0.75, 0.85):
    cache = CacheSemantico(ColecaoEmMemoria(), limiar=limiar)
    cache.guardar("Qual o horário de funcionamento aos domingos?", "Das 8h às 14h.")
    cache.guardar("Qual foi o faturamento de março?", "R$ 178.415,00")
    print(f"\nlimiar {limiar}:")
    print("  horário no domingo ->", cache.buscar("qual horário de funcionamento no domingo"))
    print("  faturamento de maio ->", cache.buscar("Qual foi o faturamento de maio?"))

# %% [markdown]
# Com o limiar em 0,75, quem perguntou de **maio** recebeu o faturamento de **março**: uma resposta
# errada, entregue na hora. Com 0,85, as duas perguntas são separadas. O limiar se calibra assim,
# com pares de perguntas reais, e depende do modelo de embeddings.
#
# ## 5. Teste A/B: quem recebe qual versão
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `variante(experimento, unidade, pesos)` | o nome do experimento, o id do usuário e os pesos dos grupos | o grupo do usuário (`str`), sempre o mesmo |
# | `comparar(sucessos_a, total_a, sucessos_b, total_b)` | os acertos e o total de cada grupo | um `dict` com as taxas, a diferença e o `p_valor` |

# %%
from collections import Counter

from atlas.experimentos import comparar, variante

PESOS = {"controle": 90, "candidato": 10}
print("ana:", variante("prompt_sistema", "ana", PESOS), "| de novo:", variante("prompt_sistema", "ana", PESOS))
print("10 mil usuários:", dict(Counter(variante("prompt_sistema", f"usuario-{n}", PESOS) for n in range(10_000))))
print()
print("10 respostas por grupo:   ", comparar(8, 10, 9, 10))
print("1.000 respostas por grupo:", comparar(800, 1000, 900, 1000))

# %% [markdown]
# A diferença é a mesma (dez pontos) nos dois casos. Com 10 respostas por grupo, o `p_valor` de 0,53
# diz que uma diferença assim aparece por acaso mais da metade das vezes. Com 1.000, ela é real.
#
# ### Exercício 3: a taxa de sucesso de cada grupo
#
# Depois de uma semana de experimento, você tem uma lista de pares `(usuario, deu_certo)`.
# Escreva `taxa_por_grupo(eventos, experimento, pesos)`:
#
# - **Recebe** a lista de pares, o nome do experimento e os pesos.
# - **Devolve** um `dict` do tipo `{grupo: (sucessos, total)}`. Use `variante(experimento, usuario, pesos)`
#   para saber o grupo de cada usuário.
#
# Dica: comece com `contagem = {grupo: [0, 0] for grupo in pesos}`. Para cada evento, some `deu_certo`
# na posição 0 (em contas, `True` vale 1 e `False` vale 0) e some 1 na posição 1. No fim, transforme
# cada lista numa tupla.

# %% tags=["exercicio"]
def taxa_por_grupo(eventos, experimento, pesos):
    ...  # escreva aqui

# %%
# Teste
# Usuários fictícios: os do grupo candidato acertam 9 em cada 10; os do controle, 8 em cada 10.
eventos = []
for n in range(4000):
    usuario = f"usuario-{n}"
    grupo = variante("prompt_sistema", usuario, {"controle": 50, "candidato": 50})
    eventos.append((usuario, n % 10 < (9 if grupo == "candidato" else 8)))

taxas = taxa_por_grupo(eventos, "prompt_sistema", {"controle": 50, "candidato": 50})
assert taxas is not None, "A função ainda não devolve nada (falta o return?)"
assert set(taxas) == {"controle", "candidato"}, f"Vieram os grupos {set(taxas)}"
assert sum(total for _, total in taxas.values()) == 4000, "A soma dos totais deveria ser 4000"
(sa, ta), (sb, tb) = taxas["controle"], taxas["candidato"]
assert abs(sa / ta - 0.8) < 0.02 and abs(sb / tb - 0.9) < 0.02, f"Taxas inesperadas: {sa / ta:.2f} e {sb / tb:.2f}"
resultado = comparar(sa, ta, sb, tb)
print(f"controle {sa}/{ta} | candidato {sb}/{tb}")
print("diferença:", resultado["diferenca"], "| p-valor:", resultado["p_valor"])

# %% tags=["solucao"]
def taxa_por_grupo(eventos, experimento, pesos):
    contagem = {grupo: [0, 0] for grupo in pesos}            # grupo -> [sucessos, total]
    for usuario, deu_certo in eventos:
        grupo = variante(experimento, usuario, pesos)
        contagem[grupo][0] += deu_certo                      # True soma 1, False soma 0
        contagem[grupo][1] += 1
    return {grupo: tuple(valores) for grupo, valores in contagem.items()}

# %% [markdown]
# ## 6. O painel
#
# As execuções das seções 1 e 2 gravaram traces na pasta temporária. O painel do Atlas
# (`src/atlas/painel.py`) lê esses arquivos e agrega:
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `painel.ler_registros(pasta)` | a pasta dos `.jsonl` | a lista de spans, como dicionários |
# | `painel.metricas(registros)` | os spans | um `dict` com `geral`, `por_dia`, `por_versao_prompt`, `por_ferramenta` e `mais_lentas` |
# | `painel.alertas(metricas, metas)` | as métricas e as metas | uma frase para cada meta quebrada |

# %%
from atlas import painel

m = painel.metricas(painel.ler_registros(settings.dir_traces))
geral = m["geral"]
print("Execuções:", geral["execucoes"], "| passos por tarefa:", geral["passos_medio"],
      "| custo total: US$", geral["custo_usd"])
print("Erros de ferramenta:", f"{geral['erro_ferramentas']:.0%}")
print("Ferramentas:", {nome: (f["chamadas"], f["erros"]) for nome, f in m["por_ferramenta"].items()})
print("Versões do prompt:", list(m["por_versao_prompt"]))

metas = {"p95_s": 20.0, "custo_medio_usd": 0.10, "erro_ferramentas": 0.02}
for aviso in painel.alertas(m, metas):
    print("ALERTA:", aviso)

# %% [markdown]
# O painel encontrou as quatro execuções deste caderno (três perguntas e a reexecução) e acusou a
# ferramenta `calcular`, que falhou na divisão por zero: uma chamada, um erro, 100% de falha.
# Com poucos dados, qualquer taxa parece dramática. Num sistema real, as metas valem para janelas
# com centenas de execuções.
#
# ## Resumo
#
# - **Estado fora do processo.** Com o histórico em checkpoints, a conversa sobrevive a reinícios e pode
#   continuar em qualquer servidor.
# - **Voltar no tempo.** `linha_do_tempo` mostra onde a execução falhou; `reexecutar` roda o mesmo turno,
#   do mesmo estado, com a peça consertada.
# - **Meça a busca antes do modelo.** Recall@k diz se o trecho certo chegou ao contexto, sem gastar tokens.
# - **Cache semântico pede travas.** O limiar separa "parecida" de "igual"; errar para baixo entrega respostas erradas.
# - **Diferença ou acaso.** O mesmo resultado com 10 ou com 1.000 respostas leva a conclusões opostas.
#
# **Este é o último caderno.** Volte ao módulo 18 do curso e use estas peças para operar o seu próprio agente.
