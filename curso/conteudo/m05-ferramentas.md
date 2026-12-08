---
id: m05
titulo: Ferramentas (tool use)
curto: Ferramentas
linha: padroes
resumo: Como o modelo pede ações ao seu código, como escrever o loop do agente do zero, como desenhar boas ferramentas e como compartilhá-las com qualquer agente via MCP.
objetivos:
- Explicar o ciclo tool_use → execução → tool_result e quem faz cada parte
- Escrever o loop do agente à mão, tratando cada stop_reason
- Desenhar ferramentas com nomes, descrições, saídas e erros que ajudam o modelo
- Ler e entender as ferramentas reais do Atlas e o loop em agente.py
- Escolher entre loop à mão, Tool Runner e ferramentas de servidor
- Expor as ferramentas do Atlas como servidor MCP e usá-las em outro cliente
---

@@ licao o-que-e-tool-use | O que é tool use | 10 min

No módulo 1 você viu que um [[LLM]] sozinho não sabe quanto a loja Centro vendeu ontem. Ele não tem acesso ao banco de dados, não navega na internet e não faz contas com segurança. Ele só gera texto.

[[Tool use]] é o que resolve isso. Você descreve ao modelo algumas [[ferramentas]] (buscar documentos, consultar vendas, calcular) e ele passa a poder **pedir** que você as use. É a peça que transforma um chatbot em um [[agente]].

## O modelo pede, o seu código executa

A ideia mais importante desta lição cabe em uma frase: **o modelo nunca executa nada**. Ele escreve um pedido estruturado dizendo qual ferramenta quer e com quais argumentos. Quem roda a função de verdade é o seu programa, o [[harness]]. Depois o seu programa devolve o resultado ao modelo, que continua o raciocínio.

:::flow loop
Pergunta | "quanto custam 3 cappuccinos?"
Modelo | pede: preco_produto(produto="cappuccino")
Seu código | roda a função e obtém "R$ 12.50"
Modelo | lê o resultado e pede multiplicar(3, 12.5) ou responde
:::

:::analogia
Pense em um médico e um laboratório. O médico (o modelo) não tira sangue de ninguém: ele preenche um **pedido de exame** dizendo qual exame quer e para quem. O laboratório (o seu código) faz o exame e manda o **laudo**. Com o laudo na mão, o médico decide se pede outro exame ou se já dá o diagnóstico.
:::

Esse vaivém entre modelo e código é o [[loop do agente]]. A próxima lição constrói esse loop do zero.

## Como você descreve uma ferramenta

Cada ferramenta tem três partes. O modelo só enxerga essas três partes, nunca o código da função:

- **`name`**: um nome curto e claro, como `preco_produto`.
- **`description`**: o que a ferramenta faz e *quando* usar. O modelo lê esse texto para decidir se ela serve.
- **`input_schema`**: um [[JSON Schema]] que diz quais argumentos a ferramenta aceita e de que tipo.

```json title="definição de uma ferramenta"
{
  "name": "preco_produto",
  "description": "Devolve o preço em reais de um produto do cardápio do Café Aurora.",
  "input_schema": {
    "type": "object",
    "properties": {
      "produto": {"type": "string", "description": "nome do produto, ex.: 'cappuccino'"}
    },
    "required": ["produto"]
  }
}
```

Você manda essa lista no parâmetro `tools` da chamada à [[API]], junto com as [[mensagens]].

## Os dois blocos que fazem a conversa

Quando o modelo decide usar uma ferramenta, a resposta dele vem com um bloco do tipo `tool_use` e o [[stop_reason]] vale `"tool_use"`. É o "pedido de exame":

```json title="resposta do modelo (role: assistant)"
{
  "type": "tool_use",
  "id": "toolu_01A9",
  "name": "preco_produto",
  "input": {"produto": "cappuccino"}
}
```

O seu código executa a função e devolve um bloco [[tool_result]], dentro de uma nova mensagem com `role: "user"`. É o "laudo":

```json title="sua resposta (role: user)"
{
  "type": "tool_result",
  "tool_use_id": "toolu_01A9",
  "content": "R$ 12.50"
}
```

O campo `tool_use_id` liga o laudo ao pedido. Ele precisa ser exatamente o `id` que veio no `tool_use`. Sem isso, a API recusa a mensagem.

## Três tipos de ferramenta

:::cols
**Ler.** Buscam informação: busca em documentos, consulta [[SQL]], leitura de uma página. São as mais seguras e as mais comuns.
|||
**Calcular.** Transformam dados: calculadora, conversão de datas, estatísticas. Evitam que o modelo faça contas "de cabeça", que é onde ele mais erra.
|||
**Agir.** Mudam algo no mundo: salvar um arquivo, enviar um e-mail, criar um pedido. Exigem cuidado extra, como pedir [[aprovação humana]] antes de rodar.
:::

O Atlas tem as três: `buscar_documentos` e `consultar_vendas` leem, `calcular` calcula e `salvar_relatorio` age. Você vai ver cada uma na lição 4.

## Erros comuns de quem está começando

- **Achar que o modelo roda o código.** Ele só pede. Se a sua função tem um bug, o erro é seu, não do modelo.
- **Esquecer que o modelo pode pedir errado.** Ele pode mandar um produto que não existe ou um argumento no formato errado. O seu código precisa validar a entrada e devolver um erro que ajude o modelo a corrigir.
- **Dar ferramentas demais.** Com 40 ferramentas parecidas, o modelo se confunde e o [[prompt]] fica enorme. Comece com poucas, bem descritas.

:::dica Quer que o modelo use uma ferramenta?
Diga no prompt e na descrição da ferramenta **quando** ela deve ser usada ("Use SEMPRE que a pergunta envolver números de vendas"). Isso funciona melhor do que tentar forçar a chamada. Alguns modelos de 2026 nem aceitam forçar uma ferramenta específica pelo parâmetro `tool_choice`, e você precisa conferir no código se a chamada aconteceu.
:::

:::quiz
? Quem executa a função `consultar_vendas` quando o modelo pede?
- O próprio modelo, nos servidores do provedor.
+ O seu programa (o harness), que depois devolve o resultado ao modelo.
- O banco de dados, que lê o pedido direto da API.
> O modelo só escreve o pedido (`tool_use`). O seu código decide se executa, executa e devolve o `tool_result`. Isso é o que permite validar, limitar e pedir aprovação antes de qualquer ação.

? O que o modelo enxerga de uma ferramenta?
- O código-fonte da função Python.
+ O nome, a descrição e o esquema de entrada.
- Apenas o nome.
> Por isso nome e descrição são tão importantes: são a única "documentação" que o modelo tem para decidir quando e como usar a ferramenta.

? Para que serve o `tool_use_id` no `tool_result`?
- Para cobrar a ferramenta separadamente.
- Para o modelo saber quanto tempo a ferramenta levou.
+ Para ligar cada resultado ao pedido certo, principalmente quando há vários pedidos ao mesmo tempo.
> O modelo pode pedir várias ferramentas numa só resposta. O id diz qual resultado responde a qual pedido.
:::

@@ licao loop-do-zero | O loop do agente do zero | 14 min

Todo agente que você conhece, do Claude Code ao Atlas, tem no centro um loop parecido com o desta lição. Ele cabe em menos de 100 linhas de [[Python]]. Escrever esse loop uma vez à mão é a melhor forma de entender o que acontece dentro de qualquer [[agente]] ou framework.

## Veja o loop funcionando

Antes do código, avance passo a passo no simulador. Repare em duas coisas: o histórico de [[mensagens]] cresce a cada volta e os [[tokens]] de entrada se somam, porque o histórico inteiro é reenviado em toda chamada.

::widget loop-agente

## O código completo

Este é o exemplo 05 do projeto. Ele tem duas ferramentas simples, `preco_produto` e `multiplicar`, e um loop que roda até o modelo responder sem pedir ferramentas.

::arquivo exemplos/05_ferramenta_manual.py

O exemplo usa o SDK `anthropic` (a mesma chamada `client.messages.create` do módulo 1, agora com o parâmetro `tools`) e a biblioteca `json`, que aqui só formata o `print`. As duas estão em [Bibliotecas do curso](#ap-l04). As duas peças novas são a função `executar` e os blocos `tool_use` que chegam na resposta:

:::funcao def executar(nome: str, entrada: dict) -> tuple[str, bool]
Para que serve: Roda a ferramenta que o modelo pediu e devolve o resultado como texto, junto com um aviso de erro.
Recebe:
- `nome`: o nome da ferramenta, que vem em `bloco.name` (`str`).
- `entrada`: os argumentos, que vêm em `bloco.input` (`dict`), como `{"produto": "cappuccino"}`.
Devolve: uma tupla `(texto, erro)`: o resultado (`str`) e `True` se algo deu errado, `False` se não.
Exemplo:
```python
executar("preco_produto", {"produto": "cappuccino"})   # ('R$ 12.50', False)
executar("preco_produto", {"produto": "chocolate"})    # ('Produto não encontrado. Opções: espresso, ...', True)
executar("multiplicar", {"a": 3, "b": 12.5})           # ('37.5', False)
```
Cuidado: esta versão não valida a entrada. Se o modelo mandar `{"item": "cappuccino"}`, `entrada["produto"]` levanta `KeyError` e o exemplo quebra. O Atlas resolve isso validando com Pydantic (lição 4).
:::

:::funcao class ToolUseBlock(type, id, name, input)
Para que serve: Representa, no SDK `anthropic`, um pedido de ferramenta dentro de `resposta.content`. É o "pedido de exame" da lição anterior.
Campos:
- `type` (`str`): sempre `"tool_use"`. É por ele que o loop separa os pedidos dos blocos de texto.
- `id` (`str`): o identificador do pedido, como `"toolu_01A9"`. Volta no `tool_use_id` do resultado.
- `name` (`str`): o nome da ferramenta pedida.
- `input` (`dict`): os argumentos, já convertidos de JSON para dicionário.
- O SDK tem outros campos opcionais que o curso não usa.
Exemplo:
```python
from anthropic.types import ToolUseBlock

bloco = ToolUseBlock(type="tool_use", id="toolu_01", name="preco_produto", input={"produto": "cappuccino"})
bloco.input["produto"]   # 'cappuccino'
```
:::

## Linha por linha

:::steps
--- Declare as ferramentas
A lista `FERRAMENTAS` usa o formato da lição anterior: nome, descrição e [[JSON Schema]]. Repare na descrição de `multiplicar`: "Use sempre para contas em vez de calcular de cabeça". Ela diz ao modelo *quando* usar a ferramenta, não só o que ela faz.
--- Escreva as funções de verdade
A função `executar` recebe o nome e a entrada que o modelo pediu e devolve dois valores: o texto do resultado e se houve erro. Um produto que não existe **não** gera uma exceção. Gera um texto útil ("Produto não encontrado. Opções: espresso, cappuccino...") marcado como erro. Assim o modelo lê o problema e tenta de novo com um nome válido.
--- Limite o número de voltas
`for passo in range(10)` garante que o loop termina. Sem limite, um modelo confuso pode pedir ferramentas para sempre, e cada volta custa dinheiro. No Atlas o limite é configurável (`max_passos`) e existe também um [[orçamento]] em dólares.
--- Guarde a resposta inteira
`mensagens.append({"role": "assistant", "content": resposta.content})` guarda **todos** os blocos da resposta, não só o texto. O histórico precisa ter os blocos `tool_use`, e também os blocos de [[raciocínio]], para a próxima chamada fazer sentido.
--- Execute e devolva todos os resultados juntos
Quando o [[stop_reason]] é `"tool_use"`, o código percorre os blocos, executa cada pedido e monta uma lista de [[tool_result]]. Essa lista vai numa **única** mensagem de usuário. Depois, `continue` volta ao início do loop e chama o modelo de novo.
--- Trate os outros finais
Qualquer outro `stop_reason` encerra o loop, exceto `pause_turn`, que pede só para continuar.
:::

## Os motivos de parada

O campo `stop_reason` diz **por que** o modelo parou de escrever. O loop decide o que fazer a seguir com base nele:

| stop_reason | O que significa | O que o loop faz |
|---|---|---|
| `end_turn` | O modelo terminou a resposta. | Sai do loop e mostra o texto. |
| `tool_use` | O modelo pediu uma ou mais ferramentas. | Executa, devolve os resultados e chama de novo. |
| `pause_turn` | O servidor pausou um turno longo (comum com ferramentas de servidor). | Põe a resposta pausada no histórico e chama de novo, sem mensagem nova do usuário: o servidor continua de onde parou. |
| `max_tokens` | A resposta bateu no limite de tokens e foi cortada. | Avisa. Não execute ferramentas desse turno: o pedido pode estar incompleto. |
| `refusal` | O modelo recusou o pedido por segurança. | Avisa o usuário. Também não execute ferramentas desse turno. |

## Vários pedidos de uma vez

Os modelos atuais costumam pedir **várias ferramentas numa mesma resposta** quando os pedidos não dependem um do outro. Na pergunta "quanto custam 3 cappuccinos e 2 pães de queijo?", o modelo pode pedir os dois preços de uma vez:

```json title="uma resposta com dois pedidos"
[
  {"type": "text", "text": "Vou consultar os dois preços."},
  {"type": "tool_use", "id": "toolu_01", "name": "preco_produto", "input": {"produto": "cappuccino"}},
  {"type": "tool_use", "id": "toolu_02", "name": "preco_produto", "input": {"produto": "pão de queijo"}}
]
```

A sua resposta precisa ter **os dois** resultados, na mesma mensagem:

```json title="os dois resultados numa única mensagem de usuário"
[
  {"type": "tool_result", "tool_use_id": "toolu_01", "content": "R$ 12.50"},
  {"type": "tool_result", "tool_use_id": "toolu_02", "content": "R$ 9.00"}
]
```

Mandar cada resultado numa mensagem separada atrapalha: o modelo aprende, pelo próprio histórico, a pedir uma ferramenta por vez, e o agente fica mais lento.

## O campo `is_error`

Quando uma ferramenta falha, marque o resultado com `"is_error": true` e escreva no `content` o que deu errado e como corrigir. O modelo trata esse resultado como um erro: costuma ajustar o pedido, tentar outro caminho ou explicar ao usuário que não conseguiu.

:::conceito Erro é informação, não exceção
Se a sua função lançar uma exceção e o programa quebrar, o agente morre no meio da tarefa. Se ela devolver o erro como texto, o agente tem a chance de se corrigir. Esta é uma regra de ouro do harness: **nenhuma exceção de ferramenta escapa do loop**.
:::

:::exercicio Do pedido ao resultado
Escreva `resultados_de_ferramentas(blocos, executar)`, o miolo do `if resposta.stop_reason == "tool_use"`:

- **Recebe** `blocos`, a lista `resposta.content` (blocos de texto e de `tool_use` misturados), e `executar`, uma função como a do exemplo, que recebe `(nome, entrada)` e devolve `(texto, erro)`.
- **Devolve** a lista de [[tool_result]] (`list[dict]`), um para cada bloco `tool_use`, na mesma ordem, cada um com `type`, `tool_use_id`, `content` e `is_error`.

Para conferir sem chamar a API, monte os blocos à mão com as classes do SDK e use o `executar` do exemplo:

```python
from anthropic.types import TextBlock, ToolUseBlock

blocos = [
    TextBlock(type="text", text="Vou consultar os dois preços."),
    ToolUseBlock(type="tool_use", id="toolu_01", name="preco_produto", input={"produto": "cappuccino"}),
    ToolUseBlock(type="tool_use", id="toolu_02", name="preco_produto", input={"produto": "chocolate quente"}),
]
for r in resultados_de_ferramentas(blocos, executar):
    print(r)
```

Devem sair dois dicionários: o primeiro com `'content': 'R$ 12.50'` e `'is_error': False`; o segundo com a lista de opções e `'is_error': True`. O bloco de texto não gera resultado.
??? Dica
Percorra `blocos` com `for`, pule o que não for `bloco.type == "tool_use"` e use `bloco.id`, `bloco.name` e `bloco.input`. A chamada `texto, erro = executar(...)` separa a tupla em duas variáveis.
??? Solução
```python
def resultados_de_ferramentas(blocos: list, executar) -> list[dict]:
    resultados = []
    for bloco in blocos:
        if bloco.type == "tool_use":
            texto, erro = executar(bloco.name, bloco.input)
            resultados.append({
                "type": "tool_result",
                "tool_use_id": bloco.id,
                "content": texto,
                "is_error": erro,
            })
    return resultados
```
No loop, a lista inteira vai numa única mensagem: `mensagens.append({"role": "user", "content": resultados_de_ferramentas(resposta.content, executar)})`. O [Caderno 2 do laboratório](#lab-l03) é dedicado a este loop.
:::

## Erros comuns

- **Loop sem limite.** Sempre tenha um número máximo de passos e, em produção, um orçamento.
- **Guardar só o texto da resposta.** Se você descartar os blocos `tool_use`, a próxima chamada falha, porque haverá `tool_result` sem o pedido correspondente.
- **Executar ferramentas de uma resposta cortada.** Com `max_tokens` ou `refusal`, o pedido pode estar pela metade. Não rode nada desse turno.
- **Mudar a lista de ferramentas no meio da conversa sem necessidade.** As ferramentas ficam no início do prompt. Mudar a lista invalida o [[cache de prompt]] e encarece todas as chamadas seguintes.

:::pratica
Rode o exemplo com `uv run python exemplos/05_ferramenta_manual.py`. Depois troque a pergunta por "quanto custa um chocolate quente?" (que não está no dicionário `CARDAPIO` do exemplo) e veja, nas linhas `[passo N]`, como o modelo reage ao erro.
:::

:::quiz
? O modelo respondeu com dois blocos `tool_use`. Como você devolve os resultados?
- Uma mensagem de usuário para cada resultado, na ordem.
+ Os dois blocos `tool_result` juntos, numa única mensagem de usuário.
- Só o resultado do primeiro pedido; o modelo pede o segundo depois.
> Todos os resultados de uma resposta vão juntos, cada um com o seu `tool_use_id`. Separar em várias mensagens ensina o modelo a ser sequencial e deixa o agente mais lento.

? A resposta veio com `stop_reason = "max_tokens"` e um bloco `tool_use`. O que fazer?
- Executar a ferramenta normalmente.
+ Não executar: o pedido pode ter sido cortado no meio. Aumente o limite ou avise.
- Ignorar o `stop_reason` e chamar o modelo de novo com "continue".
> Quando a resposta é cortada, os argumentos da ferramenta podem estar incompletos e ainda assim parecer válidos. Executar isso é arriscado.

? Por que a função `executar` devolve o erro como texto em vez de lançar uma exceção?
- Porque Python não permite exceções dentro de loops.
+ Para o modelo ler o erro e corrigir o pedido, em vez de o programa quebrar.
- Para economizar tokens.
> Um erro bem escrito ("Produto não encontrado. Opções: ...") vira uma pista para o modelo tentar de novo. Uma exceção derruba o agente.
:::

@@ licao boas-ferramentas | Desenhando boas ferramentas | 13 min

Um agente é tão bom quanto as ferramentas que recebe. Uma ferramenta mal descrita é usada na hora errada. Uma ferramenta que devolve dados demais enche a [[janela de contexto]]. Um erro confuso faz o modelo tentar a mesma coisa de novo. Na prática, melhorar as ferramentas costuma render mais do que melhorar o [[prompt de sistema]].

:::fonte Anthropic, "Building Effective Agents" (dez/2024)
Ao construir o agente que resolveu tarefas do SWE-bench (um teste público em que o agente corrige bugs reais de projetos de código aberto), a equipe da Anthropic diz ter gastado mais tempo otimizando as ferramentas do que o prompt geral. O texto chama esse trabalho de desenho da **interface agente-computador**. [Leia o artigo](https://www.anthropic.com/engineering/building-effective-agents).
:::

## A interface agente-computador

Quem desenha telas para pessoas pensa em botões claros, mensagens de erro úteis e formulários que evitam erros. A [[ACI]] é o mesmo cuidado, só que para um modelo. O "usuário" da sua ferramenta é o modelo, e ele só enxerga o nome, a descrição, o esquema e o texto que a ferramenta devolve.

:::analogia
Imagine que você contratou um estagiário muito inteligente que nunca viu a sua empresa. Você não entregaria a ele 40 planilhas sem nome. Entregaria poucas pastas bem etiquetadas, com um bilhete dizendo para que serve cada uma. Desenhar ferramentas é escrever esses bilhetes.
:::

## Seis princípios

### 1. Poucas ferramentas, pensadas para a tarefa

Não transforme cada rota de uma API em uma ferramenta. Pense no que o agente precisa **fazer**. O Atlas não tem `listar_vendas`, `filtrar_por_loja`, `somar_por_mes` e outras dez ferramentas. Tem uma só, `consultar_vendas`, que aceita SQL e cobre todas essas perguntas. Menos ferramentas significa menos escolhas confusas e um prompt menor.

### 2. Nomes claros e agrupados

`buscar_documentos` é melhor que `busca` ou `query_kb`. Quando há muitas ferramentas, agrupe pelo serviço com um prefixo comum, como `vendas_consultar` e `vendas_exportar`. Esse agrupamento por prefixo se chama *namespacing* e ajuda o modelo a não confundir ferramentas parecidas.

### 3. Descrições que dizem o quê, quando e o que volta

Compare duas descrições para a mesma ferramenta:

:::cols
**Fraca**

```texto
Executa SQL.
```

O modelo não sabe qual banco, quais colunas, nem quando usar.
|||
**Boa (a do Atlas)**

```texto
Executa SQL (SQLite, somente SELECT) na tabela 'vendas'
do Café Aurora. Colunas: data (AAAA-MM-DD), loja, produto,
categoria, quantidade, preco_unitario, total. Use para
perguntas com números de vendas, faturamento, rankings e
comparações entre meses ou lojas. Prefira agregações
(SUM, COUNT, GROUP BY) a listar linhas.
```
:::

A boa descrição diz o dialeto, o formato da data, as colunas, os casos de uso e até uma dica de estilo. Isso é [[engenharia de prompt]] aplicada à ferramenta.

### 4. Parâmetros com tipo, descrição e limites

Cada argumento deve ter tipo, uma descrição com exemplo e, quando fizer sentido, limites. No Atlas, `buscar_documentos` aceita `limite` entre 1 e 8. Valores fixos devem virar uma lista de opções (`enum`). Um bom esquema evita erros antes que eles aconteçam: é o princípio do [[poka-yoke]].

:::fonte Anthropic, "Building Effective Agents" (dez/2024)
No mesmo agente do SWE-bench, o modelo errava ao usar caminhos de arquivo relativos depois de mudar de pasta. A equipe mudou a ferramenta para exigir sempre caminhos absolutos, e o modelo passou a usá-la sem falhas. [Leia o artigo](https://www.anthropic.com/engineering/building-effective-agents).
:::

Em Python, você não precisa escrever o esquema à mão. Escreve uma classe [[Pydantic]] e a biblioteca gera o [[JSON Schema]]. A tabela completa do Pydantic está na próxima lição; por enquanto, veja como tipo, descrição, limites e opções fixas aparecem numa classe:

```python title="Tipo, descrição, limites e opções fixas (exemplo)"
from typing import Literal

from pydantic import BaseModel, Field


class EntradaBusca(BaseModel):
    consulta: str = Field(description="Palavras-chave em português, ex.: 'política de reembolso'")
    limite: int = Field(default=3, ge=1, le=8, description="Quantos trechos devolver")
    ordem: Literal["relevancia", "data"] = "relevancia"
```

- `Field(...)` acrescenta a descrição e os limites: `ge` quer dizer "maior ou igual a" e `le`, "menor ou igual a". No esquema, viram `minimum` e `maximum`.
- `Literal[...]`, do módulo `typing`, aceita só os valores da lista. No esquema, vira um `enum`: é a lista de opções do princípio 4.
- Um campo com valor padrão (`default=3`, `= "relevancia"`) é opcional. Sem padrão, é obrigatório e entra na lista `required`.

### 5. Saídas curtas e úteis

Tudo o que a ferramenta devolve entra na janela de contexto e é pago em tokens. Devolva o necessário:

- **Resuma no servidor.** "Prefira agregações" faz o modelo pedir `SUM` por loja em vez de 5.000 linhas.
- **Corte com aviso.** O Atlas devolve no máximo 50 linhas e acrescenta: "[... mais linhas omitidas; use GROUP BY/LIMIT para resumir]". O aviso ensina o modelo a pedir melhor.
- **Devolva informação com significado.** Nomes legíveis valem mais que ids internos. A busca do Atlas devolve `[politicas > Reembolso]` junto com o trecho, para o modelo citar a fonte.

:::fonte Anthropic, "Writing effective tools for agents" (set/2025)
O artigo recomenda paginação, filtros e corte com padrões razoáveis nas respostas das ferramentas. Ele conta que o Claude Code limita as respostas de ferramentas a 25 mil tokens por padrão. [Leia o artigo](https://www.anthropic.com/engineering/writing-tools-for-agents).
:::

### 6. Erros que ensinam

Um erro bom diz o que deu errado **e** o que fazer. Compare:

| Erro ruim | Erro bom |
|---|---|
| `KeyError: 'chocolate quente'` | `Produto não encontrado. Opções: espresso, cappuccino, pão de queijo, cold brew` |
| `sqlite3.OperationalError` | `Erro ao executar consultar_vendas: OperationalError: no such column: valor` |
| `Invalid input` | `Argumentos inválidos para buscar_documentos: limite deve ser no máximo 8` (mensagem simplificada) |

## Validação de entrada e streaming

O modelo pode mandar argumentos errados: um texto onde deveria vir um número, um campo faltando. Por isso o seu código **sempre** valida a entrada antes de executar. O Atlas faz isso com [[Pydantic]]: cada ferramenta tem uma classe que descreve a entrada e o registro valida antes de rodar (você verá na próxima lição).

Há um caso em que isso fica ainda mais importante. Com [[streaming]], a API normalmente espera cada argumento ficar pronto e o valida antes de enviá-lo. Se você ligar `eager_input_streaming: true` numa ferramenta, os pedaços do argumento chegam assim que são gerados. A primeira parte aparece mais rápido, mas a API deixa de validar. A entrada pode chegar cortada ou com [[JSON]] inválido. A regra fica assim:

1. Valide a entrada contra o esquema antes de executar.
2. Se o `stop_reason` for `max_tokens` ou `refusal`, não execute nada desse turno.
3. Se a entrada for inválida, devolva um `tool_result` com `is_error: true` explicando o problema.

O loop do agente do Atlas usa streaming em **toda** chamada (`_chamar_modelo`) e liga `eager_input_streaming` em todas as ferramentas, e cumpre as três regras. As chamadas curtas dos workflows (roteador, crítico, planejador) não têm ferramentas e não usam streaming. Usar streaming sempre, e não só quando há alguém assistindo, tem duas vantagens: respostas longas não estouram o tempo limite da conexão, e a lista de ferramentas vai idêntica em toda chamada, o que mantém o [[prompt caching|cache]] valendo.

:::exercicio Um esquema à prova de erros
Escreva a classe `EntradaPreco`, a entrada da ferramenta `preco_produto` do exemplo 05, aplicando o princípio 4:

- `produto`: só pode ser `"espresso"`, `"cappuccino"`, `"pão de queijo"` ou `"cold brew"`, com uma descrição.
- `quantidade`: um inteiro de 1 a 20, opcional, com padrão 1 e uma descrição.

Para conferir: `EntradaPreco.model_json_schema()` não recebe nada e **devolve** o esquema como `dict`. Nele, `["properties"]["produto"]["enum"]` deve ser a lista dos quatro produtos, e `["required"]` deve ser `["produto"]`. Além disso, `EntradaPreco.model_validate({"produto": "chocolate quente", "quantidade": 50})` deve levantar `ValidationError`, com um erro para cada campo.
??? Dica
Copie a forma de `EntradaBusca`: um `Literal[...]` com os quatro produtos e um `Field(default=..., ge=..., le=..., description=...)` para a quantidade. Um campo pode ter `Literal` como tipo e `Field(...)` como valor ao mesmo tempo.
??? Solução
```python
from typing import Literal

from pydantic import BaseModel, Field, ValidationError


class EntradaPreco(BaseModel):
    produto: Literal["espresso", "cappuccino", "pão de queijo", "cold brew"] = Field(
        description="Produto do cardápio do Café Aurora")
    quantidade: int = Field(default=1, ge=1, le=20, description="Quantas unidades, de 1 a 20")


esquema = EntradaPreco.model_json_schema()
print(esquema["properties"]["produto"]["enum"])   # ['espresso', 'cappuccino', 'pão de queijo', 'cold brew']
print(esquema["required"])                        # ['produto']
try:
    EntradaPreco.model_validate({"produto": "chocolate quente", "quantidade": 50})
except ValidationError as e:
    for erro in e.errors(include_url=False):
        print(erro["loc"], erro["msg"])
# ('produto',) Input should be 'espresso', 'cappuccino', 'pão de queijo' or 'cold brew'
# ('quantidade',) Input should be less than or equal to 20
```
Com o `enum`, o modelo vê as opções antes de pedir. Se pedir errado mesmo assim, a mensagem do Pydantic lista as opções certas: o erro ensina.
:::

## Como saber se a ferramenta está boa

Não dá para adivinhar. Rode o agente em perguntas reais e **leia as conversas**: onde ele escolheu a ferramenta errada, onde mandou argumentos ruins, onde recebeu texto demais. Cada problema vira uma mudança no nome, na descrição, no esquema ou na saída. O módulo 11 transforma esse processo em [[avaliações]] automáticas.

:::quiz
? Qual destas mudanças segue o princípio do poka-yoke?
- Escrever no prompt "por favor, não erre o caminho".
+ Fazer a ferramenta aceitar só caminhos absolutos, para o erro nem ser possível.
- Aumentar o limite de passos do agente.
> Poka-yoke é desenhar a ferramenta de modo que o erro fique difícil ou impossível. É mais confiável do que pedir cuidado no prompt.

? Uma consulta devolveria 5.000 linhas. O que a ferramenta do Atlas faz?
- Devolve as 5.000 linhas, para o modelo ter tudo.
- Devolve um erro e para o agente.
+ Devolve até 50 linhas e um aviso sugerindo agregar com GROUP BY ou LIMIT.
> Saídas grandes gastam tokens e pioram a atenção do modelo. Cortar com uma dica de como pedir melhor resolve os dois problemas.

? Por que o Atlas tem uma ferramenta de SQL em vez de dez ferramentas como `vendas_por_loja` e `vendas_por_mes`?
+ Porque menos ferramentas, pensadas para a tarefa, confundem menos o modelo e cobrem mais perguntas.
- Porque a API só aceita uma ferramenta por chamada.
- Porque ferramentas de SQL são mais baratas.
> Não transforme cada rota de uma API numa ferramenta. Uma ferramenta flexível e bem descrita cobre rankings, comparações e totais.
:::

@@ licao ferramentas-do-atlas | As ferramentas do Atlas | 16 min

Agora você vai ler o código real. As [[ferramentas]] do Atlas ficam na pasta `tools/` e o loop que as usa fica em `agente.py`. Juntos, eles aplicam tudo o que você viu até aqui: validação, erros que ensinam, saídas curtas, paralelismo e aprovação.

:::tree
projeto-atlas/
  src/atlas/
    agente.py            # o loop: chama o modelo e executa ferramentas
    tools/
      __init__.py        # criar_registro(): monta o registro com tudo
      base.py            # Ferramenta, Resultado, RegistroDeFerramentas
      conhecimento.py    # buscar_documentos, ler_documento (BM25)
      vendas.py          # consultar_vendas (SQL somente leitura)
      utilidades.py      # calcular, data_de_hoje, salvar_relatorio
:::

## A forma de toda ferramenta

Uma ferramenta do Atlas é uma pequena classe de dados. Ela junta o que o modelo vê (nome, descrição, esquema) e o que só o harness usa (a função e três marcações de segurança).

::arquivo src/atlas/tools/base.py#Ferramenta

:::biblioteca dataclasses (vem com o Python)
Cria classes que só guardam dados, sem escrever o `__init__` na mão. Você lista os campos com tipo e
valor padrão, e o Python gera o construtor, a comparação (`==`) e a impressão.

| Chamada | Recebe | Devolve |
|---|---|---|
| `@dataclass` em cima de uma classe | a classe com campos anotados (`nome: str`) | a mesma classe, com `__init__` pronto |
| `@dataclass(frozen=True)` | idem | uma classe cujos objetos não podem ser alterados depois de criados |
:::

:::funcao class Ferramenta(nome, descricao, Entrada, funcao, precisa_aprovacao=False, somente_leitura=True, externo=False)
Para que serve: Junta numa peça só o que o modelo vê de uma ferramenta e o que só o harness usa.
Campos:
- `nome` (`str`) e `descricao` (`str`): o que o modelo lê para decidir quando usar.
- `Entrada` (`type[BaseModel]`): a **classe** Pydantic dos argumentos (a classe, não um objeto dela).
- `funcao` (`Callable[..., str]`): a função Python que faz o trabalho e devolve texto.
- `precisa_aprovacao`, `somente_leitura`, `externo` (`bool`): marcações de segurança, explicadas abaixo.
Métodos:
- `schema() -> dict`: devolve `{"name", "description", "input_schema"}`, o formato que a API espera em `tools=[...]`.
Exemplo:
```python
class EntradaClima(BaseModel):
    cidade: str

def clima(cidade: str) -> str:
    return f"Sol em {cidade}"

f = Ferramenta("clima", "Diz o tempo numa cidade.", EntradaClima, clima)
f.schema()["input_schema"]["required"]   # ['cidade']
```
:::

- **`Entrada`** é uma classe [[Pydantic]]. O método `schema()` gera dela o [[JSON Schema]] que vai para a API. Você escreve os tipos uma vez e ganha o esquema e a validação.
- **`precisa_aprovacao`** marca ações com efeito no mundo. O harness pergunta a um humano antes de executar.
- **`somente_leitura`** diz se a ferramenta só lê. Ferramentas que só leem podem rodar [[em paralelo]].
- **`externo`** diz se o resultado vem de fora (documentos, web). Esse texto é tratado como [[contexto não confiável]].

## O registro: o porteiro das ferramentas

Todas as ferramentas ficam num `RegistroDeFerramentas`. O método mais importante é `executar`:

::arquivo src/atlas/tools/base.py#RegistroDeFerramentas.executar

:::funcao def executar(self, nome: str, argumentos: dict[str, Any]) -> Resultado
Para que serve: Roda uma ferramenta pelo nome, com os argumentos que o modelo mandou, sem nunca deixar uma exceção escapar.
Recebe:
- `nome`: o nome que veio no bloco `tool_use` (`bloco.name`).
- `argumentos`: o dicionário que veio no bloco `tool_use` (`bloco.input`).
Devolve: um `Resultado` com `conteudo` (o texto que volta ao modelo) e `erro` (`True` se algo deu errado).
Usa:
- `Entrada.model_validate(argumentos)` do Pydantic: confere os tipos e devolve um objeto validado, ou levanta `ValidationError`.
- `args.model_dump()`: transforma o objeto validado de volta num dicionário.
- `funcao(**dicionario)`: os dois asteriscos passam cada chave do dicionário como um parâmetro com nome.
Cuidado: `except Exception` aqui é de propósito. Num loop de agente, um erro deve virar texto para o modelo se corrigir, não derrubar o programa.
:::

:::biblioteca pydantic (instalada pelo uv sync)
Valida dados com base em classes com tipos. Você declara os campos uma vez e ganha a validação e o JSON Schema.

| Chamada | Recebe | Devolve |
|---|---|---|
| `class Entrada(BaseModel): campo: tipo` | campos com tipos e, opcionalmente, `Field(...)` com limites e descrição | uma classe de modelo |
| `Entrada.model_validate(dados)` | um `dict` | um objeto `Entrada` validado, ou levanta `ValidationError` |
| `objeto.model_dump()` | nada | um `dict` com os campos |
| `Entrada.model_json_schema()` | nada | o JSON Schema da classe, como `dict` |
:::

Ele cobre os três jeitos de dar errado, e em nenhum deles uma exceção escapa:

1. **A ferramenta não existe.** Devolve a lista das que existem.
2. **Os argumentos são inválidos.** O Pydantic valida e o erro volta para o modelo corrigir.
3. **A função quebrou.** O erro vira texto com o tipo e a mensagem.

Repare também no método `schemas()`, logo acima no mesmo arquivo: ele devolve as ferramentas sempre em ordem alfabética. Se a ordem mudasse entre chamadas, o início do prompt mudaria e o [[cache de prompt]] deixaria de funcionar.

## consultar_vendas: SQL com cinto de segurança

Deixar um modelo escrever SQL é poderoso e perigoso. Veja como o Atlas protege a consulta:

::arquivo src/atlas/tools/vendas.py:43-74

São várias camadas, porque nenhuma sozinha basta:

- **Cópia em memória.** O CSV é carregado num banco SQLite em memória. Mesmo que algo escape, os dados originais não são tocados.
- **Só SELECT.** A consulta precisa começar com `SELECT` ou `WITH`.
- **Lista de palavras proibidas.** `INSERT`, `DELETE`, `DROP` e outras são recusadas. O comando `REPLACE INTO` também, mas a função `replace(texto, de, para)` do SQL passa, porque só lê.
- **Uma consulta só.** Um `;` no meio é recusado, o que impede encadear um segundo comando. Esse truque é a base da [[injeção de SQL]].
- **Saída limitada.** No máximo 50 linhas, com aviso.
- **Recusa é erro.** Uma consulta recusada **levanta** `ValueError` em vez de devolver um texto. O registro transforma a exceção em texto com `erro=True`, e o modelo recebe o `tool_result` com `is_error`. Se a função devolvesse a recusa como texto comum, o modelo (e os seus traces) veriam uma resposta "bem-sucedida".

:::atencao Lista de proibidas não é muro
Uma lista de palavras proibidas sempre pode deixar passar algo. A defesa de verdade é a primeira camada: a ferramenta trabalha numa cópia sem nada a perder. Em produção, use um usuário de banco com permissão **só de leitura**. Assim a segurança não depende de o filtro acertar.
:::

:::conceito Uma função que cria funções
`criar_ferramentas` abre o banco **uma vez** e define `consultar_vendas` **dentro** dela. A função de dentro continua enxergando `con` e `max_linhas` depois que a de fora terminou. Isso se chama [[closure]]. É assim que o registro recebe uma função que só pede `sql`, mas já sabe qual banco usar. As outras ferramentas do Atlas seguem a mesma forma: um `criar_ferramentas` que prepara o que for preciso e devolve uma lista de `Ferramenta`.
:::

As bibliotecas `sqlite3` e `csv`, a ficha de `consultar_vendas` e um exercício com o formato da tabela estão em [O que entra na janela](#m03-l02). O `PROIBIDO`, definido no topo do arquivo, é um padrão da biblioteca `re`, com `\b` (limite de palavra) e `re.I` (ignora maiúsculas); a tabela está em [Prompts como código](#m03-l04). O pedaço `replace(?!\s*\()` usa uma *verificação à frente negativa*: `(?!...)` só deixa casar se o que vem depois **não** for o que está dentro. Aqui, "replace" só conta quando não vem seguido de espaços e `(`, ou seja, quando é o comando, e não a função. Na linha do filtro, `startswith(("select", "with"))` recebe uma **tupla** e devolve `True` se o texto começa com qualquer um dos itens.

## buscar_documentos e ler_documento

A ferramenta de busca usa [[BM25]] para achar os [[trechos]] mais relevantes da base do Café Aurora. O módulo 8 explica a busca por dentro. Aqui importam três decisões de desenho:

- A descrição diz "Use SEMPRE que a pergunta envolver regras, produtos ou informações da empresa" e pede para citar a fonte.
- Cada trecho volta com `[documento > seção]`, pronto para ser citado.
- `ler_documento` só aceita ids conhecidos. Um pedido como `../../.env` tentaria sair da pasta de documentos e ler um arquivo secreto. Como o id não está na lista, a ferramenta recusa.

As duas são marcadas com `externo=True`, porque um documento pode conter texto malicioso. O módulo 9 mostra como isso protege contra [[injeção de prompt]].

## calcular: nunca use eval()

O jeito preguiçoso de fazer uma calculadora é `eval(expressao)`. Mas `eval` executa **qualquer** código Python, inclusive apagar arquivos. Com texto vindo de um modelo, isso é uma porta aberta. O Atlas transforma a expressão numa [[AST]] e só aceita números e operadores:

::arquivo src/atlas/tools/utilidades.py#_avaliar

Qualquer coisa diferente de número, `+ - * / ** %` e parênteses gera um erro claro.

A tabela `_OPERADORES`, logo acima no mesmo arquivo, liga cada operador da árvore a uma função de verdade. A função `_potencia` existe só para barrar expoentes gigantes:

::arquivo src/atlas/tools/utilidades.py:16-28

:::biblioteca ast (vem com o Python)
Transforma um texto com código Python numa [[AST]], a árvore que mostra a estrutura do código **sem executá-lo**. O Atlas olha a árvore e só aceita contas.

| Chamada | Recebe | Devolve |
|---|---|---|
| `ast.parse(texto, mode="eval")` | um texto com **uma** expressão Python | um nó `ast.Expression`; a expressão em si fica em `.body`. Levanta `SyntaxError` se o texto não for Python válido |
| `ast.dump(no)` | um nó | um texto que mostra a árvore, bom para estudar |

Os tipos de nó que o Atlas aceita:

- `ast.Constant`: um valor fixo, como `1520.5`. O valor fica em `no.value`.
- `ast.BinOp`: uma operação com dois lados, como `a + b`. Tem `no.left`, `no.op` e `no.right`.
- `ast.UnaryOp`: uma operação com um lado só, como `-5`. Tem `no.op` e `no.operand`.
- Os operadores: `ast.Add` (`+`), `ast.Sub` (`-`), `ast.Mult` (`*`), `ast.Div` (`/`), `ast.Pow` (`**`), `ast.Mod` (`%`), `ast.USub` (o sinal de menos) e `ast.UAdd` (o de mais).

Por exemplo, `ast.dump(ast.parse("2 + 3 * 4", mode="eval").body)` mostra `BinOp(left=Constant(value=2), op=Add(), right=BinOp(left=Constant(value=3), op=Mult(), right=Constant(value=4)))`. Já `__import__("os").getcwd()` vira um nó `Call`, uma chamada de função, que a calculadora recusa.
:::

:::biblioteca operator (vem com o Python)
Os operadores do Python (`+`, `-`, `*`...) em forma de função. Assim dá para guardá-los num dicionário e escolher um enquanto o programa roda.

| Chamada | Recebe | Devolve |
|---|---|---|
| `operator.add(a, b)`, `sub`, `mul`, `truediv`, `mod`, `pow` | dois números | `a + b`, `a - b`, `a * b`, `a / b`, `a % b` e `a ** b` |
| `operator.neg(a)`, `operator.pos(a)` | um número | `-a` e `+a` |
:::

:::funcao def _avaliar(no: ast.AST) -> float
Para que serve: Calcula o valor de uma expressão a partir da árvore dela, aceitando só números e operadores aritméticos.
Recebe: `no`, um nó da árvore (`ast.AST`). Na primeira chamada, é o `.body` do `ast.parse`.
Devolve: o resultado da conta (`float`; `int` quando só há inteiros e nenhuma divisão).
Usa:
- `isinstance(no, ast.Constant)`: devolve `True` se o nó é daquele tipo.
- `_OPERADORES[type(no.op)]`: `type(no.op)` é a classe do operador, como `ast.Add`, e o dicionário devolve a função correspondente, como `operator.add`.
- **Recursão**: num `BinOp`, a função chama a si mesma para calcular o lado esquerdo e o direito, e só então junta os dois.
Levanta: `ValueError` para qualquer outro tipo de nó (nomes, chamadas de função, textos) e para expoentes maiores que 100.
Exemplo:
```python
import ast

_avaliar(ast.parse("(1520.5 - 1310) / 1310 * 100", mode="eval").body)   # 16.068702290076338
_avaliar(ast.parse("__import__('os')", mode="eval").body)                # ValueError
```
Onde aparece: a ferramenta `calcular`, logo abaixo, chama `_avaliar` e arredonda o resultado em 6 casas. O `_` no começo do nome indica uso interno do arquivo.
:::

Veja `calcular` e, logo depois, `data_de_hoje`, as duas primeiras ferramentas de `utilidades.py` (o trecho mostra só o começo de `criar_ferramentas`; `salvar_relatorio` e o `return` com a lista vêm depois, no mesmo arquivo):

::arquivo src/atlas/tools/utilidades.py:54-60

Por que uma ferramenta só para a data? O modelo não sabe que dia é hoje, e pôr a data no prompt de sistema quebraria o [[cache de prompt]] a cada dia (módulo 3). Com a ferramenta, a data só entra quando a pergunta precisa dela.

:::biblioteca datetime (vem com o Python)
Datas e horários. O curso usa a data de hoje, o momento atual e a conversão em texto.

| Chamada | Recebe | Devolve |
|---|---|---|
| `date.today()` | nada | a data de hoje (`date`) |
| `datetime.now()` | nada | a data e a hora de agora (`datetime`) |
| `.isoformat()` | nada; num `datetime`, aceita `timespec="seconds"` para cortar as frações de segundo | o texto no formato padrão: `"2026-12-08"` ou `"2026-12-08T14:32:05"` |
| `f"{datetime.now():%Y-%m-%d}"` | um formato depois dos dois pontos: `%Y` ano, `%m` mês, `%d` dia, `%H` hora, `%M` minuto, `%S` segundo | o texto no formato pedido, como `"2026-12-08"` |
:::

`date.today()` aparece em `data_de_hoje`; `datetime.now()` aparece no [[trace]] (módulo 12) e na memória (módulo 8), para marcar quando cada coisa aconteceu.

:::exercicio Uma calculadora segura
Sem olhar o `utilidades.py`, escreva `calcular_seguro(expressao)`:

- **Recebe** uma expressão como texto (`str`), como `"(72952.5 - 63598) / 63598 * 100"`.
- **Devolve** o resultado (`float`; `int` quando só há inteiros e nenhuma divisão).
- Aceita só números e `+ - * /`. Qualquer outra coisa levanta `ValueError`.

Para conferir: `calcular_seguro("2 + 3 * 4")` devolve `14`, `calcular_seguro("(72952.5 - 63598) / 63598 * 100")` devolve cerca de `14.7088`, e `calcular_seguro('__import__("os").getcwd()')` levanta `ValueError`.
??? Dica 1: a árvore
Comece com `arvore = ast.parse(expressao, mode="eval").body` e veja o que tem dentro com `print(ast.dump(arvore))`.
??? Dica 2: a recursão
Escreva uma função auxiliar `avaliar(no)`. Se o nó é um número, devolva o valor. Se é um `BinOp` com um operador conhecido, calcule `avaliar(no.left)` e `avaliar(no.right)` e junte os dois com a função do `operator`. Em qualquer outro caso, `raise ValueError(...)`.
??? Solução
```python
import ast
import operator

OPERADORES = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def avaliar(no: ast.AST) -> float:
    if isinstance(no, ast.Constant) and isinstance(no.value, (int, float)):
        return no.value
    if isinstance(no, ast.BinOp) and type(no.op) in OPERADORES:
        funcao = OPERADORES[type(no.op)]
        return funcao(avaliar(no.left), avaliar(no.right))
    raise ValueError("Só números e + - * / são permitidos")


def calcular_seguro(expressao: str) -> float:
    return avaliar(ast.parse(expressao, mode="eval").body)
```
Repare que `-5` também é recusado: o sinal de menos sozinho é um `UnaryOp`, que esta versão não trata. O Atlas trata, com `ast.USub`. Tente acrescentar.
:::

## O loop do Atlas

Agora veja o loop de `agente.py`. Ele é o mesmo da lição 2, com proteções de produção: [[orçamento]] em dólares, limite de passos, [[trace]] de cada chamada e um motivo de parada registrado.

::arquivo src/atlas/agente.py#Agente.executar

Quando o modelo pede ferramentas, quem cuida delas é `_executar_ferramentas`:

::arquivo src/atlas/agente.py#Agente._executar_ferramentas

Se há mais de um pedido e **todos** só leem, eles rodam ao mesmo tempo, em até 4 linhas de execução paralelas. Se algum escreve ou precisa de aprovação, tudo roda em sequência, para o humano aprovar uma coisa de cada vez. A lista de resultados volta inteira, numa única mensagem.

:::biblioteca concurrent.futures (vem com o Python)
Roda funções ao mesmo tempo, em várias *threads*: linhas de execução dentro do mesmo programa. Compensa quando cada tarefa passa a maior parte do tempo esperando, como ler arquivos, consultar um banco ou chamar uma API.

| Chamada | Recebe | Devolve |
|---|---|---|
| `ThreadPoolExecutor(max_workers=4)` | quantas threads, no máximo, trabalham ao mesmo tempo | um *pool* de threads, usado dentro de um `with` |
| `pool.map(funcao, itens)` | uma função e uma lista de itens | um iterador com os resultados, **na mesma ordem dos itens**, mesmo que terminem fora de ordem |
:::

O `with` só deixa o programa seguir quando todas as threads terminam, e o `list(...)` em volta do `map` junta os resultados numa lista. O mesmo par aparece na equipe de pesquisa (módulo 7) e no exemplo de paralelização (módulo 6).

:::funcao def _executar_ferramentas(self, chamadas: list[Any]) -> list[dict[str, Any]]
Para que serve: Executa todos os pedidos de ferramenta de uma resposta e devolve os resultados juntos, decidindo se roda em paralelo ou em sequência.
Recebe: `chamadas`, a lista de blocos `tool_use` da resposta.
Devolve: a lista de `tool_result` (`dict`), na mesma ordem dos pedidos, pronta para ser o `content` de uma única mensagem de usuário.
Usa:
- `all(...)`: devolve `True` se todos os itens forem verdadeiros.
- `(f := self.registro.obter(c.name))`: o operador `:=` guarda o valor em `f` **e** devolve o mesmo valor, dentro da própria expressão. Assim a ferramenta é buscada uma vez só e já testada em seguida.
- `pool.map(self._executar_uma, chamadas)` no caminho paralelo; uma *list comprehension* no caminho em sequência.
Cuidado: se o modelo pedir uma ferramenta que não existe, `obter` devolve `None`, `so_leitura` vira `False` e tudo roda em sequência. Na dúvida, o código escolhe o caminho mais seguro.
:::

O `:=`, o `all` e outras construções estão em [Python que aparece no curso](#ap-l05).

Cada pedido passa por `_executar_uma`:

::arquivo src/atlas/agente.py#Agente._executar_uma

Em ordem: pede aprovação se a ferramenta exigir, executa pelo registro, corta resultados maiores que `max_chars_ferramenta`, embrulha texto externo como dado não confiável e devolve o `tool_result` com `is_error`. Tudo fica registrado num [[span]], para você investigar depois.

:::funcao def _executar_uma(self, chamada: Any) -> dict[str, Any]
Para que serve: Leva um pedido de ferramenta do começo ao fim: aprovação, execução, corte, embrulho e registro.
Recebe: `chamada`, um bloco `tool_use` (com `id`, `name` e `input`).
Devolve: um `dict` no formato do `tool_result`: `{"type": "tool_result", "tool_use_id": ..., "content": ..., "is_error": ...}`.
Usa:
- `self.aprovador.aprovar(nome, entrada)`, só para ferramentas com `precisa_aprovacao`. Se a resposta for `False`, a ferramenta nem roda, e o modelo recebe um aviso marcado como erro.
- `self.registro.executar(nome, entrada)`, que nunca levanta exceção.
- `embrulhar_nao_confiavel(nome, texto)`, de `guardrails.py`, que põe o texto de fora dentro de `<dados_externos>` (módulo 9).
Efeitos: emite os eventos `"ferramenta"` e `"resultado"`, para quem acompanha ao vivo, e grava um [[span]] com a entrada, o erro e o começo da saída.
Cuidado: o corte em `max_chars_ferramenta` acontece **antes** do embrulho. Assim a tag de fechamento `</dados_externos>` nunca é cortada.
:::

:::pratica Caderno 4
No [Caderno 4 do laboratório](#lab-l05), você escreve o registro de ferramentas do exercício abaixo e a calculadora segura, com testes prontos. Ele também gera o JSON Schema de uma classe Pydantic e roda as ferramentas reais do Atlas sem chave, inclusive vendo um erro de validação voltar como texto.
:::

:::exercicio Um registro de ferramentas em 20 linhas
Sem olhar o `base.py`, escreva uma função `executar(ferramentas, nome, argumentos)`:

- **Recebe** `ferramentas`, um `dict` de nome para uma tupla `(ClasseEntrada, funcao)`; `nome` (`str`); e `argumentos` (`dict`).
- **Devolve** uma tupla `(texto, erro)`: o texto da função e `False`, ou uma mensagem de erro e `True`.
- Precisa tratar os três casos: ferramenta inexistente, argumentos inválidos e função que levanta exceção.

Para conferir: com `ferramentas = {"dobro": (EntradaDobro, lambda n: str(n * 2))}`, onde `EntradaDobro` tem `n: int`,
`executar(ferramentas, "dobro", {"n": 3})` devolve `("6", False)` e `executar(ferramentas, "dobro", {"n": "abc"})` devolve um erro.
??? Dica 1: a estrutura
Três blocos, um para cada caso: um `if` para o nome desconhecido, um `try/except ValidationError` em volta do `model_validate`, e um `try/except Exception` em volta da chamada da função.
??? Dica 2: chamar a função
Depois de validar, `args = Entrada.model_validate(argumentos)`. Para chamar: `funcao(**args.model_dump())`.
??? Solução
```python
from pydantic import BaseModel, ValidationError

def executar(ferramentas: dict, nome: str, argumentos: dict) -> tuple[str, bool]:
    if nome not in ferramentas:
        return f"Ferramenta '{nome}' não existe. Disponíveis: {', '.join(sorted(ferramentas))}", True
    Entrada, funcao = ferramentas[nome]          # desempacota a tupla em duas variáveis
    try:
        args = Entrada.model_validate(argumentos)
    except ValidationError as e:
        return f"Argumentos inválidos: {e.errors(include_url=False)}", True
    try:
        return funcao(**args.model_dump()), False
    except Exception as e:
        return f"Erro: {type(e).__name__}: {e}", True

class EntradaDobro(BaseModel):
    n: int

ferramentas = {"dobro": (EntradaDobro, lambda n: str(n * 2))}
print(executar(ferramentas, "dobro", {"n": 3}))       # ('6', False)
print(executar(ferramentas, "dobro", {"n": "abc"}))   # ('Argumentos inválidos: ...', True)
print(executar(ferramentas, "triplo", {}))            # ("Ferramenta 'triplo' não existe...", True)
```
O caderno 4 do laboratório tem este exercício com testes prontos.
:::

:::pratica
Rode os testes das ferramentas e do loop, que não gastam tokens: `uv run pytest tests/test_ferramentas.py tests/test_agente.py -v`. Cada nome de teste descreve uma proteção desta lição, como `test_sql_so_aceita_select` e `test_max_tokens_nao_executa_ferramentas`. Depois abra `tools/utilidades.py` e tente explicar por que `salvar_relatorio` tem `precisa_aprovacao=True` e `somente_leitura=False`.
:::

:::quiz
? O modelo mandou `{"consulta": "reembolso", "limite": 50}` para `buscar_documentos`, que aceita no máximo 8. O que acontece?
- O Python lança uma exceção e o agente para.
+ O registro valida com Pydantic e devolve um erro explicando o limite, para o modelo corrigir.
- A busca devolve 50 trechos.
> `RegistroDeFerramentas.executar` valida os argumentos antes de rodar a função. O erro volta como `tool_result` com `is_error`, e o modelo tenta de novo com um valor válido.

? Por que o Atlas não usa `eval()` na ferramenta `calcular`?
- Porque `eval` é lento.
+ Porque `eval` executaria qualquer código Python vindo do modelo, inclusive comandos perigosos.
- Porque `eval` não sabe fazer divisão.
> Texto gerado pelo modelo nunca deve ser executado como código no seu processo. A árvore da expressão permite aceitar só números e operadores.

? Quando o Atlas executa várias ferramentas em paralelo?
- Sempre que o modelo pede mais de uma.
+ Quando há mais de um pedido e todos são de ferramentas que só leem e não precisam de aprovação.
- Nunca: ferramentas sempre rodam em sequência.
> Leituras independentes podem rodar juntas sem risco. Ações com efeito no mundo rodam uma de cada vez, para o humano aprovar com calma.
:::

@@ licao tool-runner-servidor | Tool Runner e ferramentas de servidor | 12 min

Você já escreveu o loop à mão. Agora vamos ver dois atalhos. O [[Tool Runner]] é um loop pronto do [[SDK]]. As [[ferramentas de servidor]] rodam nos servidores da Anthropic, sem você escrever a função. Saber quando usar cada um economiza código e evita reinventar o que já existe.

## O Tool Runner

O Tool Runner faz o que o seu loop fazia: chama a API, detecta pedidos de ferramenta, executa as suas funções, devolve os resultados e repete. Veja o mesmo agente da lição 2, agora com ele:

::arquivo exemplos/06_tool_runner.py

O que mudou:

- **Sem esquema escrito à mão.** O decorador `@beta_tool` lê os tipos dos parâmetros e a *docstring* da função. A seção `Args:` vira a descrição de cada argumento.
- **Sem loop escrito à mão.** `client.beta.messages.tool_runner(...)` devolve um objeto que você percorre com `for`. Cada volta entrega uma mensagem do modelo.
- **Limite embutido.** `max_iterations=10` faz o papel do `range(10)`.
- **Validação.** Com parâmetros tipados, o runner confere a entrada antes de chamar a função.

A *docstring* é o texto entre aspas triplas logo abaixo do `def`. E `@beta_tool` é um decorador, como o `@cache` que você viu em [Prompts como código](#m03-l04): recebe a função e devolve uma versão modificada dela.

:::funcao def preco_produto(produto: str) -> str
Para que serve: A mesma ferramenta do exemplo 05, agora escrita como uma função comum com `@beta_tool` em cima.
Recebe: `produto` (`str`). O tipo na assinatura vira o `"type": "string"` do esquema.
Devolve: o preço formatado ou a lista de opções (`str`).
Usa: o decorador `@beta_tool`, do SDK `anthropic`. Ele **recebe** a função e **devolve** um objeto ferramenta com `name`, `description` e `input_schema`, tirados do nome, da primeira linha da docstring e dos tipos. Esse objeto tem dois métodos úteis para estudar sem gastar tokens: `.to_dict()` mostra a definição que vai para a API, e `.call(entrada)` roda a função com um dicionário de argumentos.
Cuidado: cada parâmetro precisa de uma linha na seção `Args:`, com o mesmo nome. Um parâmetro sem essa linha entra no esquema sem descrição.
:::

:::funcao def tool_runner(*, max_tokens, messages, model, tools, max_iterations, ...) -> BetaToolRunner
Para que serve: Roda o loop do agente por você: chama o modelo, executa as ferramentas pedidas, devolve os resultados e repete.
Recebe: os mesmos parâmetros do `messages.create` (o `*` no começo quer dizer que todos vão com nome), com duas diferenças:
- `tools`: a lista de funções decoradas com `@beta_tool`, e não de dicionários.
- `max_iterations`: o número máximo de voltas (`int`).
Devolve: um objeto que você percorre com `for`. Cada volta entrega uma mensagem do modelo, com os blocos `text` e `tool_use` de sempre.
Onde aparece: `client.beta.messages.tool_runner(...)`. O `beta` no caminho indica um recurso ainda em beta.
:::

:::exercicio Uma ferramenta com @beta_tool
Escreva, com `@beta_tool`, a ferramenta `converter_para_reais(valor_usd, cotacao)`:

- **Recebe** um valor em dólares e a cotação do dólar em reais (os dois `float`).
- **Devolve** o valor em reais como texto, com duas casas, como `"R$ 67.50"`.
- Tem uma docstring com uma frase de descrição e a seção `Args:`.

Para conferir sem chamar a API: `converter_para_reais.to_dict()` deve ter `"required": ["valor_usd", "cotacao"]` e uma `description` para cada argumento, e `converter_para_reais.call({"valor_usd": 12.5, "cotacao": 5.4})` deve devolver `'R$ 67.50'`.
??? Dica
Copie a forma de `multiplicar` no exemplo 06: o decorador, os tipos na assinatura, a docstring com `Args:` e um `return` com f-string, como `f"R$ {valor:.2f}"`.
??? Solução
```python
import json

from anthropic import beta_tool


@beta_tool
def converter_para_reais(valor_usd: float, cotacao: float) -> str:
    """Converte um valor em dólares para reais.

    Args:
        valor_usd: valor em dólares, ex.: 12.5.
        cotacao: quantos reais vale 1 dólar, ex.: 5.40.
    """
    return f"R$ {valor_usd * cotacao:.2f}"


print(json.dumps(converter_para_reais.to_dict(), indent=2, ensure_ascii=False))
print(converter_para_reais.call({"valor_usd": 12.5, "cotacao": 5.4}))   # R$ 67.50
```
Compare a saída do `to_dict()` com o JSON que você viu na lição 1: é o mesmo formato, agora gerado a partir da função.
:::

:::nota2026
Nas versões recentes do SDK em Python, o Tool Runner também trata `pause_turn` sozinho: reenvia a conversa e continua. Cada retomada conta para o `max_iterations`. Nas versões antigas, o runner parava no turno pausado e você precisava tratá-lo à mão.
:::

## Loop à mão ou Tool Runner?

A recomendação da Anthropic é **começar pelo Tool Runner**. Ele não é uma caixa-preta: entrega cada mensagem antes de rodar as ferramentas, deixa você pedir aprovação dentro da função, alterar resultados e limitar as voltas. "Preciso de controle", sozinho, raramente é motivo para abandoná-lo.

O Atlas escreve o loop à mão por três razões:

1. **Ensinar.** Este curso quer que você veja cada peça do [[harness]].
2. **Controlar o loop inteiro.** O Atlas checa um [[orçamento]] em dólares antes de cada chamada, cria um [[span]] por passo, decide quando rodar ferramentas em paralelo e usa um cliente próprio que permite testar tudo sem gastar tokens.
3. **Não depender de um recurso beta.** O runner ainda está em beta.

| Situação | Escolha |
|---|---|
| Protótipo, script, agente com poucas ferramentas | Tool Runner |
| Precisa de aprovação humana ou de logs | Tool Runner, com a lógica dentro das funções |
| Precisa controlar orçamento, tracing e paralelismo do jeito da sua empresa | Loop à mão |
| Quer aprender como agentes funcionam | Loop à mão, pelo menos uma vez |

## Ferramentas de servidor

Até aqui, toda ferramenta era uma função **sua**, que roda no **seu** computador. As ferramentas de servidor rodam nos servidores da Anthropic. Você só as declara na lista `tools`, sem escrever código:

```json title="declarando ferramentas de servidor"
[
  {"type": "web_search_20260209", "name": "web_search"},
  {"type": "web_fetch_20260209", "name": "web_fetch"}
]
```

- **`web_search`** faz buscas na internet e devolve resultados com as fontes.
- **`web_fetch`** baixa e lê o conteúdo de uma página.
- **`code_execution`** (tipo atual: `code_execution_20260521`) roda código num ambiente isolado (uma [[sandbox]]) da Anthropic, útil para analisar dados e gerar gráficos. As versões `_20260209` da busca e da leitura já rodam código por dentro para filtrar os resultados, então você não precisa declarar `code_execution` só para isso. Declare quando o modelo precisar analisar dados.

O número no `type` é a versão da ferramenta. Versões novas trazem melhorias, por isso vale conferir a documentação ao começar um projeto.

:::nota2026
As versões `_20260209` de busca e leitura da web fazem **filtragem dinâmica**: o modelo escreve e roda um pequeno código para filtrar os resultados antes que eles entrem no contexto. Isso economiza tokens e melhora a precisão, e já vem embutido. Não é preciso declarar `code_execution` para isso. Aliás, declare `code_execution` só se o seu app precisar dele para outra coisa: junto com essas ferramentas, ele cria um segundo ambiente de execução que pode confundir o modelo.
:::

### O que muda no loop

| | Ferramenta sua (cliente) | Ferramenta de servidor |
|---|---|---|
| Quem executa | O seu código | A Anthropic |
| O que volta na resposta | Bloco `tool_use`, e você devolve o `tool_result` | Blocos `server_tool_use` e o resultado, já prontos |
| Seu trabalho no loop | Executar e devolver | Nada, exceto tratar `pause_turn` |
| Exemplos | `consultar_vendas`, `calcular` | `web_search`, `web_fetch`, `code_execution` |

O servidor roda o próprio loop interno. Se esse loop demora demais, a resposta volta com `stop_reason = "pause_turn"`. Basta chamar de novo com o mesmo histórico, sem acrescentar "continue", e o servidor retoma de onde parou. Por isso o loop do Atlas e o do exemplo 05 tratam `pause_turn` com um simples `continue`.

## Cuidados

- **Custo.** Buscas e execução de código são cobradas à parte, além dos tokens. Os resultados de busca também entram no contexto. Confira os preços atuais antes de liberar em produção.
- **Conteúdo da web não é confiável.** Uma página pode conter instruções escondidas para o modelo. Isso é [[injeção de prompt]], e o módulo 9 mostra como se proteger.
- **Dados da empresa.** Para dados internos, como as vendas do Café Aurora, você continua precisando de ferramentas suas. A Anthropic não tem acesso ao seu banco.

:::quiz
? Qual é a principal vantagem do Tool Runner sobre o loop à mão?
+ Ele escreve o loop e o esquema por você, a partir dos tipos e da docstring da função.
- Ele deixa o modelo executar código no seu computador sem validação.
- Ele dispensa o limite de iterações.
> O runner gera o esquema, executa as funções, devolve os resultados e repete. Você continua podendo pedir aprovação e limitar as voltas.

? Com `web_search`, a resposta voltou com `stop_reason = "pause_turn"`. O que você faz?
- Acrescenta uma mensagem "Continue, por favor." e chama de novo.
+ Chama de novo com o mesmo histórico, sem acrescentar nada.
- Considera a resposta final e mostra ao usuário.
> O servidor pausou o próprio loop interno. Reenviar o histórico faz ele retomar de onde parou. Uma mensagem extra pode atrapalhar.

? Por que `consultar_vendas` não pode ser uma ferramenta de servidor?
- Porque ferramentas de servidor não aceitam SQL.
+ Porque os dados de vendas estão na sua infraestrutura, e só o seu código tem acesso a eles.
- Porque ferramentas de servidor são mais lentas.
> Ferramentas de servidor rodam nos servidores da Anthropic e só alcançam o que é público, como a web, ou o que você envia, como arquivos. Dados internos pedem ferramentas suas.
:::

@@ licao mcp | MCP: ferramentas que qualquer agente usa | 15 min

Você construiu ferramentas ótimas para o Atlas. Agora outra equipe quer usar a mesma busca nos documentos dentro do Claude Code. Um colega quer usá-la no editor dele. Sem um padrão, cada um copiaria o código e adaptaria para o seu app. O [[MCP]] resolve isso: você escreve a ferramenta uma vez e qualquer aplicação compatível pode usá-la.

## O problema m × n

Imagine 5 aplicações de IA (Claude Code, Claude Desktop, um editor, o Atlas, um chatbot interno) e 6 fontes de dados (documentos, vendas, GitHub, Slack, calendário, banco). Sem padrão, são 5 × 6 = 30 integrações diferentes. Com um protocolo comum, cada aplicação aprende o protocolo uma vez e cada fonte o implementa uma vez: 5 + 6 = 11 peças.

:::analogia
É o mesmo raciocínio da tomada padrão ou do USB-C. Antes, cada aparelho tinha seu carregador. Com um conector comum, qualquer carregador serve em qualquer aparelho. O MCP é o "USB-C" entre agentes e ferramentas.
:::

## As peças do MCP

:::flow
Host | o app que a pessoa usa: Claude Code, um editor, o Atlas
Cliente MCP | a parte do host que fala o protocolo
Servidor MCP | o programa que oferece ferramentas e dados
Ferramentas e dados | buscar_documentos, consultar_vendas...
:::

- O **[[servidor MCP]]** oferece três tipos de coisa: **ferramentas** (funções que o modelo pode pedir), **[[recursos MCP|recursos]]** (dados para leitura, como a lista de documentos) e **prompts** (modelos de prompt prontos).
- O **[[cliente MCP]]** fica dentro do app. Ele conecta ao servidor, pergunta o que há disponível (`list_tools`) e repassa os pedidos (`call_tool`).
- O **[[transporte]]** é o "fio" da conversa. Com `stdio`, o app inicia o servidor como um processo local e conversa por entrada e saída padrão. Com Streamable HTTP, o servidor roda em outra máquina e é acessado pela rede.

## O servidor MCP do Atlas

O Atlas expõe duas ferramentas e um recurso em cerca de 50 linhas:

::arquivo src/atlas/servidor_mcp.py

Repare em quatro detalhes:

1. **Reaproveitamento.** As funções não reimplementam nada: passam por `registro.executar`. A validação, os limites e as proteções de SQL continuam valendo.
2. **Erro continua sendo erro.** A função `executar` do servidor confere o `.erro` do `Resultado`. Se a ferramenta falhou, ela levanta `ToolError`, e o SDK do MCP devolve ao cliente um resultado com `is_error` verdadeiro, com a mensagem no texto.
3. **Docstrings viram descrições.** Como no Tool Runner, o SDK do MCP gera nome, descrição e esquema a partir da função.
4. **Somente leitura.** O servidor não expõe `salvar_relatorio`. Ao publicar ferramentas para outros apps, comece só com as que leem.

:::biblioteca mcp (instalada pelo uv sync --extra mcp)
O SDK oficial do MCP para Python. Ele tem as duas pontas: o servidor, que oferece ferramentas, e o cliente, que as usa. No Atlas, é opcional: só entra com o extra `mcp`.

| Chamada | Recebe | Devolve |
|---|---|---|
| `MCPServer(nome, instructions=...)` | o nome do servidor e, se quiser, instruções para quem vai usá-lo | um servidor |
| `@servidor.tool()` em cima de um `def` | a função logo abaixo | a mesma função, registrada como ferramenta. Nome, descrição e esquema saem do nome, da docstring e dos tipos |
| `@servidor.resource("atlas://documentos")` | o endereço (URI) do recurso | a função, registrada como recurso de leitura |
| `servidor.run()` | o transporte: `"stdio"` (o padrão) ou `"streamable-http"` | nada; fica rodando até o processo terminar |
| `raise ToolError(mensagem)` (de `mcp.server.mcpserver.exceptions`), dentro de uma ferramenta | a mensagem do erro | nada; o cliente recebe `is_error` verdadeiro e a mensagem. Outras exceções viram só "Error executing tool ...", sem a mensagem, para não vazar detalhes internos |
| `StdioServerParameters(command=..., args=[...])` | o programa e os argumentos que iniciam o servidor | a "receita" para iniciar o servidor como processo |
| `stdio_client(receita)` | a receita acima | usado com `async with`: inicia o servidor e entrega o par `(leitura, escrita)` |
| `ClientSession(leitura, escrita)` | o par do `stdio_client` | usado com `async with`: uma sessão aberta com o servidor |
| `await sessao.initialize()` | nada | o resultado do aperto de mãos (o exemplo não usa) |
| `await sessao.list_tools()` | nada | um resultado com `.tools`: a lista de ferramentas, cada uma com `.name`, `.description` e `.input_schema` |
| `await sessao.call_tool(nome, argumentos)` | o nome da ferramenta e um `dict` | um resultado com `.content` (uma lista de blocos; o texto fica em `.content[0].text`) e `.is_error` |
:::

No `servidor_mcp.py`, a variável do servidor se chama `mcp`, o mesmo nome do pacote. Então `@mcp.tool()` é o método `tool` **do servidor** criado na linha de cima. Os parênteses em `@mcp.tool()` existem porque `tool()` é chamado primeiro e devolve o decorador de verdade.

:::funcao def buscar_documentos(consulta: str, limite: int = 3) -> str
Para que serve: Expõe a busca do Atlas como ferramenta MCP, para qualquer cliente MCP chamar.
Recebe: `consulta` (`str`) e `limite` (`int`, padrão 3). Os tipos viram o esquema que o cliente vê.
Devolve: o texto do resultado (`str`), o mesmo que o agente do Atlas receberia.
Usa: `executar("buscar_documentos", {...})`, a função de apoio logo acima no arquivo. Toda a validação do Pydantic continua valendo: um `limite` de 50 volta ao cliente como erro.
:::

:::funcao def executar(nome: str, argumentos: dict) -> str
Para que serve: Roda uma ferramenta do Atlas pelo registro e traduz o resultado para o MCP.
Recebe: `nome`, o nome da ferramenta no registro (`str`), e `argumentos`, os argumentos dela (`dict`).
Devolve: o `.conteudo` do `Resultado` (`str`) quando deu certo.
Levanta: `ToolError(resultado.conteudo)` quando `resultado.erro` é verdadeiro. O SDK do MCP transforma isso num resultado com `is_error`, e o cliente fica sabendo que falhou.
Onde aparece: nas duas ferramentas do servidor. O teste `tests/test_servidor_mcp.py` liga um cliente ao servidor no mesmo processo, sem rede, e confere que um `DROP TABLE` chega com `is_error` verdadeiro.
:::

## Usando o servidor como cliente

O exemplo 09 conecta ao servidor, lista as ferramentas e chama uma, sem usar o modelo. Com `--com-claude`, entrega as ferramentas MCP ao Claude pelo Tool Runner:

::arquivo exemplos/09_servidor_mcp.py

O cliente do SDK do MCP é **assíncrono**, e por isso o exemplo tem `async` e `await` por toda parte.

:::biblioteca asyncio (vem com o Python)
Roda código assíncrono: funções que podem pausar enquanto esperam algo (a resposta de outro processo, da rede) sem travar o programa inteiro.

| Chamada | Recebe | Devolve |
|---|---|---|
| `asyncio.run(main(...))` | uma corrotina (o que uma `async def` devolve quando é chamada) | o valor que a corrotina devolver. Roda tudo do começo ao fim e só então segue |
:::

:::conceito async, await e async with
- `async def main(...)` cria uma função assíncrona. Chamar `main(True)` **não roda** o corpo: devolve uma *corrotina*, uma tarefa pronta para rodar. Quem a roda é o `asyncio.run`.
- `await algo` espera o resultado de uma operação assíncrona. Só pode aparecer dentro de uma `async def`.
- `async with` e `async for` são o `with` e o `for` de objetos assíncronos: abrir a conexão com o servidor, receber as mensagens do runner uma por uma.

Regra prática: quando uma biblioteca é assíncrona, quase tudo em volta dela também vira `async`. Mais em [Python que aparece no curso](#ap-l05).
:::

:::funcao async def main(com_claude: bool) -> None
Para que serve: Conecta ao servidor MCP do Atlas, lista as ferramentas, chama uma e, se pedido, entrega as ferramentas ao Claude.
Recebe: `com_claude` (`bool`): `True` quando o comando tem `--com-claude`. A expressão `"--com-claude" in sys.argv` faz essa conta, porque `sys.argv` é a lista de argumentos do comando.
Devolve: nada (`None`). O resultado aparece no terminal.
Efeitos: inicia `python -m atlas.servidor_mcp` como um processo filho e conversa com ele pela entrada e saída padrão (o transporte `stdio`). `sys.executable` é o caminho do Python que está rodando agora, para o servidor subir no mesmo ambiente. Com `com_claude=True`, chama a API e gasta tokens.
Usa: `async_mcp_tool(f, sessao)`, do SDK `anthropic`, que transforma cada ferramenta MCP numa ferramenta do Tool Runner.
:::

:::steps
--- Instale o extra do MCP
```bash
uv sync --extra mcp
```
--- Teste sem gastar tokens
```bash
uv run python exemplos/09_servidor_mcp.py
```
Você deve ver a lista `['buscar_documentos', 'consultar_vendas']` e um trecho da política de reembolso.
--- Conecte ao Claude Code
Este passo é opcional e precisa do Claude Code instalado (o comando `claude` no terminal). Dentro da pasta `projeto-atlas`, registre o servidor:
```bash
claude mcp add atlas -- uv run python -m atlas.servidor_mcp
```
Abra o Claude Code e pergunte "qual loja faturou mais em março de 2026?". Ele vai usar a ferramenta `consultar_vendas` do Atlas.
:::

:::exercicio Seu primeiro servidor MCP
Crie, na pasta `projeto-atlas`, o arquivo `servidor_cardapio.py`, com um servidor MCP chamado `cardapio` e uma ferramenta:

- `preco_produto(produto: str) -> str`: **recebe** o nome do produto e **devolve** o preço, como `"R$ 12.50"`, ou a lista de opções, como no exemplo 05.

Para conferir sem gastar tokens, escreva também um `cliente_cardapio.py` a partir do começo do exemplo 09: troque `args=["-m", "atlas.servidor_mcp"]` por `args=["servidor_cardapio.py"]`, liste as ferramentas e chame `preco_produto` com `{"produto": "cappuccino"}`. Depois do `uv sync --extra mcp`, rode `uv run python cliente_cardapio.py`. A saída deve ser:

```texto
['preco_produto']
R$ 12.50
```
??? Dica
O servidor tem quatro partes: o import de `MCPServer`, a criação (`mcp = MCPServer("cardapio")`), a função com `@mcp.tool()` e uma docstring, e o `mcp.run()` dentro de `if __name__ == "__main__":`. Esse `if` só é verdadeiro quando o arquivo é executado direto, e não quando é importado por outro.
??? Solução
```python title="servidor_cardapio.py"
from mcp.server.mcpserver import MCPServer

CARDAPIO = {"espresso": 7.00, "cappuccino": 12.50, "pão de queijo": 9.00, "cold brew": 15.00}

mcp = MCPServer("cardapio")


@mcp.tool()
def preco_produto(produto: str) -> str:
    """Devolve o preço em reais de um produto do cardápio do Café Aurora."""
    preco = CARDAPIO.get(produto.lower())
    if preco is None:
        return f"Produto não encontrado. Opções: {', '.join(CARDAPIO)}"
    return f"R$ {preco:.2f}"


if __name__ == "__main__":
    mcp.run()
```

```python title="cliente_cardapio.py"
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVIDOR = StdioServerParameters(command=sys.executable, args=["servidor_cardapio.py"])


async def main() -> None:
    async with stdio_client(SERVIDOR) as (leitura, escrita):
        async with ClientSession(leitura, escrita) as sessao:
            await sessao.initialize()
            ferramentas = (await sessao.list_tools()).tools
            print([f.name for f in ferramentas])
            r = await sessao.call_tool("preco_produto", {"produto": "cappuccino"})
            print(r.content[0].text)


asyncio.run(main())
```
Se você mandar `{}` em vez de `{"produto": "cappuccino"}`, o próprio SDK do MCP valida a entrada pelos tipos e devolve um resultado com `is_error` verdadeiro.
:::

## O MCP em 2026

O MCP foi lançado pela Anthropic em novembro de 2024 e virou o padrão do mercado para conectar agentes a ferramentas. Em 2026, duas mudanças importam para quem está começando:

- **Governança aberta.** O protocolo passou a ser mantido pela [[AAIF]], uma fundação ligada à Linux Foundation. Ele deixou de ser "da Anthropic" e passou a ser de todo o setor.
- **Núcleo mais simples.** A versão 2026-07-28 da especificação deixou o núcleo do protocolo sem estado: cada pedido carrega o que precisa e o servidor não guarda a sessão. Isso facilita rodar servidores na nuvem, com vários servidores atrás de um balanceador. Recursos opcionais viraram **extensões**, como tarefas longas (Tasks), interfaces visuais (MCP Apps) e autorização gerenciada pela empresa (Enterprise-Managed Authorization). A mesma versão marcou como obsoletos três recursos antigos (Roots, Sampling e Logging), que continuam funcionando por pelo menos doze meses, e alinhou a autorização ao OAuth 2.0 e ao OpenID Connect.

:::fonte Model Context Protocol e Agentic AI Foundation (2025–2026)
Especificação oficial e notas da versão 2026-07-28 em [modelcontextprotocol.io](https://modelcontextprotocol.io). O anúncio da Agentic AI Foundation, sob a Linux Foundation, com o MCP entre os projetos fundadores, foi feito em dezembro de 2025.
:::

## Cuidados com servidores de terceiros

Um servidor MCP é código e texto de outra pessoa entrando no seu agente. Antes de instalar um:

- **Confie na origem.** Descrições de ferramentas entram no prompt. Um servidor malicioso pode esconder instruções nelas, numa forma de [[injeção de prompt]].
- **Dê o mínimo de permissão.** Um servidor que só precisa ler não deve receber credenciais de escrita.
- **Cuidado com combinações.** Dados privados, conteúdo não confiável e um jeito de enviar dados para fora, juntos, formam a [[tríade letal]] (módulo 9).

## Quando não usar MCP

Se a ferramenta só existe dentro do seu app e ninguém mais vai usá-la, uma função comum é mais simples: menos processos, menos rede, menos pontos de falha. O MCP compensa quando a **mesma** ferramenta precisa servir a vários agentes ou apps.

:::quiz
? Você tem 4 apps de IA e 5 fontes de dados. Quantas integrações precisa, com e sem MCP?
- 20 com MCP e 9 sem.
+ 20 sem padrão (4 × 5) e 9 peças com MCP (4 clientes + 5 servidores).
- 9 nos dois casos.
> Sem padrão, cada app precisa de uma integração para cada fonte. Com MCP, cada app implementa o cliente uma vez e cada fonte implementa o servidor uma vez.

? Por que as funções do `servidor_mcp.py` chamam `registro.executar` em vez de reimplementar a lógica?
+ Para reaproveitar a validação, os limites e as proteções que já existem nas ferramentas do Atlas.
- Porque o MCP exige que tudo passe por um registro.
- Para o servidor ficar mais rápido.
> Um só lugar com as regras de segurança significa que o agente, a API e o servidor MCP se comportam igual. Duplicar código cria versões que divergem com o tempo.

? Qual é o maior risco ao instalar um servidor MCP desconhecido?
- Ele deixar o agente mais lento.
+ As descrições e respostas dele entrarem no contexto do agente e carregarem instruções maliciosas.
- Ele não funcionar com stdio.
> Tudo o que o servidor devolve vira texto que o modelo lê. Instale só servidores de origem confiável e com o mínimo de permissões.
:::
