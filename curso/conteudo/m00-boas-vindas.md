---
id: m00
titulo: Boas-vindas e preparação
curto: Boas-vindas
linha: fundamentos
resumo: O que você vai construir, como o curso funciona, o mínimo de Python e o ambiente pronto para rodar o primeiro código.
objetivos:
- Entender o que é o Atlas, o agente que você vai construir
- Saber como usar o mapa, o glossário, os simuladores e os testes rápidos
- Ler e escrever o Python básico usado no curso
- Instalar as ferramentas, configurar a chave de API e rodar os testes do projeto
---

@@ licao bem-vindo | Bem-vindo: o que você vai construir | 10 min

Este é um curso de engenharia de IA: ele ensina, do zero, a construir aplicações com [[LLM|modelos de linguagem]] em nível profissional, com os [[agente|agentes de IA]] como fio condutor, do primeiro prompt ao agente em produção. Você não precisa saber nada sobre IA. Precisa só de curiosidade e de disposição para digitar alguns comandos.

No fim, você será capaz de:

- explicar como um LLM funciona, quanto custa e por que às vezes erra;
- decidir quando usar uma simples chamada, um [[workflow]] ou um agente;
- escrever um agente com [[ferramenta|ferramentas]], memória, proteções e aprovação humana;
- medir a qualidade com [[avaliação|avaliações]] em vez de "achismo";
- colocar tudo em produção com API, Docker, logs e controle de custo;
- operar o sistema no dia a dia: pipelines de dados e de modelos (MLOps), busca e custo de aplicações com LLM (RAGOps e LLMOps) e estado, aprovação e monitoramento de agentes (AgentOps).

## O projeto: Atlas, o agente do Café Aurora

Em vez de exemplos soltos, o curso inteiro constrói um único projeto. O **Café Aurora** é uma rede fictícia de três cafeterias (Centro, Jardins e Praia). O **Atlas** é o agente de pesquisa da empresa. Ele responde perguntas como esta, usando dados de verdade do projeto:

```texto title="uma conversa com o Atlas no terminal"
você> Qual loja faturou mais em março? Ela bateu a meta?
atlas>
  -> consultar_vendas(sql='SELECT loja, SUM(quantidade*preco_unitario) ...')
  -> buscar_documentos(consulta='meta mensal loja Jardins')
A Loja Jardins faturou mais em março: R$ 72.952,50 [vendas].
A meta mensal dela é R$ 110.000,00 [lojas > Loja Jardins], então ficou
em 66% da meta, cerca de R$ 37 mil abaixo.
  (3 passos, US$ 0.0412, parada: fim)
```

Repare em três coisas. O Atlas **decidiu sozinho** quais ferramentas usar. **Citou as fontes** de cada número. E mostrou **quanto custou**. Cada uma dessas capacidades é uma lição do curso.

:::conceito Agente, em uma frase
Um agente é um LLM que trabalha em loop: decide o próximo passo, usa uma ferramenta, olha o resultado e repete até terminar. O código em volta dele, chamado [[harness]], fornece as ferramentas e impõe os limites.
:::

## Como o curso está organizado

O mapa da página inicial é um mapa de metrô. São quatro linhas com quatro estações (módulos) cada, que levam você do zero ao Atlas completo, e uma quinta linha, de três estações, sobre como operar tudo isso em produção:

:::flow
Linha Azul {azul} | fundamentos: LLMs, agentes, prompts e contexto
Linha Vermelha {verm} | padrões: reflexão, ferramentas, workflows, multiagentes
Linha Amarela {amar} | engenharia: memória, harness, agentes de código, avaliações
Linha Verde {verde} | produção: observabilidade, inferência, LLMOps, projeto final
Linha Laranja {laranja} | operações: MLOps, RAGOps e LLMOps na prática, AgentOps
:::

A Linha Laranja vem depois do projeto final de propósito. Ela parte do Atlas pronto e acrescenta o que times de operação cuidam: versionar dados e modelos, medir a busca, controlar custo com cache e gateway, guardar o estado das conversas e montar um painel. Você pode terminar o curso no módulo 15 e voltar a ela quando o seu agente tiver usuários.

Cada lição segue o mesmo ritmo: **por que importa → o conceito com um desenho ou simulador → o código real → erros comuns → teste rápido**. Ao longo do texto você vai encontrar alguns tipos de caixa:

:::analogia
Compara a ideia com algo do dia a dia. Por exemplo: a janela de contexto é a mesa de trabalho do modelo, e o que não está sobre a mesa ele não vê.
:::

:::atencao
Um erro comum, um risco de segurança ou algo que custa dinheiro.
:::

:::nota2026
O que mudou recentemente e como os times fazem hoje (dezembro de 2026).
:::

**Palavras sublinhadas** são termos do glossário: toque em [[token]] para ver como funciona. O seu progresso (lições concluídas e respostas dos testes) fica salvo neste navegador.

## Aprender a escrever o código, não só a ler

A meta é que você consiga escrever o código do Atlas **sem copiar e colar**. Por isso, as lições com código têm mais três tipos de caixa:

- **Biblioteca.** Na primeira vez que uma biblioteca aparece, uma tabela diz de onde ela vem (se já vem com o Python ou se é instalada) e o que cada chamada **recebe** e **devolve**.
- **Ficha da função.** Logo depois de um trecho do Atlas, a ficha resume uma função ou classe: para que serve, o que recebe, o que devolve e os cuidados. A lição de Python, logo a seguir, mostra como ler uma.
- **Faça na mão.** Um exercício para escrever uma função parecida, sem olhar. As dicas e a solução ficam escondidas: abra só depois de tentar.

Além dos módulos, o curso tem mais duas partes:

- O **[Laboratório](#lab-l01)**: [[caderno Jupyter|cadernos Jupyter]] com as saídas gravadas, um para cada um ou dois módulos. Neles você roda o código passo a passo e escreve as funções principais, com testes que dizem se acertou. Quase tudo roda sem chave e sem custo.
- Os **apêndices**, para consulta: [Bibliotecas do curso](#ap-l04) junta as tabelas de todas as bibliotecas, e [Python que aparece no curso](#ap-l05) explica as construções de Python que surgem pelo caminho.

## De onde vem este conteúdo

:::fonte
O curso reúne e organiza o material gratuito da DeepLearning.AI: *Agentic AI* (Andrew Ng), *Agent Harness Engineering*, *Building Code Agents with smolagents*, *Building Coding Agents with Tool Execution*, cursos de memória (Letta, LangGraph, Oracle e *Context Engineering*), *Evaluating AI Agents*, *Evaluating and Improving Agentic Applications*, *Efficiently Serving LLMs* e *Fast & Efficient LLM Inference with vLLM*, além de *LLMOps* e *Automated Testing for LLMOps*. Também usa os guias públicos da Anthropic e da OpenAI, a especificação MCP, o OWASP Top 10 para aplicações agênticas e repositórios de código aberto. A lista completa está no apêndice **Referências**.
:::

:::quiz
? O que torna o Atlas um *agente*, e não apenas um chatbot?
- Ele responde em português e cita fontes.
+ Ele decide sozinho, em loop, quais ferramentas usar até concluir a tarefa.
- Ele usa o modelo mais caro disponível.
> Citar fontes e escolher bem o modelo são boas práticas, mas o que define um agente é o loop de decisão: o modelo escolhe o próximo passo (por exemplo, rodar um [[SQL]]), vê o resultado e decide de novo.

? Como o curso ensina o código?
- Com exemplos independentes para cada tema.
+ Construindo peça por peça um único projeto, o Atlas, que tem testes.
- Só com teoria, sem código.
> Todos os trechos de código vêm do mesmo projeto. Assim você vê como as peças se encaixam, e não só cada uma isolada.
:::

@@ licao python-minimo | O mínimo de Python e terminal | 35 min

Todo o código do curso é em [[Python]]. Se você nunca programou, esta lição traz o essencial para **ler** o código das próximas lições e começar a **escrever** o seu. Você não precisa decorar nada: volte aqui sempre que algo parecer estranho.

## O terminal

O [[terminal]] é uma janela onde você digita comandos. No macOS é o app *Terminal*. No Windows, use o *PowerShell* ou o *Terminal do Windows*. Os comandos do curso aparecem assim:

```bash
cd projeto-atlas        # entra na pasta do projeto
ls                      # lista os arquivos (no Windows PowerShell também funciona)
uv run pytest -q        # roda os testes do projeto
```

Tudo depois de `#` é comentário: não precisa digitar. O botão **Copiar** de cada bloco copia o código para você. Nos exercícios **Faça na mão**, porém, digite em vez de copiar: é digitando e errando que a escrita fica na mão.

## Variáveis, textos e números

```python
loja = "Jardins"                 # texto (string) entre aspas
meta = 110_000                   # número inteiro; o _ só ajuda a ler
faturamento = 72952.50           # número com casas decimais (float)
percentual = faturamento / meta * 100

print(f"{loja} fez {percentual:.0f}% da meta")   # f-string: {} insere valores
# -> Jardins fez 66% da meta
```

O `f` antes das aspas cria uma [[f-string]]: o que está entre `{ }` é calculado e entra no texto. Depois dos dois-pontos vem o formato: `:.0f` mostra o número com zero casas decimais, `:.2f` com duas. Outros formatos estão em [Python que aparece no curso](#ap-l05).

## Listas e dicionários

Uma **lista** guarda itens em ordem. Um **dicionário** guarda pares de chave e valor. As mensagens enviadas a um LLM são exatamente uma lista de dicionários:

```python
lojas = ["Centro", "Jardins", "Praia"]           # lista
print(lojas[0])                                  # -> Centro (começa no 0)

mensagem = {"role": "user", "content": "Oi!"}    # dicionário
print(mensagem["content"])                       # -> Oi!
print(mensagem.get("nome", "sem nome"))          # -> sem nome (.get devolve o padrão se a chave não existe)

mensagens = [mensagem]                           # lista de dicionários
mensagens.append({"role": "assistant", "content": "Olá! Como posso ajudar?"})
print(len(mensagens))                            # -> 2
```

`mensagem["nome"]` daria erro (`KeyError`), porque a chave não existe. `mensagem.get("nome", padrão)` devolve o padrão em vez de quebrar. Você vai ver muito esse `.get` no curso, por exemplo para ler variáveis de ambiente.

## Funções

Uma função é um bloco de código com nome, que **recebe** entradas e **devolve** um resultado. O curso está cheio delas, então vale aprender a ler a primeira linha, a [[assinatura]]. Ela diz quase tudo o que você precisa para usar a função, sem ler o resto:

```python
def variacao_percentual(antes: float, depois: float, casas: int = 1) -> float:
    """Diferença percentual entre dois valores, arredondada."""   # docstring: explica a função
    return round((depois - antes) / antes * 100, casas)
```

| Pedaço | No exemplo | O que diz |
|---|---|---|
| `def` e o nome | `def variacao_percentual` | "vou criar uma função com este nome" |
| Parâmetros | `antes: float, depois: float` | o que ela recebe. Cada parâmetro tem um nome e, depois dos dois-pontos, uma [[dica de tipo]] |
| Valor padrão | `casas: int = 1` | parâmetro opcional: se você não passar nada, ele vale `1` |
| Retorno | `-> float` | o tipo do que ela devolve |
| [[Docstring]] | `"""Diferença..."""` | um texto que explica a função, logo abaixo da assinatura |
| `return` | `return round(...)` | devolve o valor e encerra a função |

As dicas de tipo não mudam o que o Python faz: ele não confere os tipos sozinho. Elas servem para você, para o editor e para bibliotecas como o Pydantic, que as usa para validar dados e gerar os esquemas das ferramentas. `str | None` quer dizer "um texto ou nada"; o módulo 1 mostra os outros tipos que aparecem no curso.

### Chamando a função: por posição ou por nome

Você pode passar os [[argumento|argumentos]] na ordem dos parâmetros ou pelo nome de cada um:

```python
variacao_percentual(160545.5, 178415.0)                # por posição -> 11.1
variacao_percentual(160545.5, 178415.0, 2)             # troca o padrão -> 11.13
variacao_percentual(antes=160545.5, depois=178415.0)   # por nome: a ordem não importa -> 11.1
variacao_percentual(160545.5, 178415.0, casas=0)       # misturado: posição primeiro, nome depois -> 11.0
```

Passar pelo nome deixa a chamada fácil de ler. É o que você vai ver no SDK do Claude: `client.messages.create(model=..., max_tokens=..., messages=...)`. Algumas funções até **exigem** o nome: um `*` sozinho na assinatura, como em `def create(self, *, on_text=None)`, quer dizer que os parâmetros depois dele só podem ser passados por nome.

### `return` não é `print`

`print` **mostra** um valor na tela. `return` **devolve** o valor para quem chamou a função, que pode guardá-lo numa variável e usar depois. Uma função sem `return` devolve `None`, o "nada" do Python:

```python
def dobro_que_so_mostra(x: int):
    print(x * 2)          # mostra, mas não devolve

def dobro(x: int) -> int:
    return x * 2          # devolve

a = dobro_que_so_mostra(5)   # aparece 10 na tela...
print(a)                     # -> None: nada voltou
b = dobro(5)
print(b + 1)                 # -> 11
```

É o erro mais comum de quem começa: a função parece funcionar, porque o valor aparece na tela, mas quem a chamou recebe `None`.

### Fichas de função

As funções principais do Atlas ganham, ao longo do curso, uma **ficha** como esta. Ela é a assinatura explicada em português:

:::funcao def variacao_percentual(antes: float, depois: float, casas: int = 1) -> float
Para que serve: Diz quanto um valor subiu ou caiu em relação a outro, em porcentagem.
Recebe:
- `antes`: o valor de referência (`float`). Não pode ser zero.
- `depois`: o valor novo (`float`).
- `casas`: quantas casas decimais manter (`int`, padrão `1`).
Devolve: a variação em porcentagem (`float`). Negativa se o valor caiu.
Levanta: `ZeroDivisionError` se `antes` for zero.
Exemplo:
```python
variacao_percentual(100, 125)    # 25.0
variacao_percentual(100, 80)     # -20.0
```
:::

O campo **Levanta** lista os erros que a função pode provocar; você vai ver como tratá-los mais abaixo, em `try` e `except`.

:::exercicio Percentual da meta
Escreva `percentual_da_meta(faturamento: float, meta: float, casas: int = 0) -> float`:

- **Recebe** o faturamento e a meta da loja (`float`) e quantas casas decimais manter (`int`, padrão `0`).
- **Devolve** quanto o faturamento representa da meta, em porcentagem (`float`), arredondado.
- Tem uma docstring de uma linha.

Para conferir: `percentual_da_meta(72952.50, 110000)` devolve `66.0` e `percentual_da_meta(72952.50, 110000, casas=1)` devolve `66.3`.
??? Dica
A conta é `faturamento / meta * 100`. A função `round(valor, casas)`, que vem com o Python, arredonda para o número de casas pedido. E não esqueça o `return`.
??? Solução
```python
def percentual_da_meta(faturamento: float, meta: float, casas: int = 0) -> float:
    """Quanto o faturamento representa da meta, em porcentagem."""
    return round(faturamento / meta * 100, casas)

print(percentual_da_meta(72952.50, 110000))            # 66.0
print(percentual_da_meta(72952.50, 110000, casas=1))   # 66.3
```
:::

## Repetição e decisão

```python
for loja in lojas:
    if loja == "Praia":
        print(loja, "abre até 18h no domingo")
    else:
        print(loja, "abre até 14h no domingo")
```

**A indentação importa**: em Python, o recuo (4 espaços) define o que está dentro do `for` e do `if`.

:::conceito Duas formas curtas que aparecem muito
**Montar uma lista num passo só.** `[l.upper() for l in lojas if l != "Praia"]` percorre `lojas`, pula a Praia e devolve `["CENTRO", "JARDINS"]`. É um `for` com `if` e `append`, escrito numa linha. O nome técnico é *list comprehension*. Com parênteses em vez de colchetes, dentro de uma função, os itens são gerados um por vez: `"".join(b.text for b in blocos if b.type == "text")` cola os textos de uma resposta do modelo.

**Abrir um dicionário em argumentos.** Se `pedido = {"model": "claude-opus-5-5", "max_tokens": 1000}`, então `create(**pedido)` é o mesmo que `create(model="claude-opus-5-5", max_tokens=1000)`. Os dois asteriscos transformam cada chave num argumento por nome.

As duas estão explicadas com mais exemplos em [Python que aparece no curso](#ap-l05).
:::

## Classes e dataclasses

Uma **classe** é um molde para criar objetos que juntam dados e funções. Um objeto guarda os dados em **atributos** (`v.loja`) e as funções dele se chamam **métodos** (`mensagens.append(...)` é um método da lista). No curso você vai ver muito `@dataclass`, um atalho para classes que guardam dados, e `BaseModel` do [[Pydantic]], que também **valida** os dados:

```python
from dataclasses import dataclass
from pydantic import BaseModel

@dataclass
class Venda:
    loja: str
    total: float

v = Venda(loja="Centro", total=63598.0)
print(v.loja)                     # -> Centro

class Pergunta(BaseModel):        # Pydantic confere os tipos
    texto: str
    limite: int = 3               # valor padrão

Pergunta(texto="vendas de março", limite="muitos")   # erro: limite precisa ser número
```

A linha `@dataclass`, colada em cima da classe, é um **decorador**: ele recebe a classe e a devolve com um construtor pronto, então `Venda(loja=..., total=...)` funciona sem você escrever mais nada. O `dataclasses` vem com o Python e o Pydantic é instalado pelo `uv sync`. O módulo 5 detalha os dois, e as tabelas ficam em [Bibliotecas do curso](#ap-l04).

## Erros: try e except

Programas que falam com a internet falham às vezes. `try`/`except` captura o erro para que o programa siga em frente:

```python
try:
    resultado = 10 / 0
except ZeroDivisionError as erro:
    print("Não deu:", erro)       # o programa continua
```

O harness do Atlas usa muito esse padrão: quando uma ferramenta falha, o erro vira **texto** que o modelo lê e pode corrigir.

O contrário de capturar é **levantar** um erro, com `raise`. Uma função faz isso quando recebe algo que não consegue tratar:

```python
def preco(produto: str) -> float:
    cardapio = {"espresso": 7.0, "cappuccino": 12.5}
    if produto not in cardapio:
        raise ValueError(f"Produto não encontrado: {produto}")   # interrompe a função
    return cardapio[produto]
```

Quem chama `preco("chá")` sem `try` vê o programa parar com essa mensagem. Quem chama dentro de um `try` com `except ValueError` decide o que fazer. Nas fichas, esses erros aparecem no campo **Levanta**.

## Blocos `with`

```python
with open("notas.txt", encoding="utf-8") as arquivo:
    texto = arquivo.read()
# aqui o arquivo já foi fechado, mesmo que a leitura tivesse dado erro
```

O `with` abre um recurso e garante que ele seja fechado no fim do bloco, mesmo se der erro. Você vai vê-lo no streaming de respostas e nos registros do Atlas (`with self.tracer.span(...)`).

## Importar bibliotecas

Uma biblioteca é código pronto que você traz para o seu programa. Algumas vêm com o Python: são a [[biblioteca padrão]]. Outras são instaladas pelo `uv sync`, que lê a lista no arquivo `pyproject.toml`.

```python
import json                        # biblioteca que já vem com o Python
from pathlib import Path           # importa só uma parte
import anthropic                   # biblioteca instalada (o SDK do Claude)
```

`import json` traz a biblioteca inteira, e você escreve `json.dumps(...)`. `from pathlib import Path` traz só o `Path`, que você usa direto, sem prefixo. Duas bibliotecas padrão aparecem desde cedo no Atlas:

:::biblioteca json (vem com o Python)
Converte objetos Python (dicionários, listas, textos, números, `True`, `False`, `None`) em texto no formato [[JSON]], e o texto de volta em objetos. É o formato da API, dos arquivos de memória do Atlas e dos registros de cada execução.

| Chamada | Recebe | Devolve |
|---|---|---|
| `json.dumps(objeto, ensure_ascii=False, indent=2)` | um objeto Python. Opcionais: `ensure_ascii=False` mantém os acentos; `indent=2` quebra linhas e recua 2 espaços | um `str` em JSON |
| `json.loads(texto)` | um `str` em JSON | o objeto Python (`dict`, `list`...) |
:::

:::biblioteca pathlib (vem com o Python)
Representa caminhos de arquivos e pastas como objetos `Path`, que funcionam do mesmo jeito no macOS, no Linux e no Windows. O Atlas usa `Path` para achar os dados, os documentos, os relatórios e os registros.

| Chamada | Recebe | Devolve |
|---|---|---|
| `Path("data")` | um caminho em texto | um `Path` |
| `pasta / "vendas.csv"` | um `Path` e um nome | um `Path` novo, com o nome no fim (o `/` junta pedaços de caminho) |
| `caminho.read_text(encoding="utf-8")` | a codificação do arquivo (use sempre `"utf-8"`) | o conteúdo do arquivo (`str`) |
| `caminho.write_text(texto, encoding="utf-8")` | o texto e a codificação | o número de caracteres gravados. Cria o arquivo ou substitui o que havia |
| `caminho.exists()` | nada | `True` se o arquivo ou a pasta existe |
| `pasta.mkdir(parents=True, exist_ok=True)` | `parents`: cria também as pastas de cima; `exist_ok`: não reclama se já existe | `None` |
| `pasta.glob("*.md")` | um padrão, em que `*` vale qualquer texto | os caminhos que combinam, um por vez |
| `caminho.name` e `caminho.stem` | nada (são atributos, sem parênteses) | o nome com extensão (`"vendas.csv"`) e sem (`"vendas"`) |
| `Path(__file__).resolve().parents[2]` | `__file__` é o caminho do próprio arquivo `.py` | `resolve()` completa o caminho; `parents[0]` é a pasta do arquivo, `parents[1]` a de cima, `parents[2]` a de cima dessa |
:::

:::exercicio Salve e leia uma conversa
Escreva duas funções:

- `salvar_conversa(mensagens: list[dict], caminho: Path) -> None`: **recebe** a lista de mensagens e o caminho do arquivo e grava a lista em JSON, com acentos e recuo de 2 espaços. Não devolve nada.
- `carregar_conversa(caminho: Path) -> list[dict]`: **recebe** o caminho e **devolve** a lista lida do arquivo, ou uma lista vazia se o arquivo não existir.

Para conferir: salve `[{"role": "user", "content": "Tem café sem açúcar?"}]` em `Path("conversa.json")`, carregue de volta e compare com `==`. Abra o arquivo no editor e veja os acentos. Depois carregue `Path("nao_existe.json")`: deve vir `[]`.
??? Dica 1: gravar
Transforme a lista em texto com `json.dumps(...)` e grave o texto com `caminho.write_text(...)`. Os dois recebem argumentos por nome: `ensure_ascii`, `indent` e `encoding`.
??? Dica 2: ler
Comece com `if not caminho.exists(): return []`. Depois leia o texto com `read_text` e converta com `json.loads`.
??? Solução
```python
import json
from pathlib import Path

def salvar_conversa(mensagens: list[dict], caminho: Path) -> None:
    """Grava as mensagens num arquivo JSON legível."""
    caminho.write_text(json.dumps(mensagens, ensure_ascii=False, indent=2), encoding="utf-8")

def carregar_conversa(caminho: Path) -> list[dict]:
    """Lê as mensagens de um arquivo JSON. Lista vazia se o arquivo não existe."""
    if not caminho.exists():
        return []
    return json.loads(caminho.read_text(encoding="utf-8"))

conversa = [{"role": "user", "content": "Tem café sem açúcar?"}]
salvar_conversa(conversa, Path("conversa.json"))
print(carregar_conversa(Path("conversa.json")) == conversa)   # True
print(carregar_conversa(Path("nao_existe.json")))             # []
```
A memória do Atlas (`memoria.py`, módulo 8) grava e lê o que aprende exatamente assim.
:::

:::dica Não decore, consulte
Ninguém programa de memória. Quando encontrar algo novo, leia o comentário ao lado, procure o termo no glossário, consulte os apêndices [Bibliotecas do curso](#ap-l04) e [Python que aparece no curso](#ap-l05) ou pergunte a um assistente de IA: "explique linha por linha este código Python".
:::

:::quiz
? Em `mensagens = [{"role": "user", "content": "Oi"}]`, o que é `mensagens`?
- Um dicionário com uma lista dentro.
+ Uma lista com um dicionário dentro.
- Uma função.
> Os colchetes `[ ]` criam uma lista; as chaves `{ }` criam um dicionário. A API de LLMs recebe justamente uma lista de mensagens, e cada mensagem é um dicionário com `role` e `content`.

? Por que o recuo (indentação) importa em Python?
- É só estética, para o código ficar bonito.
+ Ele define quais linhas estão dentro de um `if`, `for`, função ou classe.
- Ele deixa o código mais rápido.
> Em Python, o recuo faz parte da sintaxe. Recuar errado muda o que o programa faz, ou causa erro.
:::

@@ licao ambiente | Preparando o ambiente | 15 min

Nesta lição você deixa o computador pronto para rodar o Atlas. São cinco passos. Os testes do projeto rodam **sem chave de API e sem custo**, então você já confere que tudo funciona antes de gastar um centavo.

:::steps
--- Instale o uv
O [[uv]] instala o Python certo, cria o [[ambiente virtual]] e baixa as bibliotecas com um comando.

```bash title="macOS e Linux"
curl -LsSf https://astral.sh/uv/install.sh | sh
```

```bash title="Windows (PowerShell)"
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Feche e abra o terminal de novo, depois confira com `uv --version`.
--- Pegue o projeto Atlas
Se você recebeu a pasta `projeto-atlas` junto com este curso, use-a. Se não, abra a página **Projeto** (no menu do topo), clique em **Copiar script que cria o projeto**, cole o texto em um arquivo `criar_projeto.py` e rode:

```bash
uv run python criar_projeto.py
cd projeto-atlas
```

O `uv run python` usa o Python que o uv instala. O comando `python` sozinho pode não existir no seu computador.
--- Instale as dependências
```bash
uv sync --all-extras
```

O uv lê o `pyproject.toml`, instala o Python 3.11 ou mais novo se precisar e cria a pasta `.venv` com tudo dentro.
--- Rode os testes
```bash
uv run pytest -q
```

Você deve ver algo como `90 passed`. O número exato cresce quando o projeto ganha testes; o que importa é não aparecer `failed`. Os testes usam um **cliente falso** que imita o modelo, por isso não precisam de internet nem de chave.
--- Configure a chave de API (quando for usar o modelo de verdade)
Este passo é opcional para começar: tudo o que os quatro passos acima fizeram roda sem chave, e a lição seguinte mostra como estudar o curso inteiro gastando zero ou quase zero. Quando quiser conversar com o modelo de verdade:

1. Crie uma conta em `platform.claude.com`, a plataforma de desenvolvedores da Anthropic. É uma conta separada da do aplicativo Claude: uma assinatura do aplicativo **não** inclui uso da API.
2. Na área de cobrança (*Billing*), adicione créditos. A API é pré-paga: você compra um valor, e cada chamada desconta desse saldo. US$ 5 dão para o curso inteiro com folga se você seguir as dicas da próxima lição.
3. Ainda na cobrança, defina um **limite de gasto mensal** baixo, por exemplo US$ 10, e deixe a recarga automática desligada. Assim, o pior que pode acontecer é o saldo acabar.
4. Em `platform.claude.com/settings/keys`, clique em criar chave, dê um nome (por exemplo, `curso-atlas`) e **copie a [[chave de API]] na hora**: ela começa com `sk-ant-` e só aparece inteira uma vez.

Depois, de dentro de `projeto-atlas/`:

```bash
cp .env.example .env
```

Abra o `.env` em um editor de texto e cole a chave:

```bash title=".env"
ANTHROPIC_API_KEY=sk-ant-...
```

Não ponha aspas nem espaços em volta do `=`. Teste com o primeiro exemplo, que faz uma pergunta curta e custa uma fração de centavo:

```bash
uv run python exemplos/01_primeira_chamada.py
```

Se der erro, a mensagem costuma dizer o que foi:

| Erro | Causa mais comum | O que fazer |
|---|---|---|
| `Could not resolve authentication method` | o `.env` não existe, está em outra pasta ou a linha tem outro nome | confira que o arquivo se chama `.env`, fica em `projeto-atlas/` e tem `ANTHROPIC_API_KEY=` |
| `401` (`authentication_error`) | chave copiada pela metade ou revogada | gere outra chave e cole de novo |
| `400` com *credit balance is too low* | conta sem créditos | adicione créditos na área de cobrança |
| `429` (`rate_limit_error`) | muitos pedidos em pouco tempo; contas novas têm limites baixos | espere um minuto e tente de novo |
| `404` (`not_found_error`) com o nome do modelo | a sua conta não tem acesso àquele modelo, ou o nome mudou | troque o nome do modelo por um da lista da sua conta: no exemplo, na linha `model=` do arquivo; no Atlas, com `ATLAS_MODELO=...` no `.env` |

Para conversar com o Atlas completo, rode `uv run atlas`. Digite `/sair` para encerrar.
:::

:::atencao Proteja a chave
A chave é como o cartão de crédito da sua conta. **Nunca** a coloque no código, em prints de tela ou no git. O arquivo `.gitignore` do projeto já impede que o `.env` vá para o repositório. Se a chave vazar, revogue-a no console e gere outra.
:::

## Quanto vou gastar?

Pouco, e pode ser nada. Uma pergunta ao Atlas custa entre 2 e 8 centavos de dólar com o modelo mais capaz. Os exemplos das lições custam frações de centavo. O mais caro é rodar a bateria completa de avaliações (cerca de US$ 1 a 3). O comando `/custo` do Atlas mostra o gasto real, e o limite mensal no console é a sua rede de segurança.

A [próxima lição](#m00-l04) mostra os três jeitos de estudar: sem chave nenhuma, com um modelo aberto e gratuito, ou com a chave paga gastando o mínimo.

## Os cadernos do Laboratório

Os [[caderno Jupyter|cadernos Jupyter]] do Laboratório ficam em `notebooks/` e precisam de um grupo extra de dependências. Para instalar tudo de uma vez:

```bash
uv sync --all-extras --group notebooks
```

O passo a passo para abrir e rodar está em [Como usar os cadernos](#lab-l01). Os cadernos também rodam sem chave: só as células marcadas com `# chama o modelo` usam a API.

## A estrutura de pastas

Vale olhar a árvore uma vez agora. Cada módulo acrescenta peças a ela, e o módulo 15 percorre tudo de novo.

:::tree
projeto-atlas/
  pyproject.toml          # dependências e o comando "atlas"
  .env.example            # modelo do .env (a chave fica só no .env)
  AGENTS.md               # instruções para agentes de código
  data/
    docs/                 # base de conhecimento em Markdown
    vendas.csv            # vendas de jan a jun de 2026
  src/atlas/
    config.py             # configurações (módulo 1)
    llm.py                # cliente do modelo e preços (módulo 1)
    prompts/              # prompts versionados (módulo 3)
    tools/                # ferramentas (módulo 5)
    agente.py             # o loop do agente (módulo 5)
    guardrails.py         # proteções (módulo 9)
    memoria.py            # memória de longo prazo (módulo 8)
    api.py                # API HTTP (módulo 14)
  tests/                  # testes offline
  evals/                  # avaliações (módulo 11)
  exemplos/               # 12 scripts curtos, um por conceito
  notebooks/              # cadernos Jupyter do Laboratório
  mlops/                  # mini-projeto de MLOps (módulo 16)
:::

:::dica Use um editor de código
Abra a pasta no **VS Code** (ou em outro editor). Ele colore o código, mostra erros e tem um terminal embutido. Assistentes de código como o Claude Code também funcionam direto na pasta e leem o `AGENTS.md`.
:::

:::quiz
? Por que os testes do projeto rodam sem chave de API?
- Porque o Atlas não usa um LLM.
+ Porque usam um cliente falso que devolve respostas prontas, imitando o modelo.
- Porque a Anthropic oferece chamadas grátis para testes.
> Testes com um cliente falso são rápidos, gratuitos e sempre dão o mesmo resultado. A qualidade das respostas do modelo de verdade é medida à parte, com avaliações (módulo 11).

? Onde a chave de API deve ficar?
- No código, para não esquecer.
- No README, para o time saber.
+ No arquivo `.env`, que o git ignora.
> O `.env` fica só na sua máquina. No servidor, a chave vem de uma variável de ambiente ou de um cofre de segredos.
:::

@@ licao custo-zero | Estudar sem gastar: sem chave, com modelo gratuito ou gastando pouco | 18 min

Os modelos Claude que o curso usa são pagos por uso. Isso não precisa travar ninguém: a maior parte do curso roda sem chamar modelo nenhum, e o Atlas também funciona com modelos abertos e gratuitos. Esta lição mostra os três níveis, do mais barato ao mais completo, para você escolher como estudar.

:::flow
Nível 0 · sem chave {verde} | testes, cadernos, exercícios, simuladores e a Linha Laranja quase inteira
Nível 1 · modelo gratuito {azul} | o Atlas conversando com um modelo aberto, no seu computador ou na nuvem
Nível 2 · chave paga, gasto mínimo {amar} | os modelos Claude, com o modelo pequeno e limites de gasto
:::

Você pode misturar: estudar no nível 0, experimentar no nível 1 e usar o nível 2 só nas lições em que a qualidade do modelo importa (avaliações e multiagentes, por exemplo).

## Nível 0: o que roda sem chave nenhuma

O curso foi escrito para isso. No lugar do modelo entra um [[cliente falso]], que devolve respostas roteirizadas com os mesmos tipos do SDK. O seu código não percebe a diferença.

| O quê | Comando (de dentro de `projeto-atlas/`) |
|---|---|
| Todos os testes do Atlas | `uv run pytest -q` |
| Os cadernos do Laboratório (menos as células `# chama o modelo`) | `uv run --group notebooks jupyter lab notebooks/` |
| Os exercícios "faça na mão" e os testes rápidos de cada lição | nesta página e no seu editor |
| Os simuladores (loop do agente, custo, latência, avaliações) | nesta página |
| A avaliação da busca nos documentos (módulo 17) | `uv run python evals/avaliar_busca.py` |
| O painel de monitoramento (módulo 18) | `uv run python -m atlas.painel` |
| O mini-projeto de MLOps inteiro (módulo 16) | `cd mlops && uv sync && uv run pytest -q` |

O que **não** dá para fazer sem um modelo é conversar com o Atlas e rodar as avaliações de qualidade do módulo 11, porque as duas coisas dependem de respostas de verdade. Para isso servem os níveis 1 e 2.

## Nível 1: um modelo aberto e gratuito

Alguns servidores aceitam o **mesmo formato de mensagens** da API da Anthropic. Como o formato é igual, o SDK é o mesmo: muda só o endereço para onde o pedido vai e o nome do modelo. O Atlas tem um cliente pronto para isso, e você o liga com duas linhas no `.env`.

:::cols
**Ollama: no seu computador**

O [[Ollama]] baixa e roda [[modelo aberto|modelos abertos]] na sua máquina. Não precisa de conta, funciona sem internet depois do download e os seus dados não saem do computador. O preço é o hardware: o modelo precisa caber na memória, e a resposta é mais lenta que a de um serviço na nuvem.
|||
**OpenRouter: na nuvem**

O OpenRouter é um serviço que dá acesso a muitos modelos com uma conta só. Alguns são gratuitos, com limite de pedidos por dia. Serve para quem não consegue rodar um modelo local. O preço é a privacidade: o texto sai do seu computador, então não envie dados sensíveis.
:::

:::steps
--- Caminho A: Ollama
Instale o Ollama pelo site oficial (`ollama.com`) e baixe um modelo que saiba usar [[ferramenta|ferramentas]]. O curso usa o mesmo modelo do [módulo 13](#m13-l05):

```bash
ollama pull qwen3:8b
```

O download tem alguns gigabytes. Um modelo com mais parâmetros segue melhor as instruções e pede mais memória; veja o tamanho de cada um na página do modelo e escolha um que caiba com folga na memória do seu computador.

Depois, acrescente ao `.env` do projeto:

```bash title=".env"
ATLAS_BASE_URL=http://localhost:11434
ATLAS_MODELO_ABERTO=qwen3:8b
```
--- Caminho B: OpenRouter
Crie uma conta em `openrouter.ai`, gere uma chave e escolha, na lista de modelos, um que seja gratuito e aceite ferramentas (*tools*). A lista muda com frequência, e os modelos gratuitos costumam ter o nome terminado em `:free`. No `.env`:

```bash title=".env"
ATLAS_BASE_URL=https://openrouter.ai/api
ATLAS_MODELO_ABERTO=nome-do-modelo-que-voce-escolheu:free
ATLAS_CHAVE_ABERTA=a-chave-do-openrouter
```
--- Converse com o Atlas
```bash
uv run atlas "Qual é a política de reembolso?"
```

O Atlas inteiro passa a usar o modelo aberto: o agente, o roteador, o crítico, a equipe e o juiz das avaliações. O custo mostrado no fim é `US$ 0.0000`.
--- Para voltar aos modelos Claude
Apague a linha `ATLAS_BASE_URL` do `.env`, ou ponha um `#` no começo dela. Sem essa variável, o Atlas usa a chave da Anthropic, como no resto do curso.
:::

:::atencao O que esperar de um modelo aberto pequeno
- **Erra mais com ferramentas.** Pode esquecer de buscar, inventar um argumento ou parar no meio. É um ótimo jeito de ver os guardrails do Atlas trabalhando (limite de passos, validação dos argumentos, erros que voltam para o modelo), e um péssimo jeito de julgar a arquitetura.
- **É mais lento**, principalmente sem placa de vídeo. Uma pergunta com três ferramentas pode levar minutos.
- **Não tem os recursos dos modelos Claude**: [[prompt caching]], controle de [[esforço]] e o [[fallback]] de recusa. O cliente gratuito tira esses parâmetros do pedido.
- **Não compare números entre modelos.** A taxa de acerto das avaliações com um modelo aberto de 8 bilhões de parâmetros não diz nada sobre a taxa com o Opus. Compare sempre o mesmo modelo antes e depois de uma mudança.
:::

### Como o modo gratuito funciona por dentro

A [[fábrica]] do Atlas pede o cliente a uma função que olha o ambiente:

::arquivo src/atlas/llm_aberto.py#criar_cliente

:::funcao def criar_cliente(settings: Settings) -> Cliente
Para que serve: Escolhe quem vai falar com o modelo: o cliente pago, dos modelos Claude, ou o gratuito.
Recebe: `settings`, a configuração do Atlas.
Devolve: um `ModelClient` (módulo 1) quando `ATLAS_BASE_URL` não existe, ou um `ClienteAberto` quando existe. Os dois têm os mesmos métodos, `create` e `parse`, então o resto do Atlas não muda.
Levanta: `RuntimeError` se `ATLAS_BASE_URL` existe e `ATLAS_MODELO_ABERTO` não.
Usa: `os.environ.get(nome, "")`, que lê uma [[variável de ambiente]] e devolve texto vazio se ela não existir. O `.env` já foi carregado antes por `Settings.do_ambiente()`.
:::

O `ClienteAberto` faz três adaptações. A primeira é tirar do pedido o que só os modelos Claude entendem:

::arquivo src/atlas/llm_aberto.py#limpar

A segunda é a [[saída estruturada]]. Nos modelos Claude, a API garante que a resposta segue o esquema. Num servidor qualquer não há essa garantia, então o cliente pede o JSON no prompt, confere com o [[Pydantic]] e, se vier errado, devolve o erro ao modelo para ele corrigir. É a [[reflexão]] com [[feedback externo]] do módulo 4, usada como peça de infraestrutura:

::arquivo src/atlas/llm_aberto.py#ClienteAberto.parse

A terceira é o preço: o cliente registra o modelo aberto na tabela de preços com valor zero, e por isso o [[orçamento]] e o `/custo` marcam zero.

:::atencao A sua chave da Anthropic não vai para outro servidor
O `ClienteAberto` cria o SDK com `auth_token=` explícito. Com uma credencial explícita, o SDK **não lê** a variável `ANTHROPIC_API_KEY`. Isso importa no caminho B: sem esse cuidado, a sua chave paga seria enviada ao OpenRouter em todo pedido. O teste `test_a_chave_da_anthropic_nunca_vai_para_outro_servidor`, em `tests/test_llm_aberto.py`, confere os cabeçalhos de um pedido e garante que isso continue assim.
:::

Os scripts da pasta `exemplos/` e as células `# chama o modelo` dos cadernos 1 a 3 chamam os modelos Claude pelo nome e usam recursos próprios deles, então não passam por esse cliente. No modo gratuito, use o Atlas (`uv run atlas`), a API e as avaliações.

## Nível 2: a chave paga, gastando o mínimo

O que encarece um agente é o modelo grande repetido em muitos passos. As quatro alavancas abaixo cortam a conta sem mudar o que você aprende.

| Alavanca | Como ligar | Efeito |
|---|---|---|
| Usar o modelo pequeno em tudo | no `.env`: `ATLAS_MODELO=claude-haiku-5-5` e `ATLAS_MODELO_JUIZ=claude-haiku-5-5` | o token do Haiku 5.5 custa 40 vezes menos que o do Opus 5.5 |
| Pensar menos | no `.env`: `ATLAS_ESFORCO=low` | menos tokens de raciocínio por passo |
| Um teto por pergunta | no `.env`: `ATLAS_ORCAMENTO_USD=0.05` | o agente para de chamar o modelo quando o gasto da pergunta chega a 5 centavos (a última chamada pode passar um pouco) |
| Avaliar um caso por vez | `uv run python evals/rodar_avaliacoes.py --filtro reembolso` | em vez dos 12 casos, só os que têm esse texto no id |

Com o Haiku, uma pergunta ao Atlas sai por uma fração de centavo, e o curso inteiro cabe em poucos dólares. Quando uma lição pedir para comparar modelos, volte ao Opus só naquele trecho.

Três hábitos completam a proteção:

- **Limite mensal no console**, como no passo 5 da lição anterior. É a única trava que funciona mesmo se o seu código tiver um erro.
- **`/custo` no chat do Atlas**, para ver o gasto da sessão.
- **Testes primeiro.** Antes de gastar uma chamada, confira a mudança com `uv run pytest -q`. Um erro de digitação descoberto pelo modelo custa dinheiro; descoberto pelo teste, não custa nada.

:::nota2026
Em 2026 vários servidores passaram a aceitar o formato de mensagens da Anthropic, além do formato compatível com OpenAI que o [módulo 13](#m13-l05) apresenta. O motivo foram os agentes de código: quem usa um agente feito para os modelos Claude queria poder apontá-lo para outro modelo. Para você, a consequência prática é que trocar de modelo virou uma mudança de configuração, e não uma reescrita. A qualidade, essa, continua sendo medida com as suas avaliações.
:::

## Erros comuns

- **Deixar `ATLAS_BASE_URL` ligado e esquecer.** Semanas depois, o agente "piorou" e ninguém lembra que o modelo é outro. Olhe o campo `modelo` do [[trace]]: ele diz quem respondeu de verdade.
- **Julgar o agente pelo modelo pequeno.** Se o Atlas erra com um modelo aberto de poucos gigabytes, teste a mesma pergunta com um modelo maior antes de mexer no prompt.
- **Mandar dados reais para um serviço gratuito.** Serviços gratuitos costumam poder usar o que você envia. Os dados do Café Aurora são fictícios; os da sua empresa, não.
- **Rodar as avaliações completas a cada mudança.** Use `--filtro` enquanto ajusta e rode tudo só antes de dar o trabalho por terminado.

:::quiz
? Você quer estudar o loop do agente, mas ainda não tem chave nem modelo instalado. O que dá para fazer?
- Nada: sem modelo, o código do Atlas não roda.
+ Rodar os testes e os cadernos, que usam um cliente falso no lugar do modelo.
- Só ler as lições, porque os exercícios chamam a API.
> O cliente falso devolve respostas roteirizadas com os mesmos tipos do SDK. O loop, as ferramentas, os guardrails e os traces rodam de verdade, sem custo.

? O que muda no Atlas quando você define `ATLAS_BASE_URL` e `ATLAS_MODELO_ABERTO` no `.env`?
- O código do agente é trocado por outro, mais simples.
+ A fábrica passa a entregar um cliente que manda os pedidos para aquele servidor e aquele modelo; o resto do Atlas continua igual.
- Os testes passam a chamar o modelo aberto.
> O agente só conhece o protocolo `Cliente`, com `create` e `parse`. Trocar a peça que implementa esse protocolo é o que a injeção de dependências permite.

? Por que não faz sentido comparar a taxa de acerto das avaliações com um modelo aberto pequeno e com o Opus?
- Porque o modelo aberto não roda avaliações.
+ Porque são modelos de capacidades muito diferentes; a comparação útil é o mesmo modelo, antes e depois de uma mudança sua.
- Porque as avaliações só funcionam com a chave paga.
> Avaliações medem o sistema inteiro: modelo mais harness. Para saber se a sua mudança ajudou, mantenha o modelo fixo.
:::
