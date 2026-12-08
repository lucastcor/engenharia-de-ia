---
id: m12
titulo: Observabilidade
curto: Observabilidade
linha: producao
resumo: Como enxergar o que o agente faz por dentro, em desenvolvimento e em produção. Você entende traces e spans no código do Atlas, aprende o padrão OpenTelemetry para IA generativa e escolhe as métricas que de fato importam.
objetivos:
- Explicar o que são traces e spans e ler os traces do Atlas
- Mapear os spans do Atlas para as convenções do OpenTelemetry para IA generativa
- Escolher uma ferramenta de observabilidade e cuidar da privacidade dos dados registrados
- Calcular custo por tarefa, latência p50/p95, passos, erros de ferramenta e uso de cache
- Definir painéis e alertas a partir de metas (SLOs)
---

@@ licao traces-e-spans | Traces e spans | 22 min

Um usuário reclama: "perguntei a meta da Jardins e o Atlas demorou 40 segundos e respondeu errado". O que aconteceu? Sem registro, você só pode adivinhar. Ele chamou a ferramenta errada? A busca de documentos demorou? O modelo deu dez voltas?

[[Observabilidade]] é a capacidade de responder a essas perguntas olhando os dados que o sistema registra, sem precisar reproduzir o problema. Num agente, ela é ainda mais importante do que num programa comum, porque o próprio caminho muda a cada execução.

## Trace e span

:::conceito
- Um **[[trace]]** é a história completa de uma execução: tudo o que aconteceu desde a pergunta até a resposta.
- Um **[[span]]** é um pedaço dessa história: uma chamada ao modelo, a execução de uma ferramenta. Cada span tem nome, início, duração e atributos (tokens, custo, erro…).
- Todos os spans de uma execução compartilham o mesmo `trace_id`. É assim que você junta as peças depois.
:::

:::analogia
Pense na nota fiscal detalhada de um restaurante. O trace é a conta inteira da mesa. Cada span é uma linha da conta: "2 cappuccinos, 14h03, R$ 24". Se o total parece errado, você lê as linhas e encontra onde está o problema.
:::

Um trace do Atlas para a pergunta sobre a meta pode ficar assim (valores ilustrativos):

:::tree
execucao  agente                       8.420 ms   "A Loja Jardins bateu a meta…"
  llm  claude-opus-5-5  (passo 1)      2.310 ms   US$ 0,0310   stop_reason=tool_use
  ferramenta  consultar_vendas            95 ms   erro=False
  ferramenta  buscar_documentos          140 ms   erro=False
  llm  claude-opus-5-5  (passo 2)      5.820 ms   US$ 0,0420   stop_reason=end_turn
:::

De relance, você vê que o modelo pediu duas ferramentas no passo 1, que elas foram rápidas e que a maior parte do tempo foi gerando a resposta final. Se estivesse errado, você leria o atributo `saida` de cada ferramenta para ver que dados o modelo recebeu.

## O código do Atlas

O módulo `tracing.py` tem 80 linhas. Um span é só um registro de dados:

::arquivo src/atlas/tracing.py#Span

Três detalhes de Python nessa classe:

- `@dataclass`, da biblioteca `dataclasses` (vista no [módulo 5](#m05-l04)), escreve o construtor sozinho a partir dos campos. Mais em [Bibliotecas do curso](#ap-l04).
- `field(default_factory=time.perf_counter)` chama `time.perf_counter()` **cada vez que um span é criado**. Assim, o `inicio` de cada span é a hora em que ele nasceu, e não a hora em que o arquivo foi carregado.
- `field(default_factory=dict)` dá a cada span um dicionário **novo**. Com `atributos: dict = {}`, todos os spans dividiriam o mesmo dicionário. Por isso a dataclass nem aceita esse jeito de escrever.

:::funcao class Span(tipo: str, nome: str, trace_id: str, inicio: float = field(default_factory=time.perf_counter), atributos: dict[str, Any] = field(default_factory=dict), duracao_ms: float = 0.0)
Para que serve: Guarda os dados de um pedaço da execução: o que foi, quando começou, quanto durou e os detalhes.
Campos:
- `tipo` (`str`): `"execucao"`, `"llm"` ou `"ferramenta"`.
- `nome` (`str`): no loop do agente, o modelo pedido (spans `llm`), o nome da ferramenta ou `"agente"`. Nos workflows, o papel da chamada, como `"roteador"` ou `"critico"`.
- `trace_id` (`str`): o id da execução a que o span pertence.
- `inicio` (`float`): a leitura de `time.perf_counter()` no momento da criação. Só serve para calcular a duração.
- `atributos` (`dict[str, Any]`): tokens, custo, erro, entrada, saída... o que o código quiser anotar.
- `duracao_ms` (`float`): preenchida pelo `Tracer` quando o span termina.
Exemplo:
```python
s = Span("llm", "claude-opus-5-5", "3f9a1c2b7d4e")
s.atributos["custo_usd"] = 0.031
s.duracao_ms   # 0.0 até o Tracer medir
```
:::

O `Tracer` guarda os spans da sessão e o `trace_id` da execução atual:

::arquivo src/atlas/tracing.py:32-40

:::biblioteca uuid (vem com o Python)
Gera [[UUID|UUIDs]]: identificadores sorteados tão grandes que dois iguais, na prática, nunca aparecem.

| Chamada | Recebe | Devolve |
|---|---|---|
| `uuid.uuid4()` | nada | um UUID sorteado (um objeto `UUID`) |
| `uuid.uuid4().hex` | nada | o mesmo número como texto: 32 caracteres de `0` a `9` e de `a` a `f` (`str`) |
:::

O Atlas guarda só os 12 primeiros caracteres (`[:12]` corta o texto). Eles já tornam uma repetição muito improvável num projeto deste tamanho, e um id curto é mais fácil de ler e de copiar para um `grep`.

:::funcao class Tracer(pasta: Path | None = None)
Para que serve: Abre, mede e guarda os spans de uma sessão e, se houver uma pasta, grava cada um num arquivo JSONL.
Campos:
- `pasta` (`Path | None`, ou seja, um `Path` ou `None`): onde gravar os arquivos `.jsonl`. Com `None`, os spans ficam só na memória, como nos testes.
- `spans` (`list[Span]`): todos os spans já terminados, na ordem em que terminaram.
- `trace_id` (`str`): o id da execução atual, 12 caracteres sorteados.
Métodos:
- `novo_trace() -> str`: sorteia um `trace_id` novo e o devolve. O agente chama no começo de cada execução.
- `span(tipo, nome, **atributos)`: abre um span (ficha logo abaixo).
- `_gravar(s) -> None`: escreve o span como uma linha do arquivo do dia.
- `resumo(trace_id=None, todos=False) -> dict`: totais de chamadas, tokens e custo (lição 3).
Exemplo:
```python
tracer = Tracer()                    # sem pasta: nada vai para o disco
antigo = tracer.trace_id
tracer.novo_trace() != antigo        # True
```
:::

O `Tracer` abre spans com um [[gerenciador de contexto]] do Python (o bloco `with`). Você entra no bloco, faz o trabalho, e ao sair o span é medido e gravado:

::arquivo src/atlas/tracing.py#Tracer.span

:::biblioteca contextlib (vem com o Python)
Ferramentas para criar gerenciadores de contexto, os objetos usados com `with`.

| Chamada | Recebe | Devolve |
|---|---|---|
| `@contextmanager` em cima de uma função | uma função com um único `yield` | uma função que, quando chamada, devolve um objeto para usar com `with` |
:::

:::biblioteca time (vem com o Python)
Funções para ler relógios e esperar.

| Chamada | Recebe | Devolve |
|---|---|---|
| `time.perf_counter()` | nada | segundos (`float`) de um relógio de alta precisão que nunca anda para trás. O número sozinho não quer dizer nada: só a diferença entre duas leituras |
| `time.sleep(segundos)` | quanto esperar (`float`) | nada; o programa fica parado esse tempo |
:::

Para medir intervalos, prefira `perf_counter()` a `time.time()`. O `time.time()` lê o relógio do sistema, que pode ser acertado no meio da medição e dar uma duração errada, até negativa.

:::conceito Como o `with` roda uma função com `yield`
1. `with tracer.span(...) as s:` roda a função até o `yield`. Aqui, ela cria o `Span`.
2. O valor do `yield` vai para a variável depois do `as` (no caso, `s`).
3. O corpo do bloco `with` roda.
4. Quando o bloco termina, a função continua depois do `yield`. Se o bloco levantou um erro, o erro "reaparece" no ponto do `yield`. Por isso o `try/finally` em volta dele: o `finally` roda nos dois casos, e o erro continua seu caminho até quem chamou.

E os dois asteriscos em `**atributos` juntam num dicionário todos os argumentos com nome que sobrarem: `tracer.span("llm", "opus", passo=1)` dá `atributos = {"passo": 1}`. Mais em [Python que aparece no curso](#ap-l05).
:::

:::funcao def span(self, tipo: str, nome: str, **atributos: Any) -> Iterator[Span]
Para que serve: Mede e registra um pedaço da execução. É usado sempre com `with`.
Recebe:
- `tipo` e `nome` (`str`): o que é o span.
- `**atributos`: os argumentos com nome que sobrarem, que viram o dicionário `atributos` do span.
Devolve: no `with ... as s`, o `Span` recém-criado. Dentro do bloco, você pode anotar mais coisas nele: `s.atributos["erro"] = False`.
Efeitos: ao sair do bloco, preenche `duracao_ms` (arredondada a 1 casa), acrescenta o span em `self.spans` e chama `_gravar`.
Cuidado: a assinatura diz `Iterator[Span]` porque, por dentro, é uma função geradora (tem `yield`). Quem a transforma em algo que funciona com `with` é o `@contextmanager`.
Exemplo:
```python
tracer = Tracer()
with tracer.span("ferramenta", "calcular", entrada={"expressao": "2+2"}) as s:
    s.atributos["erro"] = False
tracer.spans[-1].atributos   # {'entrada': {'expressao': '2+2'}, 'erro': False}
```
:::

Repare no `finally`: ele roda **mesmo se der erro** dentro do bloco. Assim, uma ferramenta que quebra também deixa o seu span registrado, que é justamente quando você mais precisa dele. O tempo é medido com `time.perf_counter()`, um relógio próprio para medir intervalos curtos.

Cada span vira uma linha num arquivo [[JSONL]] por dia, em `traces/AAAA-MM-DD.jsonl`:

::arquivo src/atlas/tracing.py#Tracer._gravar

Linha a linha:

- `if self.pasta is None: return`: sem pasta, o tracer só guarda na memória.
- `self.pasta.mkdir(parents=True, exist_ok=True)` cria a pasta, e as de cima se faltarem, sem erro se ela já existe. A biblioteca `pathlib` está em [Bibliotecas do curso](#ap-l04).
- `agora = datetime.now()`, da biblioteca `datetime` (vem com o Python), guarda a data e a hora atuais. `agora.isoformat(timespec="seconds")` transforma em texto como `"2026-12-08T14:03:12"`, e `f"{agora:%Y-%m-%d}"` dá `"2026-12-08"`, o nome do arquivo do dia.
- Por que guardar `agora` numa variável, em vez de chamar `datetime.now()` duas vezes? Perto da meia-noite, a primeira chamada pode dar 23:59:59 e a segunda já ser o dia seguinte: o span diria "dia 8" dentro do arquivo do dia 9. Com uma hora só, as duas partes concordam. Um teste do Atlas finge um relógio na virada do dia para conferir isso.
- `**s.atributos` dentro de um dicionário `{...}` despeja ali os itens de outro dicionário. Os atributos viram campos da mesma linha.
- `.open("a")` abre o arquivo para **acrescentar** no fim, sem apagar o que já existe. É assim que o JSONL cresce uma linha por span.
- `json.dumps(..., ensure_ascii=False, default=str)` mantém os acentos e transforma em texto, com `str()`, o que o JSON não sabe guardar, como um `Path`.

## Onde o agente cria os spans

O loop do agente abre um span `execucao` em volta de tudo. Dentro dele, cada chamada ao modelo abre um span `llm`:

::arquivo src/atlas/agente.py#Agente._chamar_modelo

:::funcao def _chamar_modelo(self, mensagens: list[dict[str, Any]], passo: int, orcamento: Orcamento) -> Any
Para que serve: Faz uma chamada ao modelo dentro de um span `llm` e anota nele tokens, cache, custo e `stop_reason`.
Recebe:
- `mensagens`: a conversa até agora (lista de dicionários com `role` e `content`).
- `passo` (`int`): o número da volta do loop, gravado no span.
- `orcamento` (`Orcamento`): o controle de gastos da execução, que recebe o custo desta chamada.
Devolve: a resposta do modelo (um `Message` do SDK).
Usa:
- `custo_resposta(resposta, self.modelo)`, do `llm.py`: devolve a tupla `(custo, modelo_real)`, já somando as tentativas quando houve fallback. A linha `custo, modelo_real = ...` separa a tupla em duas variáveis.
- `orcamento.registrar(custo)`: soma o custo ao gasto da execução.
- `span.atributos.update(...)`: o método `update` de um dicionário acrescenta (ou troca) várias chaves de uma vez.
Cuidado: `resposta.usage.cache_read_input_tokens or 0` troca `None` por `0`. Os campos de cache podem vir como `None`, e um `None` gravado no span quebraria as somas do `resumo` mais tarde.
:::

Duas construções da chamada merecem uma explicação ([Python que aparece no curso](#ap-l05)):

- `[{**f, "eager_input_streaming": True} for f in self.registro.schemas()]` é uma *list comprehension*: monta uma lista nova, copiando cada esquema de ferramenta (`**f`) e acrescentando uma chave.
- `on_text=lambda t: self._emitir("texto", delta=t)` passa uma função curta e sem nome. Ela recebe um pedaço de texto `t` e o repassa como evento. O cliente a chama a cada pedaço que chega pelo streaming.

Os atributos guardam o que você vai querer saber depois: o modelo que respondeu de fato (com o fallback de recusa, pode ser outro; a função `custo_resposta` descobre qual e soma o custo de cada tentativa), os [[token|tokens]] de entrada e de saída, quantos vieram do [[prompt caching|cache]], o custo, o [[stop_reason]] e a versão do prompt usada (`versao_prompt`). Essa versão é o que permite comparar o comportamento antes e depois de uma mudança no prompt.

Cada ferramenta abre um span `ferramenta`, com a entrada e os primeiros 300 caracteres da saída:

::arquivo src/atlas/agente.py#Agente._executar_uma

A linha `span.atributos.update(erro=resultado.erro, saida=conteudo[:300])` grava se deu erro e só os 300 primeiros caracteres da saída (`conteudo[:300]` corta o texto). A saída inteira deixaria os traces enormes e poderia guardar dados pessoais, um assunto da próxima lição.

Uma linha gravada fica mais ou menos assim (exemplo):

```json title="traces/2026-12-08.jsonl (uma linha, formatada)"
{
  "quando": "2026-12-08T14:03:12",
  "trace_id": "3f9a1c2b7d4e",
  "tipo": "ferramenta",
  "nome": "consultar_vendas",
  "duracao_ms": 95.2,
  "entrada": {"sql": "SELECT SUM(total) FROM vendas WHERE loja = 'Loja Jardins' AND data LIKE '2026-05%'"},
  "erro": false,
  "saida": "SUM(total)\n72903.5"
}
```

## Lendo os traces

No chat do terminal, o comando `/custo` mostra o total da sessão inteira (agente, roteador e conversa), calculado por `Tracer.resumo(todos=True)` (você vai ver esse método na lição de métricas). Para ver um trace inteiro, filtre o arquivo pelo `trace_id`:

```bash title="Terminal"
grep 3f9a1c2b7d4e traces/2026-12-08.jsonl
```

## Faça você

:::exercicio Um cronômetro com `with`
Escreva, com `@contextmanager`, a função `cronometro(nome, registro, relogio=time.perf_counter)`:

- **Recebe** `nome` (`str`), `registro` (uma `list` onde guardar o resultado) e `relogio`, uma função sem argumentos que devolve segundos (`float`).
- **Não entrega** nada ao bloco (`yield` sozinho). Ao sair do bloco, **mesmo com erro**, acrescenta ao `registro` a tupla `(nome, milissegundos)`, com os milissegundos arredondados a 1 casa.

Para conferir: depois de `with cronometro("dormir", registro): time.sleep(0.1)`, o `registro` tem algo como `[("dormir", 100.1)]`. Com um bloco que levanta erro, a tupla também aparece, e o erro continua saindo do `with`.
??? Dica 1: a forma
É a mesma do `Tracer.span`: leia o relógio antes do `yield`, coloque o `yield` dentro de um `try` e leia o relógio de novo no `finally`.
??? Dica 2: por que receber o relógio
Com `relogio` como parâmetro, um teste pode passar um relógio falso, que devolve números combinados, e conferir a duração exata. O caderno 9 faz isso.
??? Solução
```python
import time
from contextlib import contextmanager

@contextmanager
def cronometro(nome: str, registro: list, relogio=time.perf_counter):
    inicio = relogio()
    try:
        yield                                   # o corpo do with roda aqui
    finally:                                    # roda sempre, com ou sem erro
        ms = (relogio() - inicio) * 1000
        registro.append((nome, round(ms, 1)))

registro = []
with cronometro("dormir", registro):
    time.sleep(0.1)
try:
    with cronometro("quebra", registro):
        1 / 0
except ZeroDivisionError:
    pass
print(registro)   # algo como [('dormir', 100.1), ('quebra', 0.0)]: os números variam um pouco
```
:::

:::pratica
Abra o [Caderno 9 do laboratório](#lab-l10). Ele roda uma execução inteira do Atlas sem chave, com um cliente que devolve respostas prontas, grava o trace numa pasta temporária e mostra cada linha do JSONL. O cronômetro acima também está lá, com um teste que usa um relógio falso.
:::

## Limites do tracer do Atlas

O tracer do Atlas é propositalmente simples, para você entender a ideia. Em produção, ele tem limites:

- **Spans "achatados".** Cada span sabe o seu `trace_id`, mas não sabe quem é o [[span pai]]. A árvore acima foi montada pela ordem e pelo horário. Ferramentas padrão guardam o pai de cada span e desenham a árvore sozinhas.
- **Arquivo local.** Com vários servidores, cada um grava o seu arquivo. Você precisa juntar tudo num lugar só.
- **Sem [[amostragem de traces|amostragem]].** Tudo é gravado. Com milhões de execuções, você vai querer guardar só uma parte.

A próxima lição resolve esses pontos com um padrão aberto.

:::quiz
? Qual é a relação entre trace e span?
- São a mesma coisa com nomes diferentes
+ Um trace é a execução inteira e é formado por vários spans, um para cada operação
- Um span é formado por vários traces
> O trace conta a história inteira. Os spans são os capítulos: cada chamada ao modelo ou a uma ferramenta. Eles se ligam pelo `trace_id`.

? Por que o `Tracer.span` grava o span dentro de um `finally`?
+ Para que o span seja registrado mesmo quando a operação dá erro
- Para gravar mais rápido
- Porque o Python exige isso em gerenciadores de contexto
> O `finally` roda sempre. As operações que falham são as que você mais precisa investigar, então o span delas não pode se perder.

? Para que serve guardar a `versao_prompt` em cada span de LLM?
- Para calcular o custo
+ Para comparar o comportamento do agente antes e depois de uma mudança no prompt
- Para o modelo saber qual prompt está usando
> Com a versão no trace, você filtra as execuções por versão e vê se a mudança melhorou ou piorou custo, latência e qualidade.
:::

@@ licao opentelemetry-genai | OpenTelemetry e ferramentas de observabilidade | 18 min

O tracer do Atlas grava num formato que só o Atlas conhece. Se amanhã você quiser ver os traces numa ferramenta profissional, teria que escrever um conversor para cada uma. O [[OpenTelemetry]] (OTel) resolve isso: é um padrão aberto para traces, métricas e logs, mantido por uma fundação neutra e aceito por praticamente todas as ferramentas de monitoramento.

A ideia é fazer a [[instrumentação]] uma vez e enviar para onde quiser.

:::flow
Seu agente | cria spans com a biblioteca do OTel
[[Exportador]] | envia os spans pela rede, no [[OTLP]] (o formato de envio do OpenTelemetry)
Ferramenta | Langfuse, Phoenix, Datadog… mostram a árvore
:::

## Convenções para IA generativa

O OTel define [[convenções semânticas]]: nomes combinados para spans e atributos. Se todo mundo chama os tokens de entrada de `gen_ai.usage.input_tokens`, qualquer ferramenta consegue somar o custo de qualquer agente.

Para IA generativa, as convenções definem três tipos principais de span:

| Operação (`gen_ai.operation.name`) | Nome do span | No Atlas |
|---|---|---|
| `invoke_agent` | `invoke_agent atlas` | span `execucao` |
| `chat` | `chat claude-opus-5-5` | span `llm` |
| `execute_tool` | `execute_tool consultar_vendas` | span `ferramenta` |

E alguns atributos que você vai ver em todo lugar:

| Atributo | Significado | No Atlas |
|---|---|---|
| `gen_ai.provider.name` | quem fornece o modelo | `anthropic` |
| `gen_ai.request.model` | o modelo pedido | `settings.modelo` |
| `gen_ai.response.model` | o modelo que respondeu | `modelo` |
| `gen_ai.usage.input_tokens` | tokens de entrada | `tokens_entrada` + `cache_lido` + `cache_criado` |
| `gen_ai.usage.output_tokens` | tokens de saída | `tokens_saida` |
| `gen_ai.tool.name` | nome da ferramenta | `nome` do span |
| `gen_ai.agent.name` | nome do agente | `atlas` |
| `gen_ai.conversation.id` | liga várias execuções de uma conversa | id da sessão |

Um detalhe da tabela: na resposta da API da Anthropic, `input_tokens` **não** inclui os tokens lidos ou gravados no cache. Na convenção do OTel, `gen_ai.usage.input_tokens` inclui. Por isso, ao converter, você soma os três.

:::nota2026
As convenções de IA generativa do OpenTelemetry ainda estão com status **"Development"** em dezembro de 2026. Isso quer dizer que nomes podem mudar entre versões. Fixe as versões das bibliotecas e leia as notas de mudança antes de atualizar.
:::

:::fonte
OpenTelemetry, convenções semânticas para IA generativa, hoje no repositório [semantic-conventions-genai](https://github.com/open-telemetry/semantic-conventions-genai) (consultado em dezembro de 2026, status "Development"). A diferença na contagem de `input_tokens` está na documentação de OpenTelemetry da Anthropic.
:::

## Instrumentando à mão

Primeiro, instale a biblioteca e um exportador:

```bash title="Terminal"
uv add opentelemetry-sdk opentelemetry-exporter-otlp
```

Depois, configure o envio uma vez, no início do programa, e crie os spans com os nomes da convenção:

```python title="exemplo_otel.py (exemplo)"
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

# 1. Para onde mandar os spans (aqui, um Phoenix rodando no seu computador).
provider = TracerProvider()
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint="http://localhost:6006/v1/traces")))
trace.set_tracer_provider(provider)
otel = trace.get_tracer("atlas")

# 2. Spans aninhados: o "with" de dentro vira filho do de fora, sozinho.
with otel.start_as_current_span("invoke_agent atlas") as agente:
    agente.set_attribute("gen_ai.operation.name", "invoke_agent")
    agente.set_attribute("gen_ai.agent.name", "atlas")

    with otel.start_as_current_span("execute_tool consultar_vendas") as ferramenta:
        ferramenta.set_attribute("gen_ai.operation.name", "execute_tool")
        ferramenta.set_attribute("gen_ai.tool.name", "consultar_vendas")
        # ... aqui rodaria a ferramenta
```

:::biblioteca opentelemetry (instalada com uv add, não faz parte do Atlas)
O SDK oficial do OpenTelemetry para Python. O pacote `opentelemetry-sdk` cria e processa os spans, e o `opentelemetry-exporter-otlp` os envia pela rede. O Atlas não depende dele: é o passo seguinte, quando você quiser uma ferramenta profissional.

| Chamada | Recebe | Devolve |
|---|---|---|
| `TracerProvider()` | nada, neste exemplo | o provedor (*tracer provider*): o objeto que decide para onde os spans vão |
| `OTLPSpanExporter(endpoint=url)` | o endereço que recebe os spans (`str`) | um exportador que envia os spans no formato OTLP |
| `BatchSpanProcessor(exportador)` | um exportador | um processador que junta os spans em lotes e os envia em segundo plano |
| `provider.add_span_processor(processador)` | um processador | nada; liga o processador ao provedor |
| `trace.set_tracer_provider(provider)` | o provedor | nada; ele passa a valer para o programa inteiro |
| `trace.get_tracer(nome)` | um nome para quem cria os spans (`str`) | um tracer do OTel |
| `otel.start_as_current_span(nome)` | o nome do span (`str`) | usado com `with ... as span`: um span que fica sendo o "atual" enquanto o bloco roda |
| `span.set_attribute(chave, valor)` | o nome do atributo (`str`) e o valor (texto, número, booleano ou uma lista deles) | nada |
:::

O segredo dos spans aninhados está no `start_as_current_span`. Enquanto o bloco de fora está aberto, o span dele é o "atual", e todo span aberto lá dentro anota esse span como pai.

Repare na diferença para o tracer do Atlas: o OTel guarda o [[span pai]] de cada span automaticamente, então a árvore aparece pronta na ferramenta. Ele também envia os spans em lotes, em segundo plano, sem atrasar o agente.

:::exercicio Converta um span do Atlas para a convenção
Escreva `para_otel(span, modelo_pedido)`:

- **Recebe** um span `llm` do Atlas como dicionário, do jeito que ele aparece numa linha do JSONL (com `modelo`, `tokens_entrada`, `tokens_saida`, `cache_lido` e `cache_criado`), e o modelo que você pediu (`str`).
- **Devolve** um `dict` com seis atributos da convenção: `gen_ai.operation.name` (`"chat"`), `gen_ai.provider.name` (`"anthropic"`), `gen_ai.request.model`, `gen_ai.response.model`, `gen_ai.usage.input_tokens` e `gen_ai.usage.output_tokens`.

Para conferir: com `tokens_entrada=1200`, `cache_lido=8000` e `cache_criado=0`, o `gen_ai.usage.input_tokens` dá `9200`, como no quiz do fim da lição.
??? Dica 1: os tokens de entrada
Lembre da tabela: na convenção, a entrada inclui o cache. Some `tokens_entrada`, `cache_lido` e `cache_criado`.
??? Dica 2: campos que podem faltar
Traces gravados por versões antigas do Atlas, ou por outro programa, podem não ter `cache_criado`. Use `span.get("cache_criado", 0)`: o `get` devolve o segundo argumento quando a chave não existe.
??? Solução
```python
def para_otel(span: dict, modelo_pedido: str) -> dict:
    entrada = span.get("tokens_entrada", 0) + span.get("cache_lido", 0) + span.get("cache_criado", 0)
    return {
        "gen_ai.operation.name": "chat",
        "gen_ai.provider.name": "anthropic",
        "gen_ai.request.model": modelo_pedido,
        "gen_ai.response.model": span.get("modelo", modelo_pedido),   # sem "modelo", supõe o pedido
        "gen_ai.usage.input_tokens": entrada,
        "gen_ai.usage.output_tokens": span.get("tokens_saida", 0),
    }

linha = {"tipo": "llm", "nome": "claude-opus-5-5", "modelo": "claude-opus-5-5",
         "tokens_entrada": 1200, "tokens_saida": 350, "cache_lido": 8000, "cache_criado": 0}
print(para_otel(linha, "claude-opus-5-5")["gen_ai.usage.input_tokens"])   # 9200
```
Com o dicionário pronto, cada par vira um `span.set_attribute(chave, valor)` num span do OTel.
:::

:::dica Instrumentação automática
Você nem sempre precisa criar os spans de LLM à mão. O SDK da Anthropic já emite spans OpenTelemetry (em beta em dezembro de 2026) quando há um *tracer provider* (o objeto que decide para onde os spans vão) registrado. Bibliotecas como as da OpenInference fazem o mesmo para vários SDKs e frameworks. Você instrumenta à mão só o que é seu: o agente e as ferramentas.
:::

## As ferramentas

Há muitas opções. Quase todas aceitam OpenTelemetry, o que deixa você trocar de ferramenta sem reescrever a instrumentação.

| Ferramenta | Tipo | Destaque |
|---|---|---|
| [[Langfuse]] | código aberto, também como serviço | traces, custos, versões de prompt e avaliações num lugar só |
| [[Phoenix]] (Arize) | código aberto, roda no seu computador | traces e avaliações; usa as convenções [[OpenInference]] |
| LangSmith | serviço | integrado ao ecossistema LangChain/LangGraph |
| Braintrust | serviço | forte em avaliações e comparação de versões |
| W&B Weave | serviço com SDK aberto | para quem já usa Weights & Biases |
| Datadog LLM Observability | serviço | para quem já monitora o resto do sistema no Datadog |

A [[OpenInference]] é um conjunto de convenções criado pela Arize antes de as convenções oficiais do OTel amadurecerem. As duas convivem: a OpenInference roda sobre o OTel e usa nomes de atributo próprios.

Para experimentar sem conta em nenhum serviço, rode o Phoenix localmente com [[Docker]] e abra `http://localhost:6006`:

```bash title="Terminal"
docker run -p 6006:6006 arizephoenix/phoenix:latest
```

:::fonte
[Langfuse](https://langfuse.com), [Phoenix](https://github.com/Arize-ai/phoenix) e [OpenInference](https://github.com/Arize-ai/openinference) são projetos de código aberto. O curso *Evaluating AI Agents* (Arize e DeepLearning.AI, 2025) usa o Phoenix para os exercícios de traces.
:::

## Privacidade: o que você está gravando?

Traces guardam perguntas, entradas e saídas de ferramentas. Numa empresa real, isso inclui [[dados pessoais]]: nomes de clientes, e-mails, CPFs, salários. A [[LGPD]] vale também para logs.

O Atlas já grava a pergunta (`pergunta[:200]`), a entrada das ferramentas e o começo das saídas. Antes de ir para produção, decida:

- **O que gravar.** Muitas vezes, metadados bastam: tempo, tokens, custo, nome da ferramenta, erro. O SDK da Anthropic grava, por padrão, só metadados; o conteúdo das mensagens só entra se você pedir.
- **Como mascarar.** Troque dados pessoais por marcadores antes de gravar: é o [[mascaramento]].
- **Por quanto tempo guardar.** Defina uma política de [[retenção de dados]] e apague o que passou do prazo.
- **Quem pode ver.** Traces com conteúdo são dados sensíveis. Restrinja o acesso.

Uma função simples de mascaramento já ajuda bastante:

```python title="mascarar.py (exemplo)"
import re

PADROES = {
    "[EMAIL]": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "[CPF]": re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"),
    "[TELEFONE]": re.compile(r"\(?\b\d{2}\)?\s?9?\d{4}-?\d{4}\b"),
}

def mascarar(texto: str) -> str:
    for marcador, padrao in PADROES.items():
        texto = padrao.sub(marcador, texto)
    return texto

print(mascarar("Cliente joao@exemplo.com, CPF 123.456.789-09"))
# Cliente [EMAIL], CPF [CPF]
```

A biblioteca `re` (vem com o Python) trabalha com [[expressões regulares]], padrões que descrevem formatos de texto. `re.compile(padrao)` recebe o padrão (`str`) e devolve um objeto pronto para usar. `padrao.sub(troca, texto)` devolve um texto **novo**, com cada trecho encontrado trocado. O `r` antes das aspas (`r"\d{3}"`) faz o Python não mexer nas barras invertidas, que a expressão regular usa. Mais em [Bibliotecas do curso](#ap-l04).

:::funcao def mascarar(texto: str) -> str
Para que serve: Troca e-mails, CPFs e telefones por marcadores antes de o texto ir para um trace.
Recebe: `texto`, o que você ia gravar (`str`).
Devolve: um texto novo (`str`), com `[EMAIL]`, `[CPF]` e `[TELEFONE]` no lugar dos dados encontrados.
Usa: `PADROES.items()`, que devolve os pares `(marcador, padrao)` do dicionário. O `for marcador, padrao in ...` separa cada par em duas variáveis.
Cuidado: os padrões são simples e olham só o formato. Um celular escrito sem pontuação tem 11 algarismos, como um CPF, e vira `[CPF]`. Para um log, tudo bem: o dado foi escondido do mesmo jeito. Já um nome próprio passa direto.
Exemplo:
```python
mascarar("Ligue (11) 98765-4321")   # 'Ligue [TELEFONE]'
mascarar("celular 11987654321")     # 'celular [CPF]'
mascarar("Maria Silva, mesa 12")    # 'Maria Silva, mesa 12': o nome não é pego
```
:::

Expressões regulares pegam os formatos previsíveis, mas deixam passar nomes e textos livres. Para dados muito sensíveis, o mais seguro é não gravar o conteúdo.

:::quiz
? Qual é a principal vantagem de usar as convenções do OpenTelemetry em vez de um formato próprio?
- Os traces ficam menores
+ Qualquer ferramenta compatível entende os seus traces, e você pode trocar de ferramenta sem reinstrumentar
- O agente fica mais rápido
> Com nomes padronizados, como `gen_ai.usage.input_tokens`, a ferramenta sabe o que cada atributo significa, venha ele de qual aplicação vier.

? O span `llm` do Atlas registrou `tokens_entrada=1200`, `cache_lido=8000` e `cache_criado=0`. Que valor vai em `gen_ai.usage.input_tokens`?
- 1.200
+ 9.200
- 8.000
> Na API da Anthropic, `input_tokens` não conta os tokens do cache. Na convenção do OTel, conta. Então você soma: 1.200 + 8.000 + 0.

? O que significa o status "Development" das convenções de IA generativa do OTel?
- Que elas não funcionam em produção
+ Que nomes e atributos ainda podem mudar entre versões
- Que só servem para ambientes de desenvolvimento
> Dá para usar em produção, com cuidado: fixe as versões das bibliotecas e acompanhe as mudanças antes de atualizar.
:::

@@ licao metricas | Métricas que importam | 18 min

Um trace explica **uma** execução. Mas, com milhares de perguntas por dia, você não consegue ler todas. Para enxergar a tendência, você agrega os traces em métricas: números que resumem o comportamento do agente ao longo do tempo.

O risco aqui é o oposto: medir tudo e não olhar nada. Comece com poucas métricas, escolhidas porque mudam uma decisão.

## As métricas essenciais de um agente

| Métrica | Como calcular a partir dos traces | Por que importa |
|---|---|---|
| **Custo por tarefa** | soma de `custo_usd` dos spans `llm` de cada trace | é o que define se o produto se paga |
| **Latência p50 e p95** | `duracao_ms` do span `execucao` | é o que o usuário sente |
| **Taxa de sucesso** | não está no trace: vem de avaliações online e de feedback | é o que mais importa, e o mais difícil |
| **Passos por tarefa** | número de spans `llm` com o atributo `passo` por trace (as chamadas do loop do agente) | passos demais indicam confusão ou loops |
| **Taxa de erro de ferramentas** | spans `ferramenta` com `erro` ÷ total de spans `ferramenta` | uma ferramenta quebrada derruba o agente todo |
| **Uso do cache** | `cache_lido` ÷ (`tokens_entrada` + `cache_lido` + `cache_criado`) | cache caindo significa custo e latência subindo |

## Média engana: use percentis

Imagine 100 pedidos de café. 90 ficam prontos em 2 minutos e 10 levam 20 minutos. A média dá 3,8 minutos e parece boa. Mas 1 em cada 10 clientes esperou 20 minutos e foi embora irritado.

Um [[percentil]] mostra isso. O **p50** (a mediana) diz que metade dos pedidos ficou pronta em até tanto tempo. O **p95** diz quanto tempo 95% dos pedidos levaram, no máximo. Os 5% restantes, a "cauda", são justamente os que geram reclamação. Em agentes, a cauda costuma vir de casos com muitos passos ou de uma ferramenta lenta.

:::dica
Olhe p50 e p95 juntos. Se o p50 está bom e o p95 está ruim, o problema não é o modelo em geral, e sim alguns casos específicos. Abra os traces mais lentos e leia.
:::

## O resumo de uma execução

O Atlas calcula um resumo por trace ou, com `todos=True`, da sessão inteira, que é o que o `/custo` do chat mostra:

::arquivo src/atlas/tracing.py#Tracer.resumo

:::funcao def resumo(self, trace_id: str | None = None, todos: bool = False) -> dict[str, Any]
Para que serve: Soma os números de uma execução, ou da sessão toda, a partir dos spans guardados na memória.
Recebe:
- `trace_id` (`str` ou `None`): qual execução resumir. Sem ele, a atual (`self.trace_id`).
- `todos` (`bool`): com `True`, ignora o `trace_id` e soma todos os spans da sessão.
Devolve: um `dict` com `trace_id`, `chamadas_llm`, `chamadas_ferramenta`, `tokens_entrada`, `tokens_saida`, `tokens_cache_lidos`, `tokens_cache_criados`, `custo_usd` e `duracao_ms`.
Cuidado: lê só `self.spans`, que ficam na memória enquanto o programa roda. Para os traces de ontem, gravados em arquivo, você precisa de um script como o de baixo.
Exemplo:
```python
tracer.resumo()["custo_usd"]             # custo da execução atual
tracer.resumo(todos=True)["custo_usd"]   # custo da sessão inteira, como no /custo
```
:::

Quatro construções de Python aparecem nesse método ([Python que aparece no curso](#ap-l05)):

- `trace_id or self.trace_id`: o `or` devolve o primeiro valor que não é vazio nem `None`. Se você não passou um `trace_id`, vale o atual.
- `[s for s in spans if s.tipo == "llm"]` é uma *list comprehension* com filtro: uma lista nova só com os spans de modelo.
- `sum(1 for s in spans if s.tipo == "ferramenta")` **conta**: soma 1 para cada span que passa no `if`.
- `s.atributos.get("tokens_entrada", 0)` devolve `0` quando o span não tem essa chave, em vez de dar erro.

Um detalhe sutil: `duracao_ms` aqui é a **soma** dos spans de modelo e de ferramenta. Quando as ferramentas rodam em [[paralelização|paralelo]], a soma passa do tempo real que o usuário esperou. Para latência, use a duração do span `execucao`, que mede o relógio de verdade.

## Calculando as métricas de vários traces

Este script lê todos os arquivos de `traces/` e imprime as métricas essenciais. É uma versão de estudo, para você escrever e entender; o projeto tem uma versão completa em `src/atlas/painel.py`, que gera uma página com gráficos e alertas e é o assunto do [módulo 18](#m18). Crie o arquivo na raiz do Atlas para experimentar:

```python title="metricas.py (exemplo)"
"""Métricas a partir dos traces do Atlas (traces/*.jsonl)."""
import json
import math
from collections import defaultdict
from pathlib import Path


def percentil(valores: list[float], p: float) -> float:
    """Valor abaixo do qual ficam p% das medições (método do posto mais próximo)."""
    ordenados = sorted(valores)
    posto = math.ceil(p / 100 * len(ordenados))
    return ordenados[max(posto, 1) - 1]


# 1. Agrupa os spans de cada execução pelo trace_id.
traces = defaultdict(list)
for arquivo in sorted(Path("traces").glob("*.jsonl")):
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        span = json.loads(linha)
        traces[span["trace_id"]].append(span)

# 2. Calcula os números de cada execução.
duracoes, custos, passos = [], [], []
ferramentas = erros = entrada = cache_lido = cache_criado = 0
for spans in traces.values():
    execucao = [s for s in spans if s["tipo"] == "execucao"]
    llm = [s for s in spans if s["tipo"] == "llm"]
    if not execucao or not llm:
        continue                                    # execução incompleta
    duracoes.append(execucao[0]["duracao_ms"] / 1000)
    custos.append(sum(s.get("custo_usd", 0) for s in llm))
    passos.append(sum(1 for s in llm if "passo" in s))   # só o loop do agente: roteador e crítico não têm "passo"
    for s in spans:
        if s["tipo"] == "ferramenta":
            ferramentas += 1
            erros += bool(s.get("erro"))
    for s in llm:
        entrada += s.get("tokens_entrada", 0)
        cache_lido += s.get("cache_lido", 0)
        cache_criado += s.get("cache_criado", 0)

# 3. Imprime o resumo.
n = len(duracoes)
if n == 0:
    raise SystemExit("Nenhuma execução completa em traces/.")
print(f"Execuções: {n}")
print(f"Custo por tarefa: média US$ {sum(custos) / n:.4f} | p95 US$ {percentil(custos, 95):.4f}")
print(f"Latência: p50 {percentil(duracoes, 50):.1f} s | p95 {percentil(duracoes, 95):.1f} s")
print(f"Passos por tarefa: média {sum(passos) / n:.1f} | máximo {max(passos)}")
print(f"Erros de ferramenta: {erros / max(ferramentas, 1):.1%}")
print(f"Entrada vinda do cache: {cache_lido / max(entrada + cache_lido + cache_criado, 1):.0%}")
```

```bash title="Terminal"
uv run python metricas.py
```

Como os traces já têm tudo, o script não chama a API e não custa nada.

:::atencao Um detalhe do Atlas
No modo conversa do terminal, o roteador roda antes de o agente sortear o `trace_id` da pergunta. Os spans `roteador` e `conversa` ficam gravados com o `trace_id` da execução anterior, e o custo deles entra na conta dela. No total do dia isso não muda nada; no custo por tarefa, é uma pequena imprecisão. Por isso os passos contam só os spans com o atributo `passo`.
:::

O que há de novo nesse script:

- `defaultdict(list)`, da biblioteca `collections` (vem com o Python), é um dicionário que cria uma lista vazia na primeira vez que você usa uma chave nova. Por isso `traces[span["trace_id"]].append(span)` funciona sem testar antes se a chave existe.
- `math.ceil(x)`, da biblioteca `math` (vem com o Python), arredonda para cima e devolve um `int`: `math.ceil(2.1)` dá `3`.
- `erros += bool(s.get("erro"))` soma 1 quando houve erro, porque nas contas `True` vale 1 e `False` vale 0.
- `max(ferramentas, 1)` evita dividir por zero quando não houve nenhuma ferramenta.
- Nas f-strings, `:.4f` mostra 4 casas decimais e `:.1%` multiplica por 100 e põe o sinal de porcentagem, com 1 casa.

As bibliotecas `json` e `pathlib` estão em [Bibliotecas do curso](#ap-l04).

:::funcao def percentil(valores: list[float], p: float) -> float
Para que serve: Diz o valor abaixo do qual ficam `p`% das medições, pelo método do posto mais próximo.
Recebe:
- `valores`: as medições, por exemplo a latência de cada execução, em segundos.
- `p`: o percentil, de 0 a 100 (`50` para a mediana, `95` para o p95).
Devolve: um dos próprios valores da lista (`float`): o que está no posto `teto(p ÷ 100 × n)`, contando de 1.
Cuidado: há outros métodos, como o `statistics.quantiles`, que interpolam entre dois vizinhos e dão números um pouco diferentes. Escolha um e use sempre o mesmo para comparar um dia com outro.
Exemplo:
```python
percentil([3.8, 4.1, 4.9, 6.2, 41.0], 50)   # 4.9
percentil([3.8, 4.1, 4.9, 6.2, 41.0], 95)   # 41.0
```
:::

:::exercicio As métricas de uma execução
Escreva `metricas_do_trace(spans)`:

- **Recebe** a lista de spans de **uma** execução, como dicionários (as linhas do JSONL com o mesmo `trace_id`).
- **Devolve** um `dict` com `custo_usd` (a soma do custo dos spans `llm`, arredondada a 6 casas), `passos` (quantos spans `llm` há), `erros_ferramenta` (quantos spans `ferramenta` têm `erro` verdadeiro) e `segundos` (a `duracao_ms` do span `execucao` dividida por 1000).

Para conferir, use estes spans, parecidos com o trace da primeira lição:

```python
spans = [
    {"tipo": "llm", "nome": "claude-opus-5-5", "duracao_ms": 2310.0, "custo_usd": 0.031},
    {"tipo": "ferramenta", "nome": "consultar_vendas", "duracao_ms": 95.0, "erro": False},
    {"tipo": "ferramenta", "nome": "ler_documento", "duracao_ms": 12.0, "erro": True},
    {"tipo": "llm", "nome": "claude-opus-5-5", "duracao_ms": 5820.0, "custo_usd": 0.042},
    {"tipo": "execucao", "nome": "agente", "duracao_ms": 8420.0},
]
```

A resposta é `{"custo_usd": 0.073, "passos": 2, "erros_ferramenta": 1, "segundos": 8.42}`.
??? Dica 1: separe por tipo
Comece com duas *list comprehensions*: `llm = [s for s in spans if s["tipo"] == "llm"]` e o mesmo para `"ferramenta"`.
??? Dica 2: contar, somar e achar
`sum(s.get("custo_usd", 0) for s in llm)` soma; `sum(1 for s in ferramentas if s.get("erro"))` conta. Para achar o span `execucao`, `next(s for s in spans if s["tipo"] == "execucao")` devolve o primeiro item que satisfaz a condição.
??? Solução
```python
def metricas_do_trace(spans: list[dict]) -> dict:
    llm = [s for s in spans if s["tipo"] == "llm"]
    ferramentas = [s for s in spans if s["tipo"] == "ferramenta"]
    execucao = next(s for s in spans if s["tipo"] == "execucao")
    return {
        "custo_usd": round(sum(s.get("custo_usd", 0) for s in llm), 6),
        "passos": len(llm),
        "erros_ferramenta": sum(1 for s in ferramentas if s.get("erro")),
        "segundos": execucao["duracao_ms"] / 1000,
    }

print(metricas_do_trace(spans))
# {'custo_usd': 0.073, 'passos': 2, 'erros_ferramenta': 1, 'segundos': 8.42}
```
Com essa função, o script acima fica mais curto: agrupe os spans por `trace_id` e chame `metricas_do_trace` para cada grupo.
:::

:::pratica
No [Caderno 9 do laboratório](#lab-l10), você escreve o `percentil` sem olhar, com um teste pronto, e compara o resultado com o `statistics.quantiles`. O caderno também soma o custo de várias chamadas a partir do `usage`.
:::

## E a taxa de sucesso?

O trace mostra o que aconteceu, mas não se a resposta estava **certa**. Para isso há três caminhos, que se complementam:

1. **[[Avaliação online]].** Todo dia, sorteie uma amostra de traces de produção e passe pelo seu [[LLM-juiz]] calibrado (módulo 11). Você ganha uma estimativa da qualidade real.
2. **Feedback do usuário.** Botões de "útil / não útil" na interface. Poucos usuários clicam, mas um "não útil" é um ótimo ponto de partida para a análise de erros.
3. **Sinais indiretos.** Execuções que param por [[orçamento]] ou pelo limite de passos, ou usuários que reformulam a mesma pergunta logo em seguida, costumam indicar falha.

:::pratica Desafio
O span `execucao` do Atlas não registra **por que** a execução parou (`fim`, `orcamento`, `max_passos`, `recusa`, `max_tokens`). Esse dado está no `ResultadoAgente`, mas não chega ao trace. Como você mudaria o `Agente.executar` para gravar o motivo de parada como atributo do span? Com isso, o script acima poderia contar quantas execuções terminam mal.
:::

## Painéis, metas e alertas

Com as métricas calculadas, você monta um [[painel de monitoramento]] com poucos gráficos ao longo do tempo: custo por dia, latência p50 e p95, taxa de erro de ferramentas, sucesso estimado. Para não ficar olhando o painel o dia todo, defina metas, os [[SLO|SLOs]], e alertas para quando elas forem quebradas.

Um exemplo de metas para o Atlas (os valores são escolhas da equipe, não um padrão):

| Meta (SLO) | Alerta quando |
|---|---|
| 95% das respostas em até 20 s | p95 da última hora passar de 20 s |
| Custo médio por tarefa até US$ 0,10 | média do dia passar de US$ 0,10 |
| Erros de ferramenta abaixo de 2% | taxa da última hora passar de 2% |
| Sucesso estimado acima de 90% | avaliação online do dia ficar abaixo de 90% |

:::atencao
- **Métricas demais.** Se nenhuma decisão muda quando um gráfico sobe, tire o gráfico.
- **Alertas barulhentos.** Alerta que dispara toda hora é ignorado. Ajuste os limites até que cada alerta mereça atenção.
- **Só médias.** Use percentis para latência e custo.
- **Confundir "rápido e barato" com "bom".** Um agente que responde errado em 2 segundos não está saudável. Acompanhe sempre a qualidade junto.
:::

:::quiz
? A latência média do Atlas é 6 segundos, mas o p95 é 45 segundos. O que isso indica?
- O modelo está lento em todas as perguntas
+ A maioria das perguntas é rápida, mas uma parte é muito lenta e precisa ser investigada nos traces
- O p95 está errado, porque é muito maior que a média
> A média esconde a cauda. Um p95 alto aponta casos específicos, como muitos passos ou uma ferramenta lenta. Abra os traces mais lentos.

? Por que a taxa de sucesso não sai direto dos traces?
+ Porque o trace registra o que aconteceu, mas não se a resposta estava correta
- Porque os traces não guardam a resposta
- Porque é proibido pela LGPD
> Saber se a resposta estava certa exige um julgamento: um LLM-juiz calibrado, uma pessoa ou o feedback do usuário.

? Para medir quanto tempo o usuário esperou numa execução com ferramentas em paralelo, qual valor usar?
- A soma das durações dos spans de modelo e de ferramenta
+ A duração do span `execucao`
- A duração do span de LLM mais longo
> Com ferramentas em paralelo, somar as durações conta o mesmo intervalo de tempo mais de uma vez. O span `execucao` mede o tempo real, do início ao fim.
:::
