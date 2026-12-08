---
id: m15
titulo: Projeto final: o Atlas de ponta a ponta
curto: Projeto final
linha: producao
resumo: Uma visita guiada ao Atlas completo, na ordem em que você o construiria do zero, com testes, avaliações, ideias para ampliar e um checklist de produção.
objetivos:
- Navegar pela estrutura de pastas e entender o papel de cada arquivo
- Explicar como a fábrica liga configuração, modelo, ferramentas, memória e traces
- Reconstruir o projeto em camadas, testando cada uma antes de seguir
- Testar o agente sem rede com um cliente falso e medir qualidade com evals
- Planejar extensões e conferir um checklist antes de ir para produção
---

@@ licao visao-geral | Visão geral e estrutura de pastas | 12 min

Ao longo do curso você construiu o Atlas peça por peça: primeiro uma chamada ao modelo, depois ferramentas, o loop, memória, avaliações, a API. Agora é hora de ver o todo. Entender como as peças se encaixam é o que permite criar o **seu** agente do zero, para outro problema, sem copiar o Atlas linha por linha.

## O mapa do projeto

:::tree
projeto-atlas/
  pyproject.toml          # dependências e o comando atlas
  Makefile                # atalhos: instalar, testar, api, avaliar, docker
  Dockerfile              # receita da imagem
  .dockerignore           # o que fica fora da imagem
  .env.example            # modelo do .env (o .env real nunca vai para o git)
  AGENTS.md               # regras para agentes de código que mexem no projeto
  .github/workflows/
    evals.yml             # CI: testes e avaliações
  README.md
  data/
    docs/                 # 5 documentos internos do Café Aurora
    vendas.csv            # vendas de janeiro a junho de 2026
  src/atlas/
    config.py             # Settings: modelos, limites e pastas
    llm.py                # ModelClient: a porta única para o modelo
    tools/
      base.py             # Ferramenta e RegistroDeFerramentas
      conhecimento.py     # busca BM25 nos documentos
      vendas.py           # SQL somente leitura nas vendas
      utilidades.py       # calcular, data_de_hoje, salvar_relatorio
      __init__.py         # criar_registro junta todas
    prompts/              # sistema, roteador, planejador e critico, com versão
    agente.py             # o loop do agente
    guardrails.py         # aprovação, conteúdo não confiável e orçamento
    memoria.py            # memória de longo prazo: lembrar e recordar
    contexto.py           # Sessao e compactação do histórico
    tracing.py            # traces em JSONL com tokens e custo
    workflows.py          # roteamento e reflexão
    equipe.py             # orquestrador com subagentes
    fabrica.py            # criar_atlas liga todas as peças
    llm_aberto.py         # modo gratuito: o mesmo SDK com um modelo aberto (módulo 0)
    cli.py                # interface de terminal
    api.py                # API HTTP com streaming
    servidor_mcp.py       # ferramentas expostas como servidor MCP
    vetores.py            # busca vetorial de estudo (módulo 17)
    ingestao.py           # pipeline que mantém o índice em dia (módulo 17)
    cache_semantico.py    # respostas guardadas para perguntas parecidas (módulo 17)
    gateway.py            # gateway de LLM: chaves, cotas, fallback e custo (módulo 17)
    experimentos.py       # feature flags e teste A/B (módulo 17)
    filtros.py            # guardrails de entrada e de saída (módulo 17)
    checkpoints.py        # estado das conversas em SQLite, com volta no tempo (módulo 18)
    aprovacoes.py         # aprovação humana assíncrona (módulo 18)
    painel.py             # painel de métricas a partir dos traces (módulo 18)
    versao.py             # manifesto de versão do sistema (módulo 18)
  tests/                  # testes offline com o ClienteFalso
  evals/
    casos.jsonl           # 12 casos de avaliação
    avaliadores.py        # checagens, LLM-juiz, pass@k e pass^k
    rodar_avaliacoes.py   # roda os casos contra o modelo real
    casos_busca.jsonl     # 16 casos de avaliação da busca (módulo 17)
    avaliar_busca.py      # recall@k e MRR, offline e sem custo (módulo 17)
  exemplos/               # 01 a 12: scripts curtos dos módulos
  notebooks/              # 11 cadernos Jupyter do Laboratório
  mlops/                  # mini-projeto de MLOps, com dependências próprias (módulo 16)
:::

Os arquivos marcados com os módulos 16 a 18 pertencem à Linha Laranja, que vem **depois** deste módulo. Eles usam o núcleo do Atlas e não mudam nada do que você vai percorrer aqui: pode ignorá-los por enquanto.

Explore os arquivos de verdade aqui. Clique em qualquer um para ver o código completo:

::widget projeto

## Camadas: de baixo para cima

O código do Atlas está organizado em camadas. Cada camada só conhece as que estão **abaixo** dela.

:::flow
Configuração | config.py: modelos, limites e pastas vêm do ambiente
Modelo | llm.py: o único lugar que fala com a API
Ferramentas | tools/: funções Python com schema validado
Núcleo | agente.py, memoria.py, contexto.py, tracing.py
Padrões | workflows.py e equipe.py usam o núcleo
Interfaces | cli.py, api.py e servidor_mcp.py: as portas de entrada
Qualidade | tests/ e evals/ verificam tudo isso
:::

Por que essa regra importa? Porque ela permite trocar uma camada sem mexer nas outras. As ferramentas não sabem que existe uma API. O agente não sabe se está num terminal ou num servidor. Se amanhã você quiser uma interface no WhatsApp, escreve só uma camada nova em cima, e o resto continua igual.

## A fábrica que liga os fios

Todas as peças se encontram em um único lugar, a função `criar_atlas`:

::arquivo src/atlas/fabrica.py#criar_atlas

:::funcao def criar_atlas(settings: Settings | None = None, *, cliente: Cliente | None = None, aprovador: Aprovador | None = None, ao_evento: Callable[[Evento], None] | None = None, tracer: Tracer | None = None) -> Agente
Para que serve: Monta um `Agente` completo, ligando configuração, memória, ferramentas, cliente do modelo e traces. É a única função que "conhece" todas as peças.
Recebe: todos os parâmetros são opcionais.
- `settings`: a configuração. Sem ela, lê do ambiente com `Settings.do_ambiente()`.
- `cliente`: quem fala com o modelo. Sem ele, cria o `ModelClient` real. Qualquer objeto com `create` e `parse` serve.
- `aprovador`: quem aprova ações perigosas. Sem ele, o `Agente` usa `NegarSempre()`.
- `ao_evento`: uma função chamada a cada `Evento` (texto, ferramenta, resultado, aviso).
- `tracer`: onde gravar os spans. Sem ele, cria um `Tracer` que grava na pasta `settings.dir_traces`.
Devolve: um `Agente` pronto para `agente.executar(pergunta)`.
Efeitos: lê os documentos e o CSV de vendas para montar as ferramentas, mas não grava nada. A memória e os traces só gravam arquivos quando o agente roda.
Cuidado: o `*` na lista de parâmetros obriga a passar os de depois **pelo nome**: `criar_atlas(settings, cliente=falso)` funciona, `criar_atlas(settings, falso)` dá erro. Assim ninguém troca o cliente pelo aprovador sem perceber.
Exemplo:
```python
agente = criar_atlas()                                      # tudo real, lido do ambiente
agente = criar_atlas(settings, cliente=ClienteFalso([...]))  # testes, sem rede
```
:::

O padrão `x or Valor()` aparece três vezes: se `x` for `None`, vale o que está depois do `or`. É o jeito curto de dizer "use o que me deram; se não deram nada, crie o padrão".

Siga o caminho dos dados:

1. **`Settings.do_ambiente()`** lê o `.env` e as variáveis `ATLAS_*`.
2. **`MemoriaLongoPrazo`** abre o arquivo de memória.
3. **`criar_registro`** monta as ferramentas de documentos, vendas e utilidades, e acrescenta as ferramentas da memória (`lembrar` e `recordar`).
4. **`ModelClient`** é criado, a não ser que alguém tenha passado outro cliente.
5. **`Tracer`** prepara a pasta de traces.
6. **`Agente`** recebe tudo isso pronto.

Esse estilo se chama [[injeção de dependências]]: o agente não cria o próprio cliente nem escolhe o próprio aprovador. Ele recebe as peças de fora.

:::analogia
É como montar um computador. A placa-mãe não fabrica a memória nem o disco: ela tem encaixes padronizados, e você escolhe as peças. No Atlas, os encaixes são os protocolos `Cliente` e `Aprovador`. Qualquer peça que respeite o formato encaixa: o cliente real ou um [[cliente falso]], o aprovador do terminal ou o `NegarSempre` da API.
:::

Por isso cada interface chama a mesma fábrica com peças diferentes:

| Quem chama | Cliente | Aprovador | Eventos |
|---|---|---|---|
| CLI | real | `AprovadorTerminal`, que pergunta s/n | imprime no terminal |
| API | real | `NegarSempre` | vão para a fila do streaming |
| Evals | real | padrão (nega) | nenhum |
| Testes | `ClienteFalso` | o que o teste precisar | o que o teste precisar |

:::exercicio Monte o Atlas com um cliente seu
Escreva uma classe `ClienteEco`, que responde repetindo a pergunta, e entregue-a à fábrica no lugar do cliente real.

- `ClienteEco` tem o método `create(self, *, on_text=None, **params)`. Ele **recebe** os mesmos parâmetros que o Atlas manda ao modelo (`model`, `messages`, `tools`...) e **devolve** um `Message` com um único bloco de texto: `"Você disse: "` seguido do conteúdo da última mensagem de `params["messages"]`. Se `on_text` vier, chame `on_text(texto)` antes de devolver.
- Depois, monte o agente com `criar_atlas(settings, cliente=ClienteEco())` e rode `agente.executar("oi, Atlas")`.

Use `settings` com as pastas de gravação numa pasta temporária, para o teste não sujar o projeto. Para conferir: `r.resposta` deve ser `"Você disse: oi, Atlas"`, `r.motivo_parada` deve ser `"fim"` e `r.passos`, `1`.
??? Dica 1: o Message
`Message`, `TextBlock` e `Usage` vêm de `anthropic.types`. Siga o formato da função `texto` de `tests/conftest.py`: `Message(id=..., type="message", role="assistant", model="claude-opus-5-5", content=[TextBlock(type="text", text=...)], stop_reason="end_turn", stop_sequence=None, usage=Usage(input_tokens=10, output_tokens=5))`.
??? Dica 2: as pastas temporárias
`with tempfile.TemporaryDirectory() as pasta:` cria uma pasta que some no fim do bloco. Dentro dele, `replace(Settings(), dir_saidas=Path(pasta) / "saidas", dir_traces=Path(pasta) / "traces", arquivo_memoria=Path(pasta) / "memoria.json")`.
??? Solução
```python
import tempfile
from dataclasses import replace
from pathlib import Path

from anthropic.types import Message, TextBlock, Usage

from atlas.config import Settings
from atlas.fabrica import criar_atlas


class ClienteEco:
    """Responde repetindo a pergunta. Não usa a rede nem gasta nada."""

    def create(self, *, on_text=None, **params):
        pergunta = params["messages"][-1]["content"]
        texto = f"Você disse: {pergunta}"
        if on_text:                     # quem chamou quer o texto aos pedaços
            on_text(texto)
        return Message(id="msg_eco", type="message", role="assistant", model="claude-opus-5-5",
                       content=[TextBlock(type="text", text=texto)], stop_reason="end_turn",
                       stop_sequence=None, usage=Usage(input_tokens=10, output_tokens=5))

    def parse(self, **params):
        raise NotImplementedError("o eco não faz saída estruturada")


with tempfile.TemporaryDirectory() as pasta:
    tmp = Path(pasta)
    settings = replace(Settings(), dir_saidas=tmp / "saidas", dir_traces=tmp / "traces",
                       arquivo_memoria=tmp / "memoria.json")
    agente = criar_atlas(settings, cliente=ClienteEco())
    r = agente.executar("oi, Atlas")
    print(r.resposta, "|", r.motivo_parada, "|", r.passos)   # Você disse: oi, Atlas | fim | 1
```
Repare que nada no `Agente` mudou. O loop, as ferramentas e o trace funcionaram com uma peça que você escreveu em 15 linhas. É isso que a injeção de dependências compra. Rode com `uv run python`, de dentro de `projeto-atlas/`.
:::

## A ordem para construir do zero

As próximas lições percorrem o projeto na ordem em que você o construiria. Cada etapa termina com algo que **roda e tem teste**:

1. **Fundação:** configuração, cliente do modelo e ferramentas.
2. **Núcleo:** loop do agente, memória, contexto e traces.
3. **Camadas de cima:** workflows, equipe, CLI, API e MCP.
4. **Qualidade:** testes, avaliações e o caminho para produção.

## Erros comuns

- **Tudo num arquivo só.** Funciona até umas 300 linhas. Depois, ninguém consegue testar uma parte sem carregar todas.
- **Configuração espalhada.** Um modelo escrito em três lugares vira três modelos diferentes depois de uma troca apressada.
- **Peças que criam as próprias dependências.** Se o agente criasse o próprio `ModelClient`, seria impossível testá-lo sem gastar tokens.
- **Importações em círculo.** Se `tools/` importasse `agente.py` e vice-versa, o Python reclamaria. A regra das camadas evita isso.

:::quiz
? Por que o `Agente` recebe o cliente do modelo pronto, em vez de criá-lo?
- Porque o Python não deixa criar objetos dentro de outros.
+ Para poder trocar o cliente real por um cliente falso nos testes, ou por outro cliente, sem mudar o código do agente.
- Para o agente ficar mais rápido.
> Isso é injeção de dependências. É o que torna o Atlas testável sem rede e sem custo.

? Você quer acrescentar uma interface no Slack. O que precisa mudar?
- O loop do agente, para ele saber que está no Slack.
+ Só uma camada nova de interface, que chama `criar_atlas` e repassa as mensagens.
- As ferramentas, para responderem em formato do Slack.
> As camadas de baixo não conhecem as de cima. Uma interface nova é só mais uma porta de entrada.
:::

@@ licao fundacao | Fundação: configuração, cliente e ferramentas | 15 min

A fundação é tudo o que o agente usa, mas que não é o agente: as configurações, a conversa com o modelo e as ferramentas. Ela não tem loop nem decisões. Por isso dá para construí-la e testá-la sem gastar um centavo.

Siga os passos na ordem. Ao fim de cada um, rode os testes.

:::steps
--- Crie o projeto e as dependências
O `pyproject.toml` descreve o projeto: nome, dependências e o comando `atlas`. Repare nos comentários explicando cada dependência e no grupo `dev`, com o [[pytest]] e o `httpx`, que só são usados nos testes.

::arquivo pyproject.toml

O arquivo está em TOML: cada `[seção]` agrupa as linhas `chave = valor` abaixo dela.

| Seção | O que diz |
|---|---|
| `[project]` | nome, versão, a versão mínima do Python (`requires-python`) e as dependências. `>=2.18` quer dizer "a 2.18 ou mais nova". |
| `[project.optional-dependencies]` | extras que só entram quando pedidos: o `mcp` vem com `uv sync --extra mcp` ou `--all-extras`. |
| `[dependency-groups]` | grupos para quem desenvolve: `dev` (pytest e httpx) e `notebooks` (Jupyter). Não vão para a imagem Docker. |
| `[project.scripts]` | cria o comando `atlas` no terminal. `atlas = "atlas.cli:main"` quer dizer "rode a função `main` do módulo `atlas.cli`". |
| `[build-system]` e `[tool.hatch...]` | como empacotar o projeto: a ferramenta `hatchling` monta o pacote com o código de `src/atlas`. |
| `[tool.pytest.ini_options]` | onde ficam os testes (`tests`) e quais pastas entram no caminho de importação (`src` e `.`). |

Com o arquivo pronto, o [[uv]] cria o [[ambiente virtual]] e instala tudo:

```bash
uv sync --all-extras
```
--- Concentre a configuração em um lugar
Tudo o que muda entre ambientes fica em `Settings`: modelos, esforço, limites de segurança e pastas. Os valores padrão já são seguros; o ambiente pode sobrescrever.

::arquivo src/atlas/config.py#Settings

:::funcao class Settings
Para que serve: Guarda, num objeto só, tudo o que muda entre ambientes. O resto do código recebe um `Settings` e nunca lê variáveis de ambiente por conta própria.
Campos:
- Modelos (`str`): `modelo` (`"claude-opus-5-5"`), `modelo_rapido` (`"claude-haiku-5-5"`) e `modelo_juiz` (`"claude-sonnet-5-5"`), mais `esforco` (`"medium"`).
- Limites (`int` e `float`): `max_tokens` (16000), `max_passos` (12), `orcamento_usd` (0.50) e `max_chars_ferramenta` (6000).
- Produção (`bool`): `fallback_recusa` (`True`).
- Pastas (`Path`): `dir_dados`, `dir_saidas`, `dir_traces` e `arquivo_memoria`, todas calculadas a partir de `RAIZ`.
Métodos:
- `Settings.do_ambiente() -> Settings`: lê o `.env` e as variáveis `ATLAS_*` e devolve uma configuração com os padrões trocados. A ficha completa está na [lição de Docker e configuração](#m14-l03).
Exemplo:
```python
from dataclasses import replace
from atlas.config import Settings

s = Settings()                       # só os padrões, sem ler o ambiente
curto = replace(s, max_passos=2)     # uma cópia com um campo trocado
print(s.max_passos, curto.max_passos)   # 12 2
```
:::

Note o `frozen=True` na classe: depois de criada, a configuração não muda no meio da execução. Para variar um valor nos testes, cria-se uma cópia com `replace(...)`. As pastas usam `field(default=...)`, da biblioteca `dataclasses` ([módulo 5](#m05)), e o tipo `Path`, da `pathlib` ([módulo 0](#m00)).
--- Crie uma porta única para o modelo
Primeiro, o formato que o resto do código espera de um cliente. É um [[Protocol]]: qualquer objeto com `create` e `parse` serve.

::arquivo src/atlas/llm.py#Cliente

:::funcao class Cliente(Protocol)
Para que serve: Descreve o formato que o resto do Atlas espera de um cliente de modelo. Não tem código: só os métodos e o que eles recebem.
Métodos:
- `create(self, *, on_text: Callable[[str], None] | None = None, **params: Any) -> Any`: uma chamada normal. Devolve a resposta (um `Message`).
- `parse(self, **params: Any) -> Any`: uma chamada com [[saída estruturada]]. A resposta tem `parsed_output`.
Cuidado: um `Protocol` não obriga ninguém a herdar dele. Qualquer classe com esses dois métodos serve, e o Python nem confere na hora de rodar. Quem confere são as [[dica de tipo|dicas de tipo]], no editor. O `...` no corpo dos métodos quer dizer "sem implementação aqui".
:::

Depois, o cliente real. A chamada com streaming fica escondida aqui dentro: quem usa só passa `on_text` se quiser receber o texto aos pedaços.

::arquivo src/atlas/llm.py#ModelClient.create

:::funcao def create(self, *, on_text: Callable[[str], None] | None = None, **params: Any) -> Any
Para que serve: Faz uma chamada ao modelo pelo SDK, com ou sem streaming, e sempre devolve a resposta completa.
Recebe:
- `on_text`: uma função que recebe cada pedaço de texto (`str`) assim que ele chega. Opcional, e só pode ser passada pelo nome (por causa do `*`).
- `**params`: todos os outros parâmetros com nome (`model`, `max_tokens`, `system`, `tools`, `messages`...). Eles chegam juntos num dicionário chamado `params`.
Devolve: o `Message` completo, igual nos dois caminhos.
Usa: `self._api(params)` para escolher o endpoint; `api.create(**params)` sem streaming; `with api.stream(**params) as stream:` e `stream.get_final_message()` com streaming. Os dois asteriscos em `api.create(**params)` fazem o caminho inverso: espalham o dicionário de volta em parâmetros com nome.
Cuidado: quem chama não precisa saber se houve streaming. Por isso o agente sempre recebe um `Message` inteiro, com `content`, `stop_reason` e `usage`.
:::

Como toda chamada passa por esta classe, mudanças como fallback, retries ou um [[gateway de LLM]] acontecem em um arquivo só.
--- Defina o formato de uma ferramenta
Uma [[ferramenta]] no Atlas é nome, descrição, um modelo [[Pydantic]] dos argumentos e a função Python. Três marcações dizem ao harness como tratá-la: se precisa de aprovação, se só lê dados (e pode rodar em paralelo) e se devolve [[contexto não confiável|conteúdo externo]].

::arquivo src/atlas/tools/base.py#Ferramenta

O registro valida os argumentos antes de rodar e nunca deixa uma exceção escapar. Um erro vira texto, e o modelo pode se corrigir na próxima volta.

::arquivo src/atlas/tools/base.py#RegistroDeFerramentas.executar

As fichas de `Ferramenta` e de `executar` estão na [lição sobre as ferramentas do Atlas](#m05-l04).
--- Escreva ferramentas de verdade
A ferramenta de vendas carrega o CSV num banco [[SQL]] em memória e aceita apenas uma consulta `SELECT`. A descrição ensina ao modelo as colunas e quando usar a ferramenta.

::arquivo src/atlas/tools/vendas.py#criar_ferramentas

As outras seguem o mesmo molde: `conhecimento.py` faz busca [[BM25]] nos documentos e `utilidades.py` traz a calculadora, a data de hoje e o `salvar_relatorio`, a única que exige aprovação.
--- Junte tudo num registro
Uma função monta o registro com todos os grupos de ferramentas. O parâmetro `extras` permite que a memória acrescente as suas sem que `tools/` precise conhecê-la.

::arquivo src/atlas/tools/__init__.py#criar_registro

:::funcao def criar_registro(settings: Settings, extras: list[Ferramenta] | None = None) -> RegistroDeFerramentas
Para que serve: Monta o registro com todas as ferramentas do Atlas e, se vierem, as ferramentas extras.
Recebe:
- `settings`: de onde saem as pastas (`dir_dados`, `dir_saidas`) e o limite `max_chars_ferramenta`.
- `extras`: uma lista de `Ferramenta` a mais, ou `None`. A fábrica passa aqui as ferramentas da memória.
Devolve: um `RegistroDeFerramentas` com todas registradas. `registro.nomes()` lista os nomes em ordem alfabética.
Levanta: `ValueError("Ferramenta duplicada: ...")` se duas ferramentas tiverem o mesmo nome.
Usa: o `criar_ferramentas(...)` de cada arquivo de `tools/`. Cada um devolve uma lista de `Ferramenta`, e os dois `for` registram uma por uma.
Cuidado: `extras or []` troca `None` por uma lista vazia, para o `for` não quebrar.
:::
--- Teste antes de seguir
As ferramentas já funcionam sem nenhum modelo. Rode os testes delas:

```bash
uv run pytest -q tests/test_ferramentas.py
```

E experimente direto no Python, com `uv run python`:

```python
from atlas.config import Settings
from atlas.tools import criar_registro

registro = criar_registro(Settings.do_ambiente())
print(registro.nomes())
sql = "SELECT ROUND(SUM(total), 2) AS faturamento FROM vendas WHERE data LIKE '2026-03%'"
print(registro.executar("consultar_vendas", {"sql": sql}).conteudo)
```

A saída lista as seis ferramentas, em ordem alfabética, e o faturamento de março, 178415.0. Nenhum token gasto.
:::

:::exercicio Uma ferramenta nova, registrada pelos extras
Sem olhar o `memoria.py`, escreva `criar_ferramenta_saudar() -> Ferramenta`:

- **Recebe** nada.
- **Devolve** uma `Ferramenta` chamada `saudar`, com uma descrição clara, a classe de entrada `EntradaSaudar` (um campo `nome`, texto com pelo menos 1 caractere) e uma função que devolve `"Olá, <nome>!"`.

Depois registre com `criar_registro(Settings(), extras=[criar_ferramenta_saudar()])`. Para conferir: `registro.nomes()` inclui `"saudar"`, `registro.executar("saudar", {"nome": "Ana"}).conteudo` é `"Olá, Ana!"` e `registro.executar("saudar", {"nome": ""}).erro` é `True`.
??? Dica 1: a entrada
`class EntradaSaudar(BaseModel):` com `nome: str = Field(min_length=1, description="Nome da pessoa")`. A descrição vai para o JSON Schema que o modelo lê.
??? Dica 2: a ferramenta
`Ferramenta(nome="saudar", descricao="...", Entrada=EntradaSaudar, funcao=saudar)`. As três marcações podem ficar com o padrão: ela só lê e não precisa de aprovação.
??? Solução
```python
from pydantic import BaseModel, Field

from atlas.config import Settings
from atlas.tools import Ferramenta, criar_registro


class EntradaSaudar(BaseModel):
    nome: str = Field(min_length=1, description="Nome da pessoa")


def saudar(nome: str) -> str:
    return f"Olá, {nome}!"


def criar_ferramenta_saudar() -> Ferramenta:
    return Ferramenta(
        nome="saudar",
        descricao="Cumprimenta uma pessoa pelo nome. Use quando pedirem para saudar alguém.",
        Entrada=EntradaSaudar,
        funcao=saudar,
    )


registro = criar_registro(Settings(), extras=[criar_ferramenta_saudar()])
print(registro.nomes())
# ['buscar_documentos', 'calcular', 'consultar_vendas', 'data_de_hoje', 'ler_documento', 'salvar_relatorio', 'saudar']
print(registro.executar("saudar", {"nome": "Ana"}))     # Resultado(conteudo='Olá, Ana!', erro=False)
print(registro.executar("saudar", {"nome": ""}).erro)   # True
```
`Settings()` usa só os valores padrão e não lê o `.env`, o que basta aqui. Para que o agente use a ferramenta nova, ela precisa chegar ao `Agente`: a forma mais limpa é acrescentá-la na fábrica, ao lado das ferramentas da memória.
:::

## Por que começar pelas ferramentas

O modelo é a parte que você não controla. As ferramentas são a parte que você controla por completo. Quando elas estão testadas, cada problema que aparecer depois é do loop, do prompt ou do modelo, e não "talvez a consulta SQL esteja errada". Isso encurta muito a [[análise de erros]].

Repare também em uma escolha discreta: `schemas()` devolve as ferramentas sempre em ordem alfabética. Mudar a ordem mudaria o começo do prompt e invalidaria o [[prompt caching|cache]]. Detalhes assim fazem diferença na conta no fim do mês.

## Erros comuns

- **Descrição vaga.** "Consulta dados" não diz nada ao modelo. Diga o que a ferramenta faz, quais campos existem e quando usá-la.
- **Ferramenta que lança exceção.** Um erro não tratado derruba o loop inteiro. Devolva o erro como texto.
- **Poder demais.** Uma ferramenta "executar SQL" sem restrição deixa o modelo apagar a tabela. Dê o mínimo de poder que a tarefa exige.
- **Pular os testes da fundação.** Bugs aqui parecem "o modelo errou" e fazem você mexer no prompt à toa.

:::quiz
? Por que `RegistroDeFerramentas.executar` transforma exceções em texto?
- Para esconder os erros do desenvolvedor.
+ Para o loop não quebrar e o modelo receber a mensagem de erro e poder se corrigir.
- Porque o Pydantic exige.
> Um `tool_result` com `is_error` deixa o modelo tentar de outro jeito, por exemplo corrigindo a consulta SQL.

? O que a marcação `somente_leitura=True` permite ao harness?
- Pular a validação dos argumentos.
+ Rodar várias chamadas dessa ferramenta em paralelo com segurança, porque elas não mudam nada.
- Rodar a ferramenta sem que o modelo peça.
> Leituras independentes podem rodar ao mesmo tempo. Ações com efeito colateral rodam em sequência e, se for o caso, com aprovação.

? Qual é a vantagem de testar as ferramentas antes de escrever o loop?
- Os testes de ferramentas gastam menos tokens que os do loop.
+ Quando algo falhar depois, você já sabe que as ferramentas funcionam e pode procurar o problema no loop, no prompt ou no modelo.
- O loop não funciona sem testes de ferramentas.
> Fundação testada reduz o espaço de busca quando algo dá errado. E esses testes custam zero, porque não chamam o modelo.
:::

@@ licao nucleo | O núcleo: agente, memória e contexto | 15 min

Com a fundação pronta, vem o coração do projeto: o [[loop do agente]]. É ele que transforma um modelo que só escreve texto num agente que consulta dados, decide o próximo passo e sabe a hora de parar. Em volta do loop ficam a memória, o controle do contexto e os traces.

Esta é a parte que mais concentra decisões de [[harness]]. Vá devagar e leia cada trecho.

:::steps
--- Carregue o prompt de sistema versionado
O prompt vive em `prompts/sistema.md`, não no meio do código. A função de carga remove o comentário de versão antes de enviar o texto ao modelo.

::arquivo src/atlas/prompts/__init__.py#carregar

O `@cache` faz o arquivo ser lido uma vez só por processo. O `re.sub(r"^<!--.*?-->\s*", "", texto, count=1, flags=re.S)` apaga o primeiro comentário HTML do começo do texto (`count=1`), mesmo que ele ocupe várias linhas (`re.S`), e o `.strip()` tira os espaços e quebras de linha das pontas. A irmã desta função, `versao`, tem ficha na [lição de versionamento](#m14-l04).
--- Escreva o loop
Este é o método mais importante do projeto. Leia com calma: cada `if` trata um [[stop_reason]] diferente.

::arquivo src/atlas/agente.py#Agente.executar

Os guardrails estão todos aqui: o limite de passos (`max_passos`), o [[orçamento]] verificado antes de cada chamada, a parada sem rodar nada quando a resposta foi cortada (`max_tokens`) e a parada educada em caso de [[recusa]]. Note também que a resposta inteira do modelo volta para o histórico, e não só o texto.

:::funcao def executar(self, pergunta: str, historico: list[dict[str, Any]] | None = None) -> ResultadoAgente
Para que serve: Roda o loop do agente para uma pergunta, até o modelo responder sem pedir ferramenta ou até um limite parar.
Recebe:
- `pergunta`: o texto da pessoa (`str`).
- `historico`: as mensagens das voltas anteriores da conversa, ou `None` numa conversa nova. A lista recebida não é alterada: o método trabalha numa cópia (`list(historico or [])`).
Devolve: um `ResultadoAgente` com `resposta` (`str`), `motivo_parada` (`"fim"`, `"max_passos"`, `"orcamento"`, `"recusa"` ou `"max_tokens"`), `passos` (`int`), `custo_usd` (`float`), `trace_id` (`str`), `ferramentas_usadas` (`list[str]`) e `mensagens`, o histórico completo, já com a pergunta e a resposta.
Usa: `Orcamento` (guardrails), `self._chamar_modelo` e `self._executar_ferramentas`, e um `span` do tipo `"execucao"` em volta de tudo.
Efeitos: chama o modelo (gasta tokens com o cliente real), emite eventos para `ao_evento` e grava spans no `Tracer`. Numa conversa nova, também tira a "foto" da memória de longo prazo.
Cuidado: a função `fim(...)`, definida lá dentro, é o único jeito de sair. Ela monta o `ResultadoAgente` com o motivo de parada, e isso garante que todo caminho devolve o mesmo formato.
:::
--- Chame o modelo com cache, esforço e trace
Cada chamada leva o prompt de sistema, as ferramentas, o histórico, o nível de [[esforço]] e o pedido de cache automático. Tudo dentro de um [[span]], que grava tokens, custo e a versão do prompt.

::arquivo src/atlas/agente.py#Agente._chamar_modelo
--- Execute as ferramentas com segurança
Cada chamada de ferramenta passa por três filtros: aprovação, se a ferramenta exigir; corte, se o resultado for grande demais; e embrulho, se o conteúdo vier de fora.

::arquivo src/atlas/agente.py#Agente._executar_uma

Quando o modelo pede várias leituras de uma vez, `_executar_ferramentas` as roda em paralelo e devolve todos os resultados numa única mensagem, na mesma ordem dos pedidos.
--- Dê memória de longo prazo
A [[memória de longo prazo]] vira duas ferramentas que o próprio modelo decide usar: `lembrar` para guardar um fato e `recordar` para procurar. Os fatos mais recentes também entram no prompt de sistema no início de cada conversa, como uma foto que não muda até a conversa acabar.

::arquivo src/atlas/memoria.py#MemoriaLongoPrazo.ferramentas

Repare na descrição de `lembrar`: ela pede para não salvar dados sensíveis. É uma instrução ao modelo, não uma garantia, mas ajuda.
--- Controle conversas longas
A `Sessao` guarda o histórico entre perguntas. Quando a estimativa passa de 60 mil tokens, ela faz [[compactação]]: o modelo rápido resume a conversa antiga e o resumo substitui o histórico.

::arquivo src/atlas/contexto.py#Sessao

:::funcao class Sessao
Para que serve: Uma conversa com vários turnos. Guarda o histórico entre uma pergunta e outra e compacta quando ele cresce demais.
Campos:
- `agente` (`Agente`): quem responde. É o único campo obrigatório: `Sessao(agente)`.
- `limite_tokens` (`int`, padrão `60_000`): acima desta estimativa, o histórico é compactado. O `_` no número só facilita a leitura.
- `mensagens` (`list[dict[str, Any]]`, começa vazia): o histórico.
- `compactacoes` (`int`, começa em 0): quantas vezes a conversa já foi resumida.
Métodos:
- `perguntar(pergunta: str) -> ResultadoAgente`: compacta se precisar, chama `agente.executar(pergunta, historico=self.mensagens)` e troca `self.mensagens` pelo histórico que voltou no resultado.
Onde aparece: na CLI (uma `Sessao` por conversa, e `/nova` cria outra) e na API (uma `Sessao` por `sessao_id`).
:::
--- Registre tudo
O `Tracer` mede a duração de cada etapa e grava um JSON por linha num arquivo do dia. Cada execução ganha um `trace_id`, que aparece no resultado e liga a resposta ao trace.

::arquivo src/atlas/tracing.py#Tracer.span

O `span` é usado com `with`: o que vem antes do `yield` roda na entrada do bloco e o que está no `finally` roda na saída, mesmo com erro. A ficha e o `@contextmanager` estão no [módulo 12](#m12).
--- Teste o loop sem gastar
O cliente falso devolve respostas roteirizadas. O teste confere que o agente chamou a ferramenta, devolveu o resultado com o id certo e respondeu em dois passos.

```bash
uv run pytest -q tests/test_agente.py tests/test_memoria_contexto.py
```
:::

:::exercicio Uma conversa mínima
Sem olhar o `contexto.py`, escreva uma dataclass `Conversa` com dois campos, `agente` e `mensagens` (uma lista que começa vazia), e o método `perguntar(self, pergunta: str) -> str`:

- **Recebe** a pergunta (`str`).
- **Devolve** só o texto da resposta (`str`).
- Por dentro, chama `self.agente.executar(pergunta, historico=self.mensagens)` e guarda o histórico novo, que vem no resultado, para a próxima pergunta.

Para conferir, use um cliente falso que anota quantas mensagens recebeu em cada chamada:

```python
from anthropic.types import Message, TextBlock, Usage
from atlas.agente import Agente
from atlas.config import Settings
from atlas.tools import criar_registro

class ClienteContador:
    def __init__(self):
        self.tamanhos = []

    def create(self, *, on_text=None, **params):
        self.tamanhos.append(len(params["messages"]))
        return Message(id="m", type="message", role="assistant", model="claude-opus-5-5",
                       content=[TextBlock(type="text", text="ok")], stop_reason="end_turn",
                       stop_sequence=None, usage=Usage(input_tokens=10, output_tokens=2))

cliente = ClienteContador()
conversa = Conversa(Agente(cliente, criar_registro(Settings()), Settings()))
conversa.perguntar("primeira pergunta")
conversa.perguntar("segunda pergunta")
print(cliente.tamanhos)   # deve mostrar [1, 3]
```

A segunda chamada recebe 3 mensagens: a primeira pergunta, a primeira resposta e a segunda pergunta. Se aparecer `[1, 1]`, o histórico não foi guardado.
??? Dica 1: a lista vazia
Um campo de lista numa dataclass precisa de `field(default_factory=list)`. Com `= []`, o Python reclama, porque todos os objetos dividiriam a mesma lista.
??? Dica 2: o histórico
`r = self.agente.executar(...)` devolve um `ResultadoAgente`. O histórico novo está em `r.mensagens` e o texto, em `r.resposta`.
??? Solução
```python
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Conversa:
    agente: Any
    mensagens: list[dict[str, Any]] = field(default_factory=list)

    def perguntar(self, pergunta: str) -> str:
        r = self.agente.executar(pergunta, historico=self.mensagens)
        self.mensagens = r.mensagens        # o histórico novo já tem pergunta e resposta
        return r.resposta
```
Compare com a `Sessao` do Atlas: ela faz o mesmo e acrescenta só a compactação. Uma peça pequena, testada com um cliente falso, é o jeito de construir o núcleo sem medo.
:::

## O caminho de uma pergunta

Juntando tudo, eis o que acontece quando alguém pergunta "Qual foi o faturamento de março?":

:::flow loop
Sessao | junta a pergunta ao histórico e compacta se preciso
Orçamento | ainda há saldo? se não, para
Modelo | lê sistema, memória, ferramentas e histórico
Ferramenta | consultar_vendas roda o SELECT e devolve 178415.0
Modelo | recebe o resultado e escreve a resposta
Trace | cada etapa vira um span com tempo e custo
:::

Na segunda volta, o modelo responde sem pedir ferramenta (`end_turn`), e o loop termina com motivo `"fim"`.

## Os guardrails do núcleo num só lugar

| Proteção | Onde | O que evita |
|---|---|---|
| Limite de passos | `executar` | loop infinito |
| Orçamento | `executar` e `_chamar_modelo` | fatura surpresa |
| Corte de resultados | `_executar_uma` | contexto entupido por uma tabela gigante |
| Aprovação | `_executar_uma` | ação com efeito colateral sem consentimento |
| Embrulho de conteúdo externo | `_executar_uma` | [[injeção de prompt]] vinda de documentos |
| Parada em `max_tokens` | `executar` | rodar ferramentas com argumentos cortados |

## Erros comuns

- **Guardar só o texto da resposta no histórico.** O modelo precisa dos blocos de `tool_use` e de raciocínio para continuar coerente. Guarde a resposta inteira.
- **Mandar cada resultado de ferramenta numa mensagem separada.** Todos os `tool_result` de uma rodada vão juntos, numa única mensagem do usuário.
- **Executar ferramentas de uma resposta cortada.** Se a parada foi `max_tokens`, os argumentos podem estar incompletos.
- **Memória sem critério.** Salvar tudo enche o contexto de ruído. A descrição da ferramenta deve dizer o que vale guardar.

:::quiz
? O que o loop do Atlas faz quando o `stop_reason` é `max_tokens`?
- Executa as ferramentas pedidas e continua.
+ Para sem executar nada e avisa que a resposta foi cortada.
- Tenta a mesma chamada de novo com o dobro de tokens.
> Uma resposta cortada pode ter argumentos de ferramenta incompletos. Executar seria arriscado.

? Quando a `Sessao` compacta o histórico?
- A cada nova pergunta.
+ Quando a estimativa de tokens do histórico passa do limite (60 mil por padrão).
- Só quando o usuário digita `/nova`.
> A compactação troca a conversa antiga por um resumo feito pelo modelo rápido. Assim a janela de contexto não estoura.

? Por que o conteúdo de `buscar_documentos` é embrulhado antes de voltar ao modelo?
- Para economizar tokens.
+ Porque vem de fora e pode conter instruções maliciosas; o embrulho marca o texto como dado, não como ordem.
- Porque o modelo não entende Markdown.
> É uma camada de defesa contra injeção de prompt. Não é perfeita, por isso o desenho do sistema também limita o que o agente pode fazer.
:::

@@ licao camadas-de-cima | As camadas de cima: workflows, equipe, CLI, API e MCP | 15 min

O núcleo responde perguntas. As camadas de cima decidem **como** e **por onde** ele é usado: um atalho barato para conversa simples, uma revisão para relatórios importantes, uma equipe para perguntas amplas e três portas de entrada diferentes.

O ponto central desta lição: nenhuma dessas camadas muda o núcleo. Todas usam o mesmo agente, montado pela mesma fábrica.

:::steps
--- Roteie antes de acionar o agente
Um "bom dia" não precisa de um agente com oito ferramentas e o modelo mais caro. O [[roteamento]] usa o modelo rápido, com esforço baixo e [[saída estruturada]], para decidir entre `conversa` e `pesquisa`.

::arquivo src/atlas/workflows.py#rotear

Se a categoria for `conversa`, a CLI responde com `responder_conversa`: uma chamada só, sem ferramentas, com o Haiku. O roteador é explicado em detalhe na [lição de roteamento](#m06-l02).
--- Revise relatórios importantes
Para textos que vão para a diretoria, vale uma segunda opinião. O padrão [[avaliador-otimizador]] usa um modelo crítico, que devolve uma `Revisao` estruturada, e o modelo principal corrige só os problemas apontados, no máximo duas vezes. A versão final também passa pelo crítico.

::arquivo src/atlas/workflows.py#refinar_relatorio

Na CLI, a opção `--revisar` liga essa etapa; na API, o campo `"revisar": true` do `/chat` faz o mesmo. A função é construída passo a passo no [módulo 4](#m04-l04).
--- Divida perguntas amplas numa equipe
Para uma pergunta como "compare as lojas e sugira ações", um planejador divide o trabalho em até quatro subperguntas. Cada [[subagente]] roda com contexto limpo e modelo rápido, em paralelo, e um sintetizador junta os achados.

::arquivo src/atlas/equipe.py#pesquisar_em_equipe

Lembre do custo: uma equipe gasta bem mais tokens que um agente só. Por isso a função soma o custo de **todas** as chamadas (planejador, trabalhadores e sintetizador), e a CLI imprime o total. Use a equipe quando as frentes são de fato independentes.
--- Abra a porta do terminal
A CLI monta o agente com o aprovador do terminal e uma função que imprime os eventos. Ela também tem comandos próprios: `/memoria`, `/custo`, `/nova` e `/sair`.

::arquivo src/atlas/cli.py#main

:::funcao def main(argv: list[str] | None = None) -> int
Para que serve: O programa de terminal do Atlas. É o que roda quando você digita `uv run atlas`, porque o `pyproject.toml` liga o comando `atlas` a `atlas.cli:main`.
Recebe: `argv`, a lista de argumentos da linha de comando, como `["--equipe", "compare as lojas"]`. Com `None` (o normal), o `argparse` lê os argumentos que você digitou no terminal. Passar uma lista é útil para testar.
Devolve: `0` quando termina bem. O `sys.exit(main())` no fim do arquivo transforma esse número no código de saída do programa.
Usa:
- `argparse.ArgumentParser`, `add_argument` e `parse_args` para ler a pergunta e as opções `--equipe` e `--revisar` (biblioteca `argparse`, resumida nas [Bibliotecas do curso](#ap-l04)).
- `criar_atlas(settings, aprovador=AprovadorTerminal(), ao_evento=mostrar)`: a fábrica, com as peças do terminal.
- `input("\nvocê> ")` para ler cada pergunta no modo conversa.
Efeitos: imprime no terminal, pede aprovação com `s/N` e chama o modelo (gasta tokens).
Cuidado: são três caminhos. Com `--equipe` e uma pergunta, roda a equipe e sai. Com uma pergunta, responde uma vez e sai. Sem pergunta, entra no `while True` do modo conversa, que só termina com `/sair`, Ctrl+D ou Ctrl+C (o `except (EOFError, KeyboardInterrupt)` trata os dois atalhos).
:::
--- Abra a porta HTTP
A API usa a mesma fábrica, agora com `NegarSempre`. O endpoint simples repassa a pergunta à sessão e devolve o resultado em JSON; com `revisar`, passa antes pelo crítico, e o custo devolvido soma agente e crítico. O streaming foi detalhado no módulo de LLMOps.

::arquivo src/atlas/api.py#criar_app.chat

:::funcao def chat(pedido: PedidoChat) -> RespostaChat
Para que serve: A rota `POST /chat`. Responde a uma pergunta de uma vez, em JSON.
Recebe: `pedido`, o corpo JSON já validado: `mensagem`, `sessao_id` (opcional) e `revisar` (opcional).
Devolve: um `RespostaChat` com `sessao_id`, `resposta`, `motivo_parada`, `passos`, `ferramentas`, `custo_usd` e `trace_id`. O FastAPI converte o objeto em JSON.
Usa: `reservar_sessao` para achar ou criar a conversa e reservá-la, `sessao.perguntar` para rodar o agente, `refinar_relatorio` quando `revisar` é verdadeiro e a resposta terminou bem, e `tracer.resumo(trace_id)` para somar o custo de tudo o que rodou naquele trace.
Levanta: `HTTPException` 404 (sessão desconhecida) ou 409 (sessão ocupada com outro pedido), vindas de `reservar_sessao`.
Cuidado: a revisão só acontece se `motivo_parada == "fim"`. Não faz sentido revisar uma resposta que parou por orçamento ou por limite de passos. E o `finally` chama `liberar_sessao` sempre, para a sessão não ficar presa se o agente quebrar.
:::

Todas as peças desta rota, do decorator ao `TestClient`, foram explicadas na [lição da API](#m14-l02).
--- Abra a porta MCP
O [[servidor MCP]] expõe duas ferramentas e um recurso para qualquer [[cliente MCP]], como Claude Code, Claude Desktop ou Cursor. Repare que ele reaproveita o mesmo `criar_registro`: nenhuma ferramenta foi reescrita.

::arquivo src/atlas/servidor_mcp.py:20-43

O `@mcp.tool()` em cima de cada função a registra como ferramenta do servidor; a docstring vira a descrição que o cliente vê. A função de apoio `executar` levanta `ToolError` quando a ferramenta falha, e o cliente recebe o resultado marcado com `is_error`. O SDK `mcp` é apresentado na [lição de MCP](#m05-l06).

Repare que só as duas ferramentas de consulta foram expostas. Ações que gravam alguma coisa, como `salvar_relatorio` e `lembrar`, ficaram de fora. Um servidor MCP deve expor só o que faz sentido, e é seguro, para clientes de fora.
--- Experimente cada porta
Os comandos abaixo chamam o modelo real e gastam tokens:

```bash
uv run atlas "qual produto mais vendeu em março?"
uv run atlas --revisar "escreva um relatório curto sobre março"
uv run atlas --equipe "compare as três lojas em março e sugira ações"
make api
make mcp
```

Com `make api` rodando, abra `http://localhost:8000/docs` e teste o `/chat` pelo navegador.
:::

:::exercicio A linha de comando do seu agente
Escreva `criar_parser() -> argparse.ArgumentParser`, que monta o leitor de argumentos de um agente seu:

- **Recebe** nada.
- **Devolve** um `ArgumentParser` com três argumentos: `pergunta`, posicional e opcional (sem ela, o agente abriria o modo conversa); `--equipe`, uma chave liga/desliga; e `--orcamento`, um número decimal com padrão `0.50`.

Para conferir: `criar_parser().parse_args(["--equipe", "compare as lojas", "--orcamento", "0.2"])` devolve um objeto com `pergunta == "compare as lojas"`, `equipe == True` e `orcamento == 0.2` (um `float`, não o texto). Com a lista vazia, `pergunta` é `None`, `equipe` é `False` e `orcamento` é `0.5`.
??? Dica 1: o argumento opcional sem traço
`add_argument("pergunta", nargs="?")`: o `nargs="?"` quer dizer "zero ou um valor". Sem valor, fica `None`.
??? Dica 2: a chave e o número
`action="store_true"` faz `--equipe` valer `True` quando aparece e `False` quando não aparece. `type=float` converte o texto digitado em número.
??? Solução
```python
import argparse


def criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Meu agente de pesquisa")
    parser.add_argument("pergunta", nargs="?", help="pergunta única (sem ela, abre o modo conversa)")
    parser.add_argument("--equipe", action="store_true", help="usa o modo multiagente")
    parser.add_argument("--orcamento", type=float, default=0.50, help="limite de gasto em dólares")
    return parser


args = criar_parser().parse_args(["--equipe", "compare as lojas", "--orcamento", "0.2"])
print(args.pergunta, args.equipe, args.orcamento)   # compare as lojas True 0.2
args = criar_parser().parse_args([])
print(args.pergunta, args.equipe, args.orcamento)   # None False 0.5
```
O `help=` de cada argumento aparece quando alguém roda o programa com `--help`. Num programa de verdade, `main()` chamaria `criar_parser().parse_args(argv)` e usaria `args.orcamento` para trocar o `orcamento_usd` do `Settings` com `replace`.
:::

## Um núcleo, muitas portas

| Porta | Quem usa | Aprovação | Streaming |
|---|---|---|---|
| CLI | você, no terminal | pergunta s/n a cada ação sensível | imprime texto e ferramentas na hora |
| API | sites, apps e outros sistemas | negada no servidor | eventos SSE em `/chat/stream` |
| MCP | Claude Code, Claude Desktop, Cursor e outros agentes | fica a cargo do aplicativo cliente | depende do cliente |
| Equipe | CLI com `--equipe` | negada nos subagentes | não; mostra o resultado no fim |

Uma tabela como essa é uma boa forma de revisar o seu próprio projeto. Para cada porta, pergunte: quem está do outro lado, quem aprova ações e o que acontece se a pessoa fechar a janela no meio.

:::nota2026
Em 2026, expor ferramentas por [[MCP]] virou o jeito padrão de compartilhar capacidades entre agentes e aplicativos. Para agentes que conversam com outros agentes, como iguais, existe o [[A2A]], que chegou à versão 1.0 em 2026. O Atlas não implementa A2A, mas a separação em camadas deixaria isso simples: seria mais uma porta em cima do mesmo núcleo.
:::

:::fonte
Linux Foundation, "A2A Protocol Surpasses 150 Organizations…" (abril de 2026), sobre a versão 1.0: [linuxfoundation.org](https://www.linuxfoundation.org/press/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year). Especificação do MCP: [modelcontextprotocol.io](https://modelcontextprotocol.io).
:::

## Quando não usar

- **Equipe para perguntas simples.** Se a resposta sai de uma consulta SQL, um agente só é mais rápido, mais barato e mais fácil de depurar.
- **Reflexão em toda resposta.** Revisar dobra o custo e a latência. Guarde para entregas que valem o gasto.
- **Roteador para um app com um só tipo de pedido.** Se tudo é pesquisa, rotear é uma chamada a mais sem benefício.

:::quiz
? Por que o roteador usa o modelo rápido com esforço baixo?
- Porque o modelo principal não aceita saída estruturada.
+ Porque decidir entre "conversa" e "pesquisa" é simples, e fazer isso com o modelo mais caro desperdiçaria dinheiro e tempo.
- Porque o roteador precisa de mais criatividade.
> Use o modelo mais barato que resolve bem cada etapa. O modelo de fronteira fica para o trabalho difícil.

? O que o servidor MCP do Atlas reaproveita do resto do projeto?
- Nada; ele tem as próprias implementações das ferramentas.
+ O `criar_registro`, então as ferramentas são exatamente as mesmas usadas pelo agente.
- O loop do agente inteiro.
> O servidor MCP é só uma porta nova para as ferramentas existentes. Quem roda o loop é o cliente MCP.

? Qual destas situações pede o modo equipe?
- "Qual foi o faturamento de março?"
+ "Compare as três lojas em vendas, cardápio e avaliações de clientes e sugira ações."
- "Bom dia, Atlas!"
> Perguntas amplas com frentes independentes se beneficiam de subagentes em paralelo. Perguntas diretas, não.
:::

@@ licao qualidade-proximos-passos | Qualidade e próximos passos | 15 min

Um agente sem testes é um agente que você tem medo de mudar. Esta lição fecha o projeto com as duas redes de segurança do Atlas, testes offline e avaliações, e depois aponta caminhos para você ir além, terminando com um checklist de produção.

## Rede 1: testes offline com o cliente falso

O segredo dos testes do Atlas é o [[cliente falso]]. Ele imita o cliente do modelo devolvendo respostas roteirizadas, montadas com os mesmos tipos do SDK. Sem rede, sem chave, sem custo e com o mesmo resultado a cada execução.

::arquivo tests/conftest.py#ClienteFalso

Dois detalhes: ele **guarda o que recebeu** em `chamadas`, para o teste conferir o que o agente enviou; e **copia a lista de mensagens**, porque o agente continua mexendo nela depois da chamada.

:::funcao class ClienteFalso(respostas: list[Any], parseados: list[Any] | None = None)
Para que serve: Fazer o papel do `ModelClient` nos testes. Tem os mesmos dois métodos do protocolo `Cliente`, então o agente não percebe a troca.
Recebe:
- `respostas`: os `Message` que `create` vai devolver, **na ordem**, um por chamada.
- `parseados`: os objetos Pydantic que `parse` vai devolver em `parsed_output`, também na ordem. Opcional.
Campos:
- `chamadas` (`list[dict[str, Any]]`): os parâmetros de cada chamada recebida, para o teste conferir depois.
Métodos:
- `create(self, *, on_text=None, **params)`: anota os parâmetros, tira a próxima resposta da lista (`pop(0)`) e, se `on_text` vier, manda os textos dela, como o streaming real faria.
- `parse(self, **params)`: anota os parâmetros e devolve um objeto com `parsed_output`, o próximo da lista `parseados`.
Levanta: `IndexError` se o agente pedir mais respostas do que o roteiro tem. É um aviso útil: o loop deu mais voltas do que você esperava.
:::

As respostas do roteiro são montadas com duas funções de apoio do mesmo arquivo. `texto("...")` monta um `Message` com um bloco de texto e `stop_reason="end_turn"`. A outra monta um pedido de ferramenta:

:::funcao def ferramenta(*chamadas: tuple[str, dict[str, Any]], antes: str = "") -> Message
Para que serve: Monta uma resposta em que o modelo pede uma ou mais ferramentas, com `stop_reason="tool_use"`.
Recebe:
- `*chamadas`: quantas tuplas `(nome, argumentos)` você quiser. O `*` junta todos os argumentos posicionais numa tupla.
- `antes`: um texto opcional que o modelo "diria" antes dos pedidos.
Devolve: um `Message` com um `ToolUseBlock` por chamada. Os ids são `toolu_0`, `toolu_1`... na ordem em que você passou.
Exemplo:
```python
ferramenta(("consultar_vendas", {"sql": "SELECT 1"}))                        # um pedido
ferramenta(("buscar_documentos", {"consulta": "reembolso"}), ("calcular", {"expressao": "2+2"}))   # dois de uma vez
```
:::

:::biblioteca pytest (instalada pelo uv sync, no grupo dev)
Roda os testes. Ele procura os arquivos `test_*.py` dentro de `tests/`, roda cada função cujo nome começa com `test_` e mostra quais falharam e por quê.

| Chamada | Recebe | Devolve |
|---|---|---|
| `uv run pytest -q` (no terminal) | opcional: arquivos, como `tests/test_agente.py`, ou `-k parte_do_nome` | o resumo, como `90 passed`; `-q` mostra pouco, `-v` mostra um teste por linha |
| `assert condicao` | qualquer expressão | nada, se for verdadeira. Se for falsa, o teste falha e o pytest mostra os valores dos dois lados |
| `@pytest.fixture` | uma função que prepara algo | uma [[fixture]]: todo teste com um parâmetro de mesmo nome recebe o que ela devolveu |
| `tmp_path` | nada (é uma fixture pronta do pytest) | um `Path` para uma pasta temporária nova, diferente em cada teste |

O arquivo `conftest.py` é especial: o pytest o carrega sozinho, e as fixtures dele valem para todos os testes da pasta. Os testes do Atlas também fazem `from conftest import ClienteFalso`, o que funciona porque o pytest põe a pasta `tests/` no caminho de importação.
:::

A fixture do Atlas é curta e resolve um problema sério: cada teste grava traces, relatórios e memória numa pasta só dele, que o pytest apaga depois.

::arquivo tests/conftest.py:60-69

:::funcao def settings(tmp_path: Path) -> Settings
Para que serve: Dar a cada teste uma configuração segura, sem ler o `.env` e sem gravar nada nas pastas do projeto.
Recebe: `tmp_path`, outra fixture, entregue pelo próprio pytest. Uma fixture pode pedir outras, do mesmo jeito que um teste.
Devolve: um `Settings` com os valores padrão, os dados reais do Café Aurora (`data/`, só leitura) e as pastas de gravação dentro de `tmp_path`.
Cuidado: `fallback_recusa=False` porque o cliente falso não conhece o endpoint beta do fallback. Note também que é `Settings()`, e não `Settings.do_ambiente()`: variáveis como `ATLAS_MODELO` ou `ATLAS_ESFORCO` no seu terminal não mudam o resultado dos testes.
Onde aparece: em quase todo teste, como parâmetro: `def test_algo(settings):`.
:::

Com ele, um teste do loop fica curto e legível:

::arquivo tests/test_agente.py#test_loop_chama_ferramenta_e_responde

O `montar(settings, respostas)` é uma função de apoio, no topo do mesmo arquivo: cria um `ClienteFalso` com as respostas, monta um `Agente` com ele e devolve os dois. `cliente.chamadas[1]["messages"][-1]["content"][0]` lê, na segunda chamada ao modelo, a última mensagem enviada e o primeiro bloco dela, que deve ser o `tool_result`.

O teste diz: "se o modelo pedir esta consulta e depois responder este texto, o agente deve terminar em dois passos, ter usado `consultar_vendas` e ter devolvido o resultado com o id certo". Isso testa o **harness**, não o modelo. E é exatamente o que você quer: o harness é o código que você controla.

Os testes do Atlas formam camadas:

| Camada | Exemplo | Custo |
|---|---|---|
| Ferramentas | SQL só aceita `SELECT`, calculadora não executa código | zero |
| Loop | chamadas paralelas voltam juntas, orçamento interrompe | zero |
| API | `/saude`, `/chat` e o streaming com `TestClient` | zero |
| Avaliações | casos reais contra o modelo | tokens |

:::exercicio Um teste para a memória da API
Escreva um teste novo, `test_api_lembra_a_conversa(settings)`, num arquivo `tests/test_minha_api.py`. Ele deve provar que, quando o cliente manda o `sessao_id` de volta, a segunda pergunta chega ao modelo com o histórico.

- **Recebe** a fixture `settings`.
- **Não devolve** nada: um teste só passa ou falha pelos `assert`.
- Monte a API com `criar_app(fabrica)`, como em `test_api_chat_e_stream`, usando um `ClienteFalso` com duas respostas de texto.
- Faça duas chamadas a `/chat`; na segunda, mande o `sessao_id` que veio na primeira.
- Confira que o `sessao_id` se manteve, que o cliente recebeu 2 chamadas e que a segunda chamada levou 3 mensagens.

Para conferir: `uv run pytest -q tests/test_minha_api.py` mostra `1 passed`. Depois apague o `sessao_id` da segunda chamada e rode de novo: o teste deve falhar. Um teste que nunca falha não protege nada.
??? Dica 1: a fábrica
`def fabrica(aprovador=None): return Agente(cliente, criar_registro(settings), settings, aprovador=aprovador, tracer=Tracer())`. Crie o `cliente` **fora** da fábrica, para conseguir olhar `cliente.chamadas` no fim.
??? Dica 2: as mensagens
A segunda chamada ao modelo fica em `cliente.chamadas[1]`, e a lista que ele recebeu, em `cliente.chamadas[1]["messages"]`.
??? Solução
```python
from conftest import ClienteFalso, texto
from fastapi.testclient import TestClient

from atlas.agente import Agente
from atlas.api import criar_app
from atlas.tools import criar_registro
from atlas.tracing import Tracer


def test_api_lembra_a_conversa(settings):
    cliente = ClienteFalso([texto("Olá!"), texto("Você perguntou de março.")])

    def fabrica(aprovador=None):
        return Agente(cliente, criar_registro(settings), settings, aprovador=aprovador, tracer=Tracer())

    api = TestClient(criar_app(fabrica))
    primeira = api.post("/chat", json={"mensagem": "oi"}).json()
    segunda = api.post("/chat", json={"mensagem": "e março?", "sessao_id": primeira["sessao_id"]}).json()

    assert segunda["sessao_id"] == primeira["sessao_id"]
    assert len(cliente.chamadas) == 2
    # 2a chamada: pergunta 1, resposta 1 e pergunta 2
    assert len(cliente.chamadas[1]["messages"]) == 3
```
Siga a mesma receita para cada proteção que você acrescentar: um roteiro de respostas, a ação e os `assert` sobre o que o harness fez.
:::

:::pratica
O [Caderno 10 do laboratório](#lab-l11) testa a API do Atlas do mesmo jeito, com um cliente falso escrito à mão, e mostra os eventos do streaming um por um. Depois de rodá-lo, abra `tests/test_api_workflows.py` e leia os testes de `/chat` com `revisar`: você vai reconhecer cada peça.
:::

## Rede 2: avaliações contra o modelo real

Os testes garantem que o harness faz o que deveria. As [[avaliação|avaliações]] medem se o **agente inteiro**, com o modelo de verdade, acerta. Cada caso é uma linha de [[JSONL]]:

::arquivo evals/casos.jsonl:1-3

Cada caso combina checagens: padrões que precisam aparecer na resposta, ferramentas que precisam ser usadas e, em alguns, uma [[rubrica]] para o [[LLM-juiz]]. Para rodar (gasta tokens):

```bash
uv run python evals/rodar_avaliacoes.py --k 3 --juiz
```

Com `--k 3`, cada caso roda três vezes, e o relatório mostra [[pass@k]] e [[pass^k]]. Para um agente que atende pessoas, o pass^k é o mais honesto: ele mede se o agente acerta **todas** as vezes.

## Ideias para ir além

Escolha uma e implemente seguindo a mesma ordem do projeto: ferramenta, teste offline, caso de eval.

1. **Uma ferramenta nova.** Por exemplo, `consultar_estoque`. Crie o modelo Pydantic da entrada, a função, a `Ferramenta` com as marcações certas e registre em `criar_registro`. Depois escreva um teste com o `ClienteFalso` e um caso em `casos.jsonl`.
2. **Busca na web.** Os provedores oferecem [[ferramenta de servidor|ferramentas de servidor]], que rodam na infraestrutura deles, como a busca na web da Anthropic. Copie a definição atual da documentação e acrescente à lista `tools`. O loop do Atlas já trata o `pause_turn`, que essas ferramentas podem devolver. Os resultados vêm da internet: trate-os como [[contexto não confiável]] e revise a [[Regra dos Dois]].
3. **Sessões persistentes na API.** O [módulo 18](#m18-l01) guarda as conversas em checkpoints com a `SessaoDuravel`. Use-a dentro do `criar_app`, no lugar do dicionário de sessões, e depois troque o SQLite por [[Redis]] ou [[Postgres]]. As conversas sobrevivem a reinícios e funcionam com várias cópias do servidor.
4. **Uma interface web.** Consuma `/chat/stream` no navegador com `fetch` e leia a resposta aos pedaços. O `EventSource` do navegador não serve aqui, porque só faz requisições GET, e o endpoint usa POST.
5. **Deploy na nuvem.** Publique a imagem Docker num serviço de contêineres, como Google Cloud Run, AWS App Runner, Azure Container Apps ou Fly.io. Guarde a chave no cofre de segredos do serviço.
6. **Observabilidade de verdade.** Envie os spans para uma plataforma como [[Langfuse]] ou [[Phoenix]], usando as convenções de [[OpenTelemetry]] para IA generativa.
7. **Memória por usuário.** Separe `memoria.json` por usuário e troque a busca por palavras por busca com [[embedding|embeddings]], usando o banco vetorial do [módulo 17](#m17-l01).

E, quando o seu agente tiver usuários, siga para a **Linha Laranja**: os módulos [16](#m16), [17](#m17) e [18](#m18) tratam de operar o que você construiu, do modelo treinado por você ao painel de monitoramento.

## Checklist de produção

Antes de abrir o Atlas, ou o seu agente, para usuários reais, confira:

- **Qualidade**
  - Testes offline passando no CI a cada pull request.
  - Evals com taxa mínima e pass^k nos casos críticos.
  - Casos de eval para ataques de injeção e para "não sei".
- **Versões**
  - Modelo fixado, prompts com versão e versão gravada no trace.
  - Imagem com tag e plano de rollback testado.
- **Segurança**
  - Chave no cofre de segredos, nunca no código, na imagem ou nos logs.
  - Autenticação e rate limit na API.
  - Aprovação humana para ações irreversíveis.
  - Conteúdo externo embrulhado e Regra dos Dois revisada.
- **Limites**
  - Limite de passos, orçamento por execução, `max_tokens` e timeout.
- **Dados**
  - Dados pessoais mascarados nos logs e política de retenção definida.
  - Memória e sessões separadas por usuário, fora do contêiner.
- **Operação**
  - Health check, retries e fallback configurados.
  - Traces com custo, latência e versão do prompt, e alertas para erro e gasto.

:::pratica Seu próprio agente
Escolha um problema do seu trabalho com dados que você conhece: planilhas de vendas, documentos de políticas, tickets de suporte. Copie a estrutura de pastas do Atlas, troque as ferramentas e os prompts, mantenha o núcleo e os testes. Escreva 10 casos de eval **antes** de mexer no prompt. Você vai se surpreender com quanto do Atlas se reaproveita.
:::

:::quiz
? O que os testes com o `ClienteFalso` verificam?
- Se o modelo real dá respostas corretas.
+ Se o harness (loop, ferramentas, API) faz o que deveria, dado um roteiro de respostas do modelo.
- Quanto custa cada pergunta.
> O cliente falso tira o modelo da equação. Assim o teste é rápido, gratuito e sempre dá o mesmo resultado.

? Por que o `EventSource` do navegador não serve para consumir `/chat/stream` do Atlas?
- Porque o Atlas não usa SSE.
+ Porque o `EventSource` só faz requisições GET, e o endpoint do Atlas recebe a mensagem por POST.
- Porque o `EventSource` não funciona com JSON.
> Com POST, use `fetch` e leia o corpo da resposta aos pedaços.

? Para um agente que atende clientes, qual métrica mostra melhor a confiabilidade?
- pass@k, porque basta acertar uma vez.
+ pass^k, porque mede se o agente acerta em todas as tentativas.
- O número de ferramentas usadas.
> Um cliente não vê a melhor de três tentativas; vê a que calhou. Consistência importa.
:::
