---
id: m01
titulo: Fundamentos de LLMs
curto: LLMs
linha: fundamentos
resumo: Como um modelo de linguagem funciona, o que são tokens e contexto, como chamar a API, quanto custa e como receber dados estruturados.
objetivos:
- Explicar a previsão do próximo token e por que o modelo pode alucinar
- Calcular tokens, tamanho de contexto e custo de uma chamada
- Fazer a primeira chamada, uma conversa de vários turnos e streaming
- Escolher modelo e nível de esforço para cada tarefa
- Receber respostas como objetos Python validados
---

@@ licao o-que-e-llm | O que é um LLM | 12 min

Antes de construir agentes, vale entender a peça central: o [[LLM]]. Saber como ele funciona por dentro explica quase tudo o que vem depois: por que ele erra, por que precisa de ferramentas, por que tudo é medido em tokens.

## Um autocompletar gigante

Um LLM faz uma única coisa: dado um texto, **prevê qual pedaço vem a seguir**. Para escrever uma resposta inteira, ele repete esse passo muitas vezes, sempre acrescentando o pedaço previsto ao texto.

:::flow loop
Texto de entrada | "O café do Atlas é"
Tokens | o texto vira pedaços numerados
Modelo | calcula a chance de cada próximo pedaço
Escolha | sorteia um entre os mais prováveis: " forte"
:::

:::analogia
É o autocompletar do teclado do celular, mas treinado com uma parte enorme da internet, de livros e de código, e com bilhões de [[parâmetros]] em vez de alguns milhares. A diferença de escala é tão grande que surgem capacidades novas: resumir, traduzir, programar, raciocinar em etapas.
:::

## Como ele aprende

O [[treinamento]] acontece em duas grandes fases:

1. **Pré-treinamento.** O modelo lê trilhões de [[token|tokens]] tentando prever o próximo, e ajusta seus parâmetros a cada erro. Assim aprende língua, fatos e padrões de raciocínio.
2. **Pós-treinamento.** Com exemplos e avaliações humanas, ele aprende a seguir instruções, conversar, usar ferramentas e recusar pedidos perigosos.

Depois disso o modelo é "congelado". Usar o modelo para responder se chama [[inferência]], e é isso que você faz ao chamar a [[API]].

## Três consequências práticas

:::cols
**Ele não sabe o que aconteceu depois do treino.** Existe uma data de corte. Para fatos recentes ou dados da sua empresa, você precisa *entregar* a informação no prompt ou dar uma ferramenta de busca.
|||
**Ele pode inventar.** Como o objetivo é gerar texto *plausível*, às vezes sai algo plausível e falso: uma [[alucinação]]. Fontes, ferramentas e permissão para dizer "não sei" reduzem muito o problema.
|||
**Ele não tem memória entre chamadas.** Cada chamada começa do zero. Se a conversa precisa continuar, *você* reenvia o histórico. Isso vai ser central quando montarmos o loop do agente.
:::

## Modelos de fronteira e modelos abertos

Há dois grandes tipos de modelo. Os [[modelo de fronteira|modelos de fronteira]], como Claude, GPT e Gemini, são usados por API e cobrados por token. Os [[modelo aberto|modelos abertos]], como Llama, Qwen, DeepSeek e gpt-oss, você baixa e roda no seu próprio servidor. O curso usa a API do Claude para construir o Atlas, e o módulo 13 mostra como servir modelos abertos com eficiência.

:::nota2026
Os modelos de 2026 "pensam" antes de responder ([[raciocínio adaptativo]]), aceitam até 1 milhão de tokens de contexto e foram treinados especificamente para usar ferramentas e trabalhar como agentes por horas. Mesmo assim, a regra continua: **o modelo só sabe o que está na janela de contexto**. O resto do curso é, em boa parte, sobre colocar a coisa certa nessa janela.
:::

:::quiz
? Por que um LLM pode afirmar algo falso com toda a confiança?
- Porque foi programado para enganar.
+ Porque gera o texto mais plausível, e plausível nem sempre é verdadeiro.
- Porque a internet tem erros e ele copia frases exatas.
> O modelo não consulta um banco de fatos: ele prevê texto. Quando falta informação, a continuação mais plausível pode ser inventada. Por isso agentes dão ferramentas para checar fatos e pedem fontes.

? Você pergunta "quanto a loja Centro vendeu ontem?" direto ao modelo, sem ferramentas. O que acontece?
- Ele consulta o banco de dados da empresa.
+ Ele não tem como saber; no máximo inventa ou diz que não sabe.
- Ele busca na internet automaticamente.
> Sem acesso aos dados, o modelo não tem como responder. O Atlas resolve isso com uma ferramenta de [[SQL]], que você vai construir no módulo 5.
:::

@@ licao tokens-contexto | Tokens e janela de contexto | 12 min

Tudo em um LLM é medido em [[token|tokens]]: o preço, o tamanho máximo da entrada, o tamanho da resposta e o tempo de geração. Entender tokens é entender a "moeda" do sistema.

## O que é um token

O [[tokenizador]] corta o texto em pedaços frequentes. Palavras comuns viram um token só; palavras raras, números e acentos se quebram em vários. Experimente:

::widget tokenizador

Repare em três coisas:

- O **inglês** costuma gastar menos tokens que o português para dizer a mesma coisa, porque os tokenizadores foram treinados com mais texto em inglês.
- **Números** se quebram em pedaços. É um dos motivos pelos quais contas de cabeça falham, e por que o Atlas tem uma ferramenta `calcular`.
- **Código** tem muitos símbolos, e cada símbolo costuma ser um token.

:::dica Regra de bolso
Em português, conte cerca de **3 a 4 caracteres por token**, ou 1,5 token por palavra. Uma página de texto tem uns 500 a 700 tokens.
:::

## A janela de contexto

A [[janela de contexto]] é o espaço total que o modelo enxerga em uma chamada. Ela guarda **tudo junto**: o [[prompt de sistema]], as definições de ferramentas, o histórico da conversa, os documentos que você colou e a resposta que está sendo gerada.

:::analogia
Pense na janela como a mesa de trabalho do modelo. Ele só trabalha com o que está sobre a mesa. Uma mesa maior ajuda, mas uma mesa entulhada atrapalha: fica difícil achar o papel certo.
:::

Na API há dois limites diferentes:

| Limite | O que controla | Exemplo |
|---|---|---|
| Janela de contexto | Entrada + saída somadas | até 1 milhão de tokens nos modelos de 2026 |
| `max_tokens` | Só o tamanho da **resposta** | você escolhe, por exemplo 16.000 |

Se a resposta bate no `max_tokens`, ela é cortada no meio e a API avisa com `stop_reason = "max_tokens"`. O harness do Atlas trata esse caso, e você vai ver como no módulo 5.

:::atencao Janela grande não é janela cheia
Caber não significa funcionar bem. Com contexto muito longo, o modelo tende a perder detalhes do meio ([[context rot]]), e cada chamada fica mais cara e mais lenta. A boa prática de 2026 é dar **o mínimo de tokens com o máximo de sinal**, tema do módulo 3.
:::

:::quiz
? O que conta para o limite da janela de contexto?
- Só a pergunta do usuário.
- Só a resposta do modelo.
+ Tudo: sistema, ferramentas, histórico, documentos e a resposta.
> A janela é o total que o modelo processa na chamada. Por isso conversas longas, documentos grandes e muitos resultados de ferramentas enchem a janela depressa.

? Por que um LLM sozinho erra contas como 72952,5 ÷ 110000?
+ Porque os números viram vários tokens e o modelo prevê texto, não calcula.
- Porque o modelo não conhece divisão.
- Porque a API arredonda números.
> O modelo "vê" o número em pedaços e gera a resposta token a token. Em contas exatas, o certo é dar uma ferramenta de cálculo, como faz o Atlas.
:::

@@ licao api-mensagens | A API de mensagens | 25 min

Agora, o código. Toda aplicação com LLM, do chatbot mais simples ao agente mais complexo, é construída sobre uma única chamada: **enviar mensagens e receber uma resposta**.

## A anatomia de uma chamada

::arquivo exemplos/01_primeira_chamada.py

Linha por linha:

- `load_dotenv()` lê o arquivo `.env` e coloca a chave nas variáveis de ambiente do programa.
- `anthropic.Anthropic()` cria o cliente do [[SDK]]. Ele lê a [[chave de API]] da [[variável de ambiente]] `ANTHROPIC_API_KEY`.
- `model` diz qual modelo usar e `max_tokens` define o teto da resposta.
- `system` é o [[prompt de sistema]]: instruções que valem para a conversa toda.
- `messages` é a conversa até agora: uma lista de [[mensagem|mensagens]], cada uma com `role` e `content`.

Repare que todos os parâmetros do `create` são passados **por nome** (`model=...`). Isso não é estilo: o SDK só aceita assim. A lição de Python do módulo 0 mostra a diferença entre [[argumento|argumentos]] por posição e por nome.

As duas bibliotecas do exemplo:

:::biblioteca anthropic (instalada pelo uv sync)
O SDK oficial do Claude. Monta os pedidos HTTP para a [[API]], tenta de novo sozinho quando há um erro temporário e transforma as respostas em objetos Python.

| Chamada | Recebe | Devolve |
|---|---|---|
| `anthropic.Anthropic()` | opcionais, por nome: `api_key` (sem ela, lê `ANTHROPIC_API_KEY`), `max_retries` (padrão 2) e `timeout` (em segundos) | um cliente, que guarda a chave e a conexão |
| `client.messages.create(...)` | os parâmetros do pedido, por nome: `model`, `max_tokens`, `messages` e opcionais como `system` | um `Message` com a resposta inteira |
| `client.messages.stream(...)` | os mesmos parâmetros, dentro de um bloco `with` | um *stream*, que entrega a resposta aos pedaços (próxima lição) |
| `client.messages.parse(..., output_format=Classe)` | os mesmos parâmetros e uma classe Pydantic | uma resposta com o objeto pronto em `.parsed_output` (última lição) |
| `from anthropic.types import Message, TextBlock` | nada | as classes das respostas, para ler ou montar respostas de estudo |
:::

:::biblioteca python-dotenv (instalada pelo uv sync)
Lê um arquivo `.env` e coloca cada linha `NOME=valor` nas variáveis de ambiente do programa. É assim que a chave chega ao SDK sem aparecer no código. O pacote se chama `python-dotenv`, mas o import é `from dotenv import load_dotenv`.

| Chamada | Recebe | Devolve |
|---|---|---|
| `load_dotenv()` | opcional: o caminho do arquivo. Sem ele, procura um `.env` na pasta do programa e nas pastas acima dela | `True` se achou e leu o arquivo, `False` se não. Não troca variáveis que já existem |
:::

:::funcao client.messages.create(*, model: str, max_tokens: int, messages: list[dict], system: str | list[dict] = ..., tools: list[dict] = ..., output_config: dict = ...) -> Message
Para que serve: Envia um pedido ao modelo e espera a resposta inteira chegar.
Recebe: tudo por nome (é o que o `*` no começo quer dizer).
- `model`: o nome do modelo (`str`), como `"claude-opus-5-5"`.
- `max_tokens`: o teto de tokens **da resposta** (`int`).
- `messages`: a conversa até agora, uma lista de dicionários com `role` (`"user"` ou `"assistant"`) e `content` (um texto ou uma lista de blocos).
- `system` (opcional): o prompt de sistema, em texto ou numa lista de blocos.
- `tools` e `output_config` (opcionais): as ferramentas (módulo 5) e o esforço (próxima lição).
Devolve: um `Message`, com `content`, `stop_reason`, `usage` e `model`.
Levanta: erros do SDK, como `anthropic.AuthenticationError` (chave errada) e `anthropic.BadRequestError` (pedido inválido, erro 400). Erros temporários, como excesso de pedidos (429) ou falha no servidor (5xx), são tentados de novo sozinhos, até `max_retries` vezes.
Cuidado: assinatura simplificada. O SDK aceita outros parâmetros; aqui estão os que o curso usa.
:::

## A anatomia da resposta

A resposta não é um texto solto, mas um objeto com campos:

```json title="resposta (simplificada)"
{
  "content": [{"type": "text", "text": "O cappuccino leva mais espuma..."}],
  "stop_reason": "end_turn",
  "usage": {"input_tokens": 38, "output_tokens": 61}
}
```

- `content` é uma **lista de blocos**. Leia cada bloco pelo campo `type`, nunca pela posição: nos modelos atuais, a lista pode começar com um bloco de raciocínio (`thinking`) antes do texto. No módulo 5 aparecem os pedidos de ferramenta (`tool_use`).
- [[stop_reason]] diz por que o modelo parou. Seu código **sempre** deve olhar esse campo.
- `usage` conta os tokens: é com ele que se calcula o custo.

No Python, a resposta não é um dicionário, e sim um objeto do SDK. Você lê os campos com ponto: `resposta.stop_reason`, `bloco.text`.

:::funcao class Message(id: str, type: str, role: str, model: str, content: list, stop_reason: str | None, stop_sequence: str | None, usage: Usage)
Para que serve: A resposta do modelo como objeto Python. A classe vem de `anthropic.types`. Você quase nunca cria uma: o SDK cria para você. Montar uma à mão serve para estudar e testar sem gastar, como no exercício abaixo.
Campos:
- `content` (`list` de blocos): cada bloco tem um `type`. `"text"` traz o texto em `.text`; `"thinking"` traz o raciocínio; `"tool_use"` é um pedido de ferramenta (módulo 5).
- `stop_reason` (`str`): por que o modelo parou, como `"end_turn"` ou `"max_tokens"`.
- `usage` (`Usage`): `input_tokens`, `output_tokens` e os tokens de cache.
- `model` (`str`): o modelo que respondeu.
Exemplo:
```python
for bloco in resposta.content:
    if bloco.type == "text":
        print(bloco.text)
print(resposta.stop_reason, resposta.usage.output_tokens)
```
Cuidado: nunca use `resposta.content[0].text`. Se o primeiro bloco for de raciocínio, ele não tem `.text` e o programa quebra.
:::

:::pratica
O [Caderno 1 do laboratório](#lab-l02) monta um pedido, mostra uma resposta bloco a bloco e calcula o custo, tudo sem chave e sem gastar nada. O primeiro exercício é juntar o texto de uma resposta ignorando o raciocínio.
:::

## Conversas de vários turnos

A API não guarda nada entre chamadas. Para continuar uma conversa, você **acrescenta** a resposta do modelo ao histórico e envia tudo de novo:

```python title="conversa.py"
import anthropic
from dotenv import load_dotenv

load_dotenv()                      # lê a chave do arquivo .env
client = anthropic.Anthropic()

mensagens = [{"role": "user", "content": "Qual a diferença entre cappuccino e latte?"}]
r1 = client.messages.create(model="claude-opus-5-5", max_tokens=1000, messages=mensagens)

mensagens.append({"role": "assistant", "content": r1.content})        # guarda a resposta
mensagens.append({"role": "user", "content": "E qual tem mais cafeína?"})
r2 = client.messages.create(model="claude-opus-5-5", max_tokens=1000, messages=mensagens)

for bloco in r2.content:
    if bloco.type == "text":
        print(bloco.text)
```

A segunda pergunta só faz sentido ("qual *dos dois*?") porque o histórico foi reenviado.

Repare no `content` da mensagem do assistente: é `r1.content`, a lista de blocos **inteira**, e não só o texto. O modelo precisa dos blocos de raciocínio e, mais tarde, dos pedidos de ferramenta, para a próxima chamada fazer sentido.

:::conceito O histórico só cresce
Trate o histórico como um livro-caixa: você acrescenta linhas no final, mas não apaga nem reescreve as antigas. Isso mantém o [[prompt caching|cache]] funcionando e evita confundir o modelo. Quando o histórico ficar grande demais, a solução é resumir e começar um histórico novo ([[compactação]], módulo 8).
:::

:::exercicio Continue a conversa
Escreva `continuar_conversa(mensagens: list[dict], resposta: Message, pergunta: str) -> list[dict]`:

- **Recebe** o histórico, a resposta que acabou de chegar e a próxima pergunta do usuário (`str`).
- **Acrescenta** ao fim do histórico duas mensagens: a do assistente, com o `content` inteiro da resposta, e a do usuário, com a pergunta.
- **Devolve** a própria lista `mensagens`, já com as duas novas.

Para conferir sem gastar nada, monte uma resposta à mão, com as classes do SDK:

```python
from anthropic.types import Message, TextBlock, Usage

r1 = Message(id="msg_1", type="message", role="assistant", model="claude-opus-5-5",
             content=[TextBlock(type="text", text="O cappuccino tem mais espuma.")],
             stop_reason="end_turn", stop_sequence=None,
             usage=Usage(input_tokens=20, output_tokens=8))
historico = [{"role": "user", "content": "Cappuccino ou latte?"}]
continuar_conversa(historico, r1, "E qual tem mais cafeína?")
print([m["role"] for m in historico])   # ['user', 'assistant', 'user']
```
??? Dica
São dois `append` na lista `mensagens`: um com `"role": "assistant"` e `"content": resposta.content`, outro com `"role": "user"` e a pergunta. Termine com `return mensagens`.
??? Solução
```python
from anthropic.types import Message

def continuar_conversa(mensagens: list[dict], resposta: Message, pergunta: str) -> list[dict]:
    """Acrescenta a resposta do modelo e a nova pergunta ao histórico."""
    mensagens.append({"role": "assistant", "content": resposta.content})   # os blocos inteiros
    mensagens.append({"role": "user", "content": pergunta})
    return mensagens
```
Com a chave configurada, a próxima chamada é `client.messages.create(model="claude-opus-5-5", max_tokens=1000, messages=historico)`.
:::

## Configuração em um lugar só

No Atlas, os nomes dos modelos, os limites e as pastas ficam juntos em `config.py`. Assim, trocar de modelo é mudar uma linha (ou uma variável no `.env`), sem caçar valores espalhados pelo código.

::arquivo src/atlas/config.py#Settings

`Settings` é uma *dataclass*: uma classe que só guarda dados, com o construtor gerado pelo `@dataclass`, que vem com o Python. `field(default=...)` dá o valor padrão de um campo e `replace(objeto, campo=valor)` cria uma cópia com alguns campos trocados. O módulo 5 detalha a biblioteca `dataclasses`, e a tabela fica em [Bibliotecas do curso](#ap-l04). `RAIZ` é a pasta `projeto-atlas/`, calculada no topo do arquivo com `pathlib`, que você viu no módulo 0.

O método `do_ambiente` lê as variáveis de ambiente com a biblioteca `os`:

:::biblioteca os (vem com o Python)
Conversa com o sistema operacional. O curso usa só uma parte: as variáveis de ambiente do programa.

| Chamada | Recebe | Devolve |
|---|---|---|
| `os.environ` | nada | um objeto que funciona como um `dict`, de nome para valor, com todas as variáveis de ambiente |
| `os.environ.get(nome, padrao)` | o nome da variável e, opcionalmente, um padrão | o valor (sempre um `str`), ou o padrão se a variável não existir (`None` se você não deu padrão) |
| `os.environ[nome]` | o nome | o valor; levanta `KeyError` se a variável não existir |
:::

:::funcao class Settings(modelo="claude-opus-5-5", modelo_rapido="claude-haiku-5-5", modelo_juiz="claude-sonnet-5-5", esforco="medium", max_tokens=16000, max_passos=12, orcamento_usd=0.50, max_chars_ferramenta=6000, fallback_recusa=True, dir_dados=RAIZ / "data", dir_saidas=RAIZ / "saidas", dir_traces=RAIZ / "traces", arquivo_memoria=RAIZ / "data" / "memoria.json")
Para que serve: Junta num objeto só todas as escolhas que mudam entre ambientes: modelos, limites e pastas.
Campos:
- `modelo`, `modelo_rapido`, `modelo_juiz` (`str`): o modelo principal, o barato (roteador, subagentes) e o juiz das avaliações.
- `esforco` (`str`) e `max_tokens` (`int`): o esforço e o teto de cada resposta.
- `max_passos` (`int`), `orcamento_usd` (`float`), `max_chars_ferramenta` (`int`): os limites de segurança do agente (módulos 2 e 9).
- `fallback_recusa` (`bool`): liga o modelo de reserva para recusas (próxima lição).
- `dir_dados`, `dir_saidas`, `dir_traces`, `arquivo_memoria` (`Path`): onde ficam os dados, os relatórios, os registros e a memória.
Métodos:
- `do_ambiente() -> Settings`: a configuração com os valores do `.env` e das variáveis `ATLAS_*` (ficha abaixo).
Exemplo:
```python
s = Settings()                        # todos os padrões
s.max_passos                          # 12
Settings(max_passos=3).max_passos     # 3: troca um campo na criação
s.max_passos = 20                     # erro: FrozenInstanceError, o objeto é congelado
```
:::

:::funcao def do_ambiente(cls) -> "Settings"
Para que serve: Monta a configuração de verdade: começa dos valores padrão e troca o que estiver definido no `.env` ou em variáveis `ATLAS_*`.
Recebe: só `cls`, a própria classe. O `@classmethod` em cima do `def` é um decorador que faz o método receber a classe em vez de um objeto, então você chama pela classe: `Settings.do_ambiente()`.
Devolve: um `Settings` novo. O nome vem entre aspas na assinatura porque a classe ainda está sendo escrita naquele ponto.
Usa:
- `load_dotenv(RAIZ / ".env")`: lê o `.env` da raiz do projeto.
- `env.get("ATLAS_MODELO", base.modelo)`: o valor da variável ou, se ela não existir, o padrão.
- `int(...)` e `float(...)`: variáveis de ambiente são sempre texto; aqui viram números.
- `_bool(...)`: transforma textos como `"true"`, `"sim"` ou `"1"` em `True`.
- `replace(base, ...)`: copia o objeto padrão trocando os campos lidos.
Levanta: `ValueError` se uma variável numérica tiver texto que não é número, como `ATLAS_MAX_PASSOS=doze`.
Exemplo: com `ATLAS_MAX_PASSOS=20` no `.env`, `Settings.do_ambiente().max_passos` vale `20`, já como `int`.
:::

:::dica Por que um dataclass "congelado"?
`frozen=True` impede que alguém altere a configuração no meio da execução. Se precisar de outro valor, cria-se outro objeto. É um jeito simples de evitar bugs difíceis de rastrear.
:::

:::exercicio Sim ou não, lido do ambiente
Variáveis de ambiente são sempre texto. Escreva `ler_sim_ou_nao(valor: str | None, padrao: bool) -> bool`:

- **Recebe** o texto lido do ambiente (ou `None`, se a variável não existe) e o valor padrão.
- **Devolve** o padrão se `valor` for `None`. Se não, `True` quando o texto, sem espaços nas pontas e em minúsculas, for `"1"`, `"true"`, `"sim"`, `"yes"` ou `"on"`, e `False` para qualquer outro texto.

Para conferir: `ler_sim_ou_nao(None, True)` dá `True`, `ler_sim_ou_nao(" Sim ", False)` dá `True` e `ler_sim_ou_nao("não", True)` dá `False`. No programa, o uso fica assim: `ler_sim_ou_nao(os.environ.get("ATLAS_FALLBACK_RECUSA"), True)`.
??? Dica
`valor.strip()` tira os espaços das pontas e `.lower()` passa para minúsculas. Para testar vários valores de uma vez, use `in` com um conjunto: `texto in {"1", "true"}`.
??? Solução
```python
def ler_sim_ou_nao(valor: str | None, padrao: bool) -> bool:
    """Converte o texto de uma variável de ambiente em True ou False."""
    if valor is None:
        return padrao
    return valor.strip().lower() in {"1", "true", "sim", "yes", "on"}

print(ler_sim_ou_nao(None, True))       # True
print(ler_sim_ou_nao(" Sim ", False))   # True
print(ler_sim_ou_nao("não", True))      # False
```
Compare com a função `_bool`, no topo de `config.py`: é a mesma ideia.
:::

:::quiz
? Para o modelo "lembrar" da pergunta anterior, o que o seu código precisa fazer?
- Nada, a API lembra automaticamente da conversa.
+ Reenviar o histórico completo, com a resposta anterior, em `messages`.
- Passar o id da conversa anterior.
> A API de mensagens não guarda estado entre chamadas. A "memória" da conversa é a lista `messages` que você mantém e reenvia.

? Qual campo diz se a resposta foi cortada por falta de espaço?
- `usage.output_tokens`
+ `stop_reason`, com o valor `max_tokens`
- `content[0].type`
> O `stop_reason` explica por que o modelo parou. `max_tokens` significa que ele foi interrompido no meio, e o texto está incompleto.
:::

@@ licao modelos-custo | Modelos, custo, esforço e streaming | 22 min

Escolher o modelo certo para cada tarefa é a decisão que mais pesa no custo e na velocidade de uma aplicação. Esta lição mostra os modelos disponíveis, como calcular o preço e como fazer a resposta aparecer mais rápido.

## A família de modelos

| Modelo | Entrada / saída (US$ por milhão de tokens) | Bom para |
|---|---:|---|
| Claude Fable 5.2 | 8,00 / 40,00 | Tarefas mais difíceis, raciocínio longo |
| Claude Opus 5.5 | 4,00 / 20,00 | Padrão para agentes: inteligente e equilibrado |
| Claude Sonnet 5.5 | 2,00 / 10,00 | Alto volume com boa qualidade, juízes de avaliação |
| Claude Haiku 5.5 | 0,10 / 0,50 | Classificação, roteamento, subagentes, extração |

:::fonte
Preços públicos da Anthropic em dezembro de 2026. No Haiku 5.5, prompts acima de 100 mil tokens custam US$ 0,50 / 2,50. Leituras do [[prompt caching|cache]] custam uma pequena fração da entrada normal. Confira sempre a página oficial de preços, porque eles mudam.
:::

Note que **a saída custa cinco vezes a entrada**. Respostas longas e muitas voltas no loop pesam mais do que prompts grandes.

## Calculando o custo

A conta é simples: tokens × preço ÷ 1 milhão, somando entrada e saída. Uma pergunta com 3.000 tokens de entrada e 500 de saída no Opus 5.5 custa 3.000 × 4 / 1.000.000 + 500 × 20 / 1.000.000 = **US$ 0,022**. Um agente faz várias chamadas por tarefa, e cada uma reenvia o histórico. Use a calculadora:

::widget custo

O Atlas calcula o custo de cada chamada com a mesma fórmula, a partir do `usage` que a API devolve:

::arquivo src/atlas/llm.py#custo_usd

A assinatura diz que `usage` é do tipo `Any`. Esse e outros nomes de tipo vêm da biblioteca `typing`:

:::biblioteca typing (vem com o Python)
Nomes para escrever [[dica de tipo|dicas de tipo]] mais precisas. Não muda o que o código faz: documenta o que entra e o que sai, para você, para o editor e para o Pydantic.

| Escrita | O que quer dizer | Onde aparece |
|---|---|---|
| `Any` | qualquer tipo | `usage: Any`: aceita o `Usage` do SDK ou um objeto falso dos testes |
| `X | None` | um `X` ou nada. Não precisa importar: é escrita do próprio Python | `client: anthropic.Anthropic | None = None` |
| `Callable[[str], None]` | uma função que recebe um `str` e não devolve nada | `on_text`, no `ModelClient` abaixo |
| `Literal["a", "b"]` | só estes valores, exatamente | `Literal["positivo", "neutro", "negativo"]`, na próxima lição |
| `dict[str, Any]`, `list[str]`, `tuple[float, str]` | dicionário de texto para qualquer coisa, lista de textos, par de número e texto. Também não precisam de import | `params: dict[str, Any]` |
:::

:::funcao def custo_usd(modelo: str, usage: Any) -> float
Para que serve: Calcula quanto uma chamada custou, em dólares, a partir dos tokens que a API contou.
Recebe:
- `modelo`: o nome do modelo que respondeu (`str`). É a chave para achar o preço em `PRECOS`.
- `usage`: o objeto `resposta.usage`, com `input_tokens`, `output_tokens` e os tokens de cache.
Devolve: o custo em dólares (`float`).
Usa:
- `PRECOS.get(modelo, _MAIS_CARO)`: um modelo desconhecido paga o preço mais alto da tabela, para o orçamento errar para o lado seguro. `_MAIS_CARO` é calculado com `max(PRECOS.values(), key=lambda p: p["saida"])`: o `lambda` é uma função de uma linha, sem nome, que diz ao `max` para comparar pelo preço de saída.
- `getattr(usage, "input_tokens", 0) or 0`: `getattr` lê o campo pelo nome e devolve `0` se ele não existir; o `or 0` troca um `None` por `0`.
Exemplo:
```python
from anthropic.types import Usage
custo_usd("claude-opus-5-5", Usage(input_tokens=3000, output_tokens=500))   # 0.022
```
Cuidado: tokens gravados no cache custam 25% a mais que a entrada normal, e tokens lidos do cache custam bem menos (`cache_leitura`). O módulo 3 explica o cache.
:::

:::exercicio O custo de uma tarefa inteira
Um agente faz várias chamadas por tarefa. Escreva `custo_da_tarefa(modelo: str, chamadas: list[tuple[int, int]]) -> float`:

- **Recebe** o nome do modelo e uma lista de pares `(tokens_de_entrada, tokens_de_saida)`, um par por chamada.
- **Devolve** o custo total em dólares (`float`), sem cache, usando o dicionário `PRECOS` do Atlas (`from atlas.llm import PRECOS`).

Para conferir, refaça a conta do teste rápido desta lição: `custo_da_tarefa("claude-opus-5-5", [(4000, 400)] * 5)` dá `0.12` (a lista `[(4000, 400)] * 5` repete o par 5 vezes). No Haiku, a mesma tarefa custa `0.003`. Se aparecer algo como `0.12000000000000001`, é o arredondamento normal de números `float`: compare com `round(valor, 4)`.
??? Dica 1
Antes do `for`, pegue os preços do modelo: `preco = PRECOS[modelo]`. Depois, `for entrada, saida in chamadas:` separa cada par em duas variáveis.
??? Dica 2
Some numa variável `total` que começa em `0.0` e divida por `1_000_000` no fim.
??? Solução
```python
from atlas.llm import PRECOS

def custo_da_tarefa(modelo: str, chamadas: list[tuple[int, int]]) -> float:
    """Custo total em dólares de várias chamadas, sem cache."""
    preco = PRECOS[modelo]
    total = 0.0
    for entrada, saida in chamadas:
        total += entrada * preco["entrada"] + saida * preco["saida"]
    return total / 1_000_000

print(round(custo_da_tarefa("claude-opus-5-5", [(4000, 400)] * 5), 4))    # 0.12
print(round(custo_da_tarefa("claude-haiku-5-5", [(4000, 400)] * 5), 4))   # 0.003
```
Para rodar, use o ambiente do projeto: `uv run python`, de dentro de `projeto-atlas/`.
:::

:::dica Use o modelo certo para cada peça
No Atlas, o agente principal usa o Opus. O roteador, que só classifica a pergunta, usa o Haiku, que é 40 vezes mais barato. O juiz das avaliações usa o Sonnet. Misturar modelos por tarefa é uma das otimizações de custo mais eficazes.
:::

## Esforço: quanto o modelo pensa

Os modelos de 2026 têm [[raciocínio adaptativo]]: pensam antes de responder, na medida do necessário. Você regula isso com o [[esforço]]:

```python
client.messages.create(
    model="claude-opus-5-5",
    max_tokens=16000,
    output_config={"effort": "low"},     # low | medium | high | xhigh | max
    messages=[...],
)
```

Use `low` para tarefas simples (classificar, resumir curto), `medium` como padrão e `high` ou mais para problemas difíceis. Mais esforço significa mais tokens de saída, portanto mais custo e mais tempo.

:::nota2026 O que mudou nas APIs
Nos modelos mais recentes não se usa mais `temperature` para controlar a criatividade, nem "pré-preencher" o começo da resposta do assistente. O controle passou para o esforço, as instruções e as [[saída estruturada|saídas estruturadas]]. Muitos tutoriais antigos ainda mostram esses parâmetros: se você copiar, o pedido falha. A API devolve um erro 400, ou o próprio SDK reclama antes de enviar.
:::

## Streaming: a primeira palavra mais cedo

Sem [[streaming]], o usuário espera a resposta inteira, o que pode levar vários segundos. Com streaming, os pedaços aparecem enquanto são gerados:

::arquivo exemplos/02_streaming.py

O tempo total é o mesmo, mas a espera *percebida* cai muito: a primeira palavra chega no [[TTFT]]. Com pouco raciocínio, isso leva em geral cerca de 1 segundo. Com mais esforço, o modelo pensa antes de escrever e o primeiro texto demora mais. Para respostas longas, o streaming também evita estourar o tempo limite da conexão.

Três detalhes de Python no exemplo. O `with ... as stream:` abre a conexão e garante que ela seja fechada no fim do bloco, mesmo se der erro. O `print(evento.text, end="", flush=True)` imprime sem pular linha (`end=""`) e mostra na hora, sem esperar juntar mais texto (`flush=True`). E o `for evento in stream` recebe os eventos conforme eles chegam pela rede.

:::funcao client.messages.stream(*, model: str, max_tokens: int, messages: list[dict], ...) -> MessageStreamManager
Para que serve: Faz o mesmo pedido do `create`, mas recebe a resposta aos pedaços, enquanto ela é gerada.
Recebe: os mesmos parâmetros do `create`, todos por nome.
Devolve: um gerenciador para usar com `with ... as stream:`. Dentro do bloco, `stream` oferece:
- `for evento in stream:` os eventos, um por vez. Quando `evento.type == "text"`, `evento.text` traz o pedaço novo de texto.
- `stream.get_final_message()`: a resposta completa (ficha abaixo).
Cuidado: use sempre dentro de um `with`. Fora dele, a conexão pode ficar aberta.
:::

:::funcao def get_final_message(self) -> Message
Para que serve: Depois do streaming, entrega a resposta montada, igual à que o `create` devolveria.
Recebe: nada. É um método do `stream`, chamado dentro do bloco `with`.
Devolve: o `Message` completo, com `content`, `stop_reason` e `usage`. Se o texto ainda estiver chegando, espera terminar.
Exemplo: `final = stream.get_final_message()` e depois `final.usage.output_tokens`, para saber quantos tokens foram gerados.
:::

## O cliente do Atlas

O Atlas embrulha o SDK em uma classe própria, a `ModelClient`. Ela faz duas coisas além da chamada: usa streaming quando recebe uma função para mostrar o texto (o agente sempre passa uma) e liga o **modelo de reserva para recusas**. Se o modelo recusar um pedido legítimo por engano, a API tenta de novo com outro modelo, sem você escrever esse código. Isso vale para o Opus 5.5, o Sonnet 5.5 e o Fable 5.2. O Haiku 5.5 não tem modelo de reserva, então o cliente não pede o recurso para ele.

::arquivo src/atlas/llm.py#ModelClient

Duas construções de Python sustentam esta classe:

- **`**params: Any` na assinatura** junta todos os [[argumento|argumentos]] por nome que não têm parâmetro próprio num dicionário chamado `params`. Na outra ponta, `api.create(**params)` faz o contrário: abre o dicionário de novo em argumentos por nome. Assim o `ModelClient` repassa ao SDK qualquer parâmetro, sem listar um por um.
- **`on_text` é um [[callback]]**: uma função que você entrega para ser chamada depois, pelo outro código. Quem chama `create` decide o que fazer com cada pedaço de texto (imprimir no terminal, mandar pela API, guardar), e o `ModelClient` só chama `on_text(pedaço)` quando ele chega.

Os dois aparecem com mais exemplos em [Python que aparece no curso](#ap-l05).

:::funcao class ModelClient(settings: Settings, client: anthropic.Anthropic | None = None)
Para que serve: A porta única do Atlas para o modelo. O resto do código chama `create` e `parse` daqui, nunca o SDK direto. Assim, trocar de modelo, ligar o fallback ou usar um cliente falso nos testes acontece num lugar só.
Campos:
- `settings` (`Settings`): a configuração; diz se o fallback de recusa está ligado.
- `client` (`anthropic.Anthropic`): o cliente do SDK. Se você não passar um, a classe cria `anthropic.Anthropic(max_retries=3, timeout=120.0)`.
Métodos:
- `create(*, on_text: Callable[[str], None] | None = None, **params: Any) -> Any`: uma chamada ao modelo. Sem `on_text`, chama o `create` do SDK e devolve o `Message`. Com `on_text`, usa `stream`, chama `on_text(pedaço)` a cada texto que chega e devolve `stream.get_final_message()`.
- `parse(**params: Any) -> Any`: uma chamada com saída estruturada (próxima lição).
- `_api(params: dict[str, Any])`: escolhe entre `client.messages` e `client.beta.messages`, a versão com o fallback de recusa, e acrescenta os parâmetros do fallback com `params.setdefault(...)`, que só põe a chave se ela ainda não existir. O `_` no começo do nome avisa que o método é de uso interno.
Exemplo:
```python
cliente = ModelClient(Settings.do_ambiente())
r = cliente.create(on_text=lambda t: print(t, end=""),     # imprime o texto enquanto chega
                   model="claude-opus-5-5", max_tokens=1000,
                   messages=[{"role": "user", "content": "Bom dia!"}])
```
:::

:::pratica
As seções 5 e 6 do [Caderno 1 do laboratório](#lab-l02) usam o `custo_usd` do Atlas, pedem que você escreva a conta do custo à mão e mostram o streaming. Sem chave, as células que chamam o modelo ficam sem saída; o resto roda.
:::

:::quiz
? Um agente faz 5 chamadas por tarefa, cada uma com 4.000 tokens de entrada e 400 de saída, no Opus 5.5 (US$ 4 / US$ 20 por milhão). Quanto custa a tarefa, sem cache?
- US$ 0,024
+ US$ 0,12
- US$ 1,20
> Por chamada: 4.000 × 4 / 1.000.000 + 400 × 20 / 1.000.000 = 0,016 + 0,008 = US$ 0,024. Vezes 5 chamadas, US$ 0,12.

? Para classificar 100 mil comentários por dia como positivo ou negativo, qual escolha faz mais sentido?
+ Haiku com esforço baixo e saída estruturada.
- Fable com esforço máximo, para não errar.
- Opus com streaming, para ser mais rápido.
> É uma tarefa simples e de alto volume. O Haiku custa uma fração dos outros e é rápido. Use o modelo mais forte só onde ele faz diferença, e confirme com uma avaliação.

? O que o streaming melhora?
- O custo total da chamada.
+ O tempo até o usuário ver a primeira palavra.
- A qualidade da resposta.
> O streaming não muda tokens nem qualidade. Ele reduz a espera percebida, porque o texto aparece aos poucos desde o primeiro token.
:::

@@ licao saida-estruturada | Saída estruturada | 18 min

Texto livre é ótimo para pessoas, mas ruim para programas. Quando o seu código precisa **usar** a resposta (decidir um caminho, salvar no banco, preencher uma tela), você quer dados com formato garantido. Para isso serve a [[saída estruturada]].

## O problema

Peça "classifique este comentário" e o modelo pode responder "Negativo", "negativo.", "O sentimento é negativo" ou um parágrafo inteiro. O seu `if resposta == "negativo"` quebra. Pedir "responda em [[JSON]]" ajuda, mas não garante nada.

## A solução: um esquema

Você descreve o formato com uma classe [[Pydantic]]. O SDK transforma a classe em [[JSON Schema]], e a API **garante** que a resposta segue o esquema. Depois o SDK devolve o objeto já validado:

::arquivo exemplos/03_saida_estruturada.py

Os pontos importantes:

- `Literal["positivo", "neutro", "negativo"]` restringe os valores possíveis. Nada fora disso aparece. O `Literal` vem da biblioteca `typing`, que você viu na lição anterior.
- `Field(description=...)` explica cada campo **ao modelo**. Descrições boas melhoram as respostas.
- `client.messages.parse(..., output_format=Avaliacao)` devolve a resposta em `.parsed_output`, já como objeto Python.
- `f"...:\n\n{comentario}"`: dentro de uma [[f-string]], `\n` é uma quebra de linha. O comentário entra no texto duas linhas abaixo da instrução.

O Pydantic é instalado pelo `uv sync`. Uma classe que herda de `BaseModel` lista os campos com os tipos, e o Pydantic confere os dados e gera o JSON Schema a partir dela. A tabela completa está no módulo 5 e em [Bibliotecas do curso](#ap-l04).

:::funcao client.messages.parse(*, model: str, max_tokens: int, messages: list[dict], output_format: type[BaseModel], ...) -> ParsedMessage
Para que serve: Pede uma resposta no formato de uma classe Pydantic e já a devolve validada.
Recebe: os mesmos parâmetros do `create`, todos por nome, mais `output_format`: a **classe** que descreve o formato (a classe, não um objeto dela).
Devolve: um `ParsedMessage`, que é um `Message` com um campo a mais: `parsed_output`, um objeto da sua classe, já preenchido.
Usa: o SDK transforma a classe em JSON Schema e manda junto com o pedido. Na volta, valida o JSON com o Pydantic.
Exemplo: no exemplo acima, `resposta.parsed_output.sentimento` vale `"positivo"`, `"neutro"` ou `"negativo"`, e `resposta.parsed_output.temas` é uma `list[str]`.
Cuidado: o formato é garantido; a verdade do conteúdo, não.
:::

## Onde o Atlas usa isso

O roteador do Atlas decide se a pergunta é uma conversa simples ou uma pesquisa que precisa do agente completo. A decisão é um dado, não um texto:

::arquivo src/atlas/workflows.py#Rota

::arquivo src/atlas/workflows.py#rotear

Ignore por enquanto as linhas com `tracer` e `span`: elas só registram a chamada (tempo, tokens e custo) para você investigar depois. O módulo 12 explica.

Repare no campo `motivo`. Pedir a justificativa junto com a decisão ajuda o modelo a decidir melhor e ajuda **você** a depurar quando ele errar.

:::funcao class Rota(categoria: Literal["conversa", "pesquisa"], motivo: str)
Para que serve: O formato da decisão do roteador: um dado que o código usa num `if`, e não um texto livre.
Campos:
- `categoria`: só pode ser `"conversa"` ou `"pesquisa"`.
- `motivo` (`str`): uma frase explicando a escolha. A `description` do `Field` vai para o modelo como instrução.
Exemplo:
```python
Rota(categoria="pesquisa", motivo="pede números de vendas")   # ok
Rota(categoria="outra", motivo="?")                           # levanta ValidationError
```
:::

:::funcao def rotear(cliente: Cliente, settings: Settings, mensagem: str, tracer: Tracer | None = None) -> Rota
Para que serve: Classifica uma mensagem como conversa simples ou pesquisa, com o modelo rápido e barato.
Recebe:
- `cliente`: o cliente do modelo. Pode ser o `ModelClient` ou um cliente falso dos testes.
- `settings`: a configuração. Daqui sai `settings.modelo_rapido`, o Haiku.
- `mensagem`: o texto do usuário (`str`).
- `tracer` (opcional): onde registrar a chamada. Sem ele, `(tracer or Tracer())` cria um descartável: `a or b` vale `a`, a não ser que `a` seja `None` ou vazio.
Devolve: um `Rota` já validado.
Usa: `cliente.parse(..., output_format=Rota)` com esforço `"low"` e o prompt do roteador, lido por `prompts.carregar("roteador")`. `anotar_uso` copia tokens e custo para o registro.
Cuidado: o tipo `Cliente` é um [[Protocol]]: qualquer objeto com os métodos `create` e `parse` serve. É isso que deixa os testes trocarem o cliente real por um falso.
:::

:::exercicio Um formato para a triagem de mensagens
Sem olhar o `workflows.py`, escreva:

- a classe `Triagem(BaseModel)`, com `categoria`, que só aceita `"reclamacao"`, `"duvida"` ou `"elogio"`; `urgente` (`bool`); e `motivo` (`str`, com uma `description` para o modelo);
- a função `encaminhar(triagem: Triagem) -> str`, que **recebe** uma triagem e **devolve** `"gerente"` para reclamação urgente, `"agradecer"` para elogio e `"atendimento"` para o resto.

Para conferir sem chamar o modelo, crie os objetos à mão: `encaminhar(Triagem(categoria="reclamacao", urgente=True, motivo="pedido errado"))` devolve `"gerente"`, e `Triagem(categoria="sugestao", urgente=False, motivo="x")` levanta `ValidationError`. Com a chave configurada, troque `Avaliacao` por `Triagem` no exemplo 03 e passe `resposta.parsed_output` para `encaminhar`.
??? Dica 1: a classe
Siga a forma da `Rota`: `categoria: Literal[...]`, `urgente: bool` e `motivo: str = Field(description="...")`. Importe `Literal` de `typing` e `BaseModel` e `Field` de `pydantic`.
??? Dica 2: a função
Teste primeiro o caso mais específico: `if triagem.categoria == "reclamacao" and triagem.urgente:`.
??? Solução
```python
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

class Triagem(BaseModel):
    categoria: Literal["reclamacao", "duvida", "elogio"]
    urgente: bool = Field(description="True se o cliente precisa de resposta no mesmo dia")
    motivo: str = Field(description="Uma frase explicando a classificação")

def encaminhar(triagem: Triagem) -> str:
    """Escolhe quem responde a mensagem, a partir da triagem."""
    if triagem.categoria == "reclamacao" and triagem.urgente:
        return "gerente"
    if triagem.categoria == "elogio":
        return "agradecer"
    return "atendimento"

print(encaminhar(Triagem(categoria="reclamacao", urgente=True, motivo="pedido errado")))   # gerente
print(encaminhar(Triagem(categoria="duvida", urgente=False, motivo="horário")))            # atendimento
try:
    Triagem(categoria="sugestao", urgente=False, motivo="x")
except ValidationError as e:
    print("Recusado:", e.error_count(), "erro")                                         # Recusado: 1 erro
```
:::

:::atencao Esquema não é verdade
A saída estruturada garante o **formato**, não o **conteúdo**. O modelo pode devolver um JSON perfeito com a categoria errada. A qualidade se mede com avaliações (módulo 11).
:::

:::dica Quando usar
Use saída estruturada sempre que o próximo passo for código: classificação, extração de campos, roteamento, planos, notas de um juiz. Para respostas lidas por pessoas, prefira texto.
:::

:::quiz
? O que a saída estruturada garante?
+ Que a resposta segue o formato do esquema.
- Que a resposta está correta.
- Que a resposta é mais curta.
> Ela garante a forma (campos, tipos, valores permitidos), não a verdade. Por isso, mesmo com saída estruturada, é preciso avaliar a qualidade.

? Por que o roteador do Atlas pede um campo `motivo` além da `categoria`?
- Porque a API exige pelo menos dois campos.
+ Porque explicar a decisão costuma melhorá-la e facilita entender os erros.
- Para gastar menos tokens.
> Escrever a justificativa antes ou junto da decisão dá ao modelo um espaço para raciocinar, e deixa um rastro para você depurar.
:::
