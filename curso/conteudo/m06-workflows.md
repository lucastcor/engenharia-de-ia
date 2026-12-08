---
id: m06
titulo: Workflows e planejamento
curto: Workflows
linha: padroes
resumo: Os cinco workflows clássicos, o roteamento que economiza dinheiro no Atlas e como pedir ao modelo um plano, em JSON ou em código, e executá-lo com segurança.
objetivos:
- Reconhecer os cinco workflows e escolher o mais simples que resolve o problema
- Explicar o roteador do Atlas e por que ele usa um modelo barato
- Pedir planos estruturados ao modelo, em JSON ou em código, e comparar os dois formatos
- Executar um plano com validação, limites, portões de qualidade e replanejamento
---

@@ licao os-5-workflows | Os 5 workflows | 14 min

Quando alguém começa a construir com LLMs, a tentação é criar logo um [[agente]] autônomo, com muitas ferramentas e liberdade total. Na maior parte dos casos, isso é exagero. Um [[workflow]], em que o **seu código** define o caminho e o modelo trabalha em pontos específicos, costuma ser mais barato, mais rápido e mais previsível.

Esta lição apresenta os cinco workflows clássicos. Eles são peças de Lego: você vai combiná-los no Atlas e em qualquer aplicação que construir.

:::fonte Anthropic, "Building Effective Agents" (dez/2024)
O artigo conta que as implementações mais bem-sucedidas que a Anthropic acompanhou usavam padrões simples e combináveis, e não frameworks complexos. Ele separa **workflows** (caminhos definidos em código) de **agentes** (o modelo dirige o próprio processo) e descreve os cinco workflows desta lição. [Leia o artigo](https://www.anthropic.com/engineering/building-effective-agents).
:::

## Explore os padrões

Clique em cada aba. Os círculos são chamadas ao modelo e os quadrados são código seu. Para cada padrão, veja como funciona, quando usar, quando evitar e onde ele aparece no Atlas.

::widget padroes

## Os cinco, em uma frase cada

:::steps
--- Encadeamento de prompts
No [[encadeamento de prompts]], a tarefa vira uma sequência fixa de passos, e a saída de um é a entrada do próximo. Entre os passos, o seu código pode fazer uma checagem, chamada de [[portão|portão de qualidade]]. Exemplo: gerar tópicos → escrever o e-mail → conferir o tamanho → revisar.
--- Roteamento
No [[roteamento]], um classificador, geralmente um modelo pequeno, decide para qual caminho a entrada vai. Cada caminho tem seu próprio prompt, ferramentas ou modelo. Exemplo: reclamação, dúvida ou elogio recebem tratamentos diferentes.
--- Paralelização
Na [[paralelização]], partes independentes rodam ao mesmo tempo. Há duas variações. No **seccionamento**, cada chamada cuida de uma parte diferente, como produto, ambiente e limpeza num comentário de cliente. Na **votação**, a mesma tarefa roda várias vezes e você compara as respostas para ter mais confiança.
--- Orquestrador-trabalhadores
No padrão [[orquestrador-trabalhadores]], um modelo decide **na hora** em quantas subtarefas dividir o trabalho, delega a [[subagentes]] e junta os resultados. Parece paralelização, mas quem define as partes é o modelo, não o seu código. O módulo 7 inteiro é sobre esse padrão.
--- Avaliador-otimizador
No [[avaliador-otimizador]], um modelo gera, outro avalia com critérios claros e o primeiro revisa, em [[reflexão]] repetida até aprovar ou até um limite de rodadas. Você já o construiu no módulo 4, em `refinar_relatorio`.
:::

## Três deles no código

O exemplo 07 mostra encadeamento, roteamento e paralelização em menos de 70 linhas:

::arquivo exemplos/07_workflows.py

Repare que em nenhum dos três o modelo decide o fluxo. O `assert` do encadeamento, o dicionário `TRATAMENTO` do roteamento e o `ThreadPoolExecutor` da paralelização são código seu. O modelo só preenche os espaços.

O exemplo usa bibliotecas que você já viu: o SDK `anthropic` e o `python-dotenv` (módulo 1), o `BaseModel` do `pydantic` e o `ThreadPoolExecutor` de `concurrent.futures` (módulo 5) e o `Literal` de `typing`. O resumo de cada uma, com o que recebe e devolve, está em [Bibliotecas do curso](#ap-l04).

:::funcao def llm(prompt: str, modelo: str = "claude-opus-5-5", esforco: str = "low") -> str
Para que serve: Faz uma chamada simples ao modelo e devolve só o texto. É o tijolo dos três workflows do exemplo.
Recebe:
- `prompt`: o pedido, que vira a única mensagem `user` (`str`).
- `modelo`: o nome do modelo (`str`). Se você não passar, usa o Opus.
- `esforco`: `"low"`, `"medium"`, `"high"`... (`str`). O padrão é `"low"`, porque cada passo de um workflow é simples.
Devolve: o texto da resposta (`str`), com os blocos `text` juntados e os outros tipos ignorados.
Usa: `client.messages.create(...)`, do SDK.
Exemplo:
```python
topicos = llm("Liste 3 tópicos curtos para um e-mail sobre o novo horário.")
resumo = llm("Resuma em 1 frase: ...", "claude-haiku-5-5")   # outro modelo, pela posição
```
:::

:::funcao def rotear(mensagem: str) -> str
Para que serve: Classifica a mensagem de um cliente numa de três categorias, com o modelo pequeno.
Recebe: `mensagem`, o texto do cliente (`str`).
Devolve: `"reclamacao"`, `"duvida"` ou `"elogio"` (`str`). Nunca outra coisa, porque a resposta segue a classe `Rota`.
Usa: `client.messages.parse(..., output_format=Rota)`. Ele devolve a resposta com o campo `parsed_output`, um objeto `Rota` já validado.
Cuidado: este é o `rotear` do exemplo 07. O do Atlas, na próxima lição, também recebe o cliente e as configurações e devolve o objeto `Rota` inteiro.
:::

:::conceito O Python deste exemplo
- **`TRATAMENTO[cat]`**: o roteamento é só uma consulta a um dicionário. A categoria vira a chave que escolhe o prompt.
- **`lambda a: llm(...)`** é uma função de uma linha, sem nome. Equivale a `def analisar(a): return llm(...)`.
- **`pool.map(funcao, itens)`** chama `funcao(item)` para cada item, em paralelo, e devolve os resultados **na mesma ordem dos itens**. O `list(...)` em volta espera todos ficarem prontos.
- **`with ThreadPoolExecutor() as pool:`** abre um grupo de linhas de execução (*threads*) e, ao sair do bloco, espera todas terminarem.
- **`zip(aspectos, notas)`** junta as duas listas em pares: `("produto", nota1)`, `("ambiente", nota2)`...

Mais detalhes em [Python que aparece no curso](#ap-l05).
:::

:::exercicio Um encadeamento com portão
Escreva `encadear(etapas, entrada)`:

- **Recebe** `etapas`, uma lista de funções que recebem um `str` e devolvem um `str`, e `entrada` (`str`).
- **Devolve** o texto (`str`) que sai da última etapa. A saída de cada etapa é a entrada da próxima.

Um portão de qualidade é só mais uma etapa: devolve o texto igual se ele está bom e levanta um erro se não está. Para conferir, use funções comuns no lugar do modelo:

```python
def portao_tamanho(texto: str) -> str:
    if len(texto.split()) >= 200:
        raise ValueError("portão de qualidade: rascunho longo demais")
    return texto

print(encadear([str.strip, str.upper, portao_tamanho], "  bom dia  "))   # BOM DIA
encadear([lambda t: t * 300, portao_tamanho], "palavra ")                # ValueError: o fluxo para no portão
```
??? Dica
Guarde o texto numa variável e, num `for`, troque o valor dela pelo resultado de cada etapa: `texto = etapa(texto)`.
??? Solução
```python
def encadear(etapas, entrada: str) -> str:
    texto = entrada
    for etapa in etapas:
        texto = etapa(texto)   # a saída de uma etapa é a entrada da próxima
    return texto
```
Com o modelo, cada etapa seria algo como `lambda t: llm(f"Revise o e-mail:\n{t}")`. O portão continua sendo código seu.
:::

:::exercicio Rode uma função em paralelo
Escreva `em_paralelo(funcao, itens)`:

- **Recebe** uma `funcao` de um argumento e uma lista `itens`.
- **Devolve** uma lista com `funcao(item)` de cada item, **na mesma ordem** de `itens`, calculados ao mesmo tempo.

Para conferir: `em_paralelo(str.upper, ["a", "b"])` devolve `['A', 'B']`. Com uma função que espera 0,2 segundo (`time.sleep(0.2)`), quatro itens devem levar perto de 0,2 segundo, e não 0,8.
??? Dica
É a última parte do exemplo 07, sem o `lambda`: um `with ThreadPoolExecutor() as pool:` e um `pool.map`.
??? Solução
```python
from concurrent.futures import ThreadPoolExecutor

def em_paralelo(funcao, itens: list) -> list:
    with ThreadPoolExecutor() as pool:
        return list(pool.map(funcao, itens))   # pool.map mantém a ordem dos itens
```
Use só com tarefas que passam o tempo **esperando**, como chamadas à API. Se uma depende da outra, elas não podem rodar juntas.
:::

:::pratica
O [Caderno 5 do laboratório](#lab-l06) tem estes exercícios com testes prontos e os quatro padrões rodando sem chave, com funções de mentira no lugar do modelo. Lá você mede o ganho de tempo da paralelização.
:::

## Combinando padrões

Aplicações reais misturam padrões. O Atlas tem as peças para montar este fluxo:

:::flow
Mensagem | chega do usuário
Roteador | conversa ou pesquisa? (roteamento)
Agente | pesquisa com ferramentas, em loop
Crítico | pode revisar o relatório (avaliador-otimizador)
:::

Na interface de terminal, as peças aparecem em modos diferentes. No modo conversa (`uv run atlas`, sem pergunta), cada mensagem passa pelo roteador e, se for pesquisa, vai para o agente. Com uma pergunta única (`uv run atlas "..."`), o roteador não roda, e a opção `--revisar` passa a resposta pelo crítico (`refinar_relatorio`, do módulo 4). Também com pergunta única, `--equipe` troca o agente único por um orquestrador com trabalhadores em paralelo.

## Como escolher

| Se a sua tarefa... | Comece com |
|---|---|
| tem passos sempre iguais | Encadeamento |
| tem tipos de entrada bem diferentes | Roteamento |
| tem partes independentes, ou você quer mais confiança | Paralelização |
| se divide em partes que só dá para saber na hora | Orquestrador-trabalhadores |
| tem critérios claros de qualidade, e revisar melhora o resultado | Avaliador-otimizador |
| é aberta, com caminho impossível de prever | Agente |

:::dica Comece pelo mais simples
Primeiro tente uma única chamada bem feita ao modelo, com bom prompt e bons exemplos. Se não bastar, passe para um workflow. Só use um agente quando o caminho realmente não puder ser previsto. Cada degrau a mais traz custo, [[latência]] e mais formas de dar errado.
:::

## Erros comuns

- **Começar pelo framework.** Frameworks escondem os prompts e o fluxo, o que dificulta entender os erros. Escreva primeiro com chamadas diretas à API, como no exemplo 07.
- **Workflow com cara de agente.** Se o seu "agente" sempre faz os mesmos três passos, ele é um encadeamento. Escreva-o como encadeamento: fica mais barato e mais fácil de testar.
- **Paralelizar passos dependentes.** Se o passo B precisa do resultado de A, eles não podem rodar juntos.

:::quiz
? Qual é a diferença entre paralelização e orquestrador-trabalhadores?
- A paralelização usa vários modelos e o orquestrador usa um só.
+ Na paralelização o seu código define as partes. No orquestrador, o modelo decide as subtarefas na hora.
- Não há diferença; são dois nomes para o mesmo padrão.
> Os desenhos se parecem, mas quem divide o trabalho é diferente. Com partes conhecidas de antemão, use paralelização. Quando a divisão depende da pergunta, use orquestrador.

? Um sistema sempre resume um contrato, depois extrai as datas e depois gera um alerta. Que padrão é esse?
+ Encadeamento de prompts.
- Agente autônomo.
- Avaliador-otimizador.
> Os passos são fixos e cada um usa a saída do anterior. Não há decisão de caminho pelo modelo, então não é preciso um agente.

? Pela dica desta lição, qual é a ordem recomendada de complexidade?
- Agente, depois workflow, depois uma chamada única.
+ Uma chamada bem feita, depois workflow, depois agente.
- Sempre começar com orquestrador-trabalhadores.
> Cada degrau acrescenta custo e pontos de falha. Suba só quando o degrau anterior não resolver.
:::

@@ licao roteamento | Roteamento no Atlas | 12 min

A maioria das mensagens que um assistente recebe é simples: "oi", "obrigado", "você é um robô?". Mandar essas mensagens para o agente completo seria desperdício: o modelo mais caro, com o [[prompt de sistema]] longo, as [[ferramentas]] e até 12 passos de loop. O [[roteamento]] resolve isso com uma pergunta barata feita antes: "esta mensagem precisa mesmo do agente?".

## O fluxo

:::flow
Mensagem | "bom dia, Atlas!"
Roteador | modelo rápido classifica: conversa
Caminho barato | modelo rápido responde em até 2 frases
:::

Se o roteador disser "pesquisa", a mensagem segue para o agente completo, com ferramentas e o modelo principal.

## O código

A rota é uma [[saída estruturada]]. O campo `categoria` só pode ter dois valores, e o modelo precisa explicar a escolha:

::arquivo src/atlas/workflows.py#Rota

`Literal`, do módulo `typing` (vem com o Python), diz que o valor só pode ser um dos listados. `BaseModel` e `Field` são do [[Pydantic]], que você usou no módulo 5. O resumo dos dois está em [Bibliotecas do curso](#ap-l04).

:::funcao class Rota(categoria, motivo)
Para que serve: O formato da resposta do roteador. Vai no parâmetro `output_format` de uma chamada com saída estruturada.
Campos:
- `categoria` (`Literal["conversa", "pesquisa"]`): só aceita uma dessas duas palavras.
- `motivo` (`str`): uma frase explicando a escolha. O `Field(description=...)` vira a descrição do campo no esquema que o modelo lê.
Exemplo:
```python
Rota(categoria="conversa", motivo="cumprimento")   # válido
Rota(categoria="Conversa.", motivo="cumprimento")  # levanta ValidationError
```
:::

A função `rotear` chama o modelo rápido (`modelo_rapido`, um Haiku) com [[esforço]] baixo:

::arquivo src/atlas/workflows.py#rotear

:::funcao def rotear(cliente: Cliente, settings: Settings, mensagem: str, tracer: Tracer | None = None) -> Rota
Para que serve: Pergunta ao modelo rápido se a mensagem é conversa ou pesquisa e registra o motivo no trace.
Recebe:
- `cliente`: quem fala com o modelo. Pode ser o `ModelClient` real ou um [[cliente falso]] nos testes; basta ter o método `parse`.
- `settings`: as configurações do Atlas; daqui sai `settings.modelo_rapido`.
- `mensagem`: o texto do usuário (`str`).
- `tracer` (opcional): onde gravar o span. Sem ele, `Tracer()` cria um descartável.
Devolve: um objeto `Rota`. Leia `rota.categoria` e `rota.motivo`.
Usa:
- `cliente.parse(..., output_format=Rota)`: a chamada com saída estruturada; `resposta.parsed_output` é a `Rota` pronta.
- `prompts.carregar("roteador")`: lê o arquivo `prompts/roteador.md` e devolve o texto.
- `anotar_uso(span, modelo, resposta)`: copia para o span os tokens (inclusive os de cache lidos e criados), o `stop_reason` e o custo da resposta.
Efeitos: acrescenta ao tracer um span chamado `roteador`, com o custo e o `motivo`.
:::

:::conceito O Python de rotear
- **`tracer: Tracer | None = None`**: o parâmetro aceita um `Tracer` ou `None`, e o padrão é `None`.
- **`tracer or Tracer()`**: `a or b` devolve `a` se ele tiver valor, senão devolve `b`. Aqui: use o tracer recebido ou crie um novo.
- **`with ... .span("llm", "roteador") as span:`** abre um span e, ao sair do bloco, fecha e mede quanto tempo passou, mesmo se der erro. Dentro do bloco, `span` é o objeto que recebe os atributos.

Mais em [Python que aparece no curso](#ap-l05).
:::

O prompt do roteador é curto e tem uma regra para os casos duvidosos:

::arquivo src/atlas/prompts/roteador.md

O caminho barato também usa o modelo rápido, sem ferramentas:

::arquivo src/atlas/workflows.py#responder_conversa

:::funcao def responder_conversa(cliente: Cliente, settings: Settings, mensagem: str, tracer: Tracer | None = None) -> str
Para que serve: O caminho barato: responde em até 2 frases, com o modelo rápido e sem ferramentas.
Recebe: os mesmos parâmetros de `rotear`.
Devolve: o texto da resposta (`str`).
Usa: `cliente.create(...)` e a junção dos blocos de texto com `"".join(b.text for b in resposta.content if b.type == "text")`.
Efeitos: acrescenta um span `conversa` ao tracer, com o custo.
:::

E é na interface de terminal que tudo se liga:

::arquivo src/atlas/cli.py:88-93

A linha do `if` faz duas coisas de uma vez: chama `rotear(...)` e já lê `.categoria` do objeto que volta. Se for conversa, o `continue` pula o resto do laço e volta a esperar a próxima mensagem, sem passar pelo agente.

## As decisões por trás de 30 linhas

### Categorias garantidas pelo esquema

`Literal["conversa", "pesquisa"]` faz a API garantir que a resposta seja uma das duas palavras. Sem isso, o modelo poderia responder "Conversa." ou "acho que é pesquisa", e o seu `if` quebraria.

### Um campo de motivo

O campo `motivo` não muda o caminho escolhido, mas `rotear` o grava no span `roteador`, e ele aparece nos [[traces]]. Quando o roteador errar, você vai querer saber **por quê**. Ele também ajuda o modelo a pensar um pouco antes de escolher.

### Erros que custam diferente

Os dois erros possíveis não custam o mesmo:

| Erro do roteador | Consequência |
|---|---|
| Manda conversa para pesquisa | Gasta um pouco mais, mas a resposta sai certa. |
| Manda pesquisa para conversa | O usuário recebe uma resposta sem dados, possivelmente inventada. |

Por isso o prompt diz "Na dúvida, escolha 'pesquisa'". Quando um erro é muito pior que o outro, você empurra o roteador para o lado seguro.

### Um modelo pequeno no roteador

Se o roteador usasse o modelo mais caro, a economia sumiria. O trabalho é simples, e um modelo pequeno faz bem e rápido.

## Roteamento por dificuldade

O Atlas roteia por **tipo** de mensagem. Outra forma muito usada é rotear por **dificuldade**: perguntas fáceis e comuns vão para um modelo pequeno e barato, e as difíceis para um modelo grande. Como os preços entre modelos podem variar muito, essa técnica costuma ser uma das maiores fontes de economia em produção.

:::cols
**Roteamento por classificação**

Um modelo pequeno decide antes qual modelo vai responder. Custa uma chamada extra, sempre.
|||
**Cascata**

O modelo pequeno tenta primeiro. Se a resposta não passa numa checagem (formato, confiança, um juiz), o pedido sobe para o modelo grande. Custa caro só quando precisa.
:::

O módulo 14 mostra como um [[gateway de LLM]] pode fazer esse roteamento para todos os apps da empresa.

## Como saber se o roteador está bom

O roteador é um classificador, e classificadores se medem com dados. Junte umas 50 mensagens reais, marque à mão a categoria certa de cada uma e veja quantas o roteador acerta. Olhe com atenção principalmente para as pesquisas mandadas para conversa, que são o erro caro. O teste `test_roteador`, em `tests/test_api_workflows.py`, confere a ligação sem gastar tokens. O módulo 11 ensina a montar essa [[avaliação]] com mensagens reais.

:::exercicio Um roteador com saída segura
Escreva `rotear(pergunta, rotas, classificar, seguro="pesquisa")`:

- **Recebe** a `pergunta` (`str`); `rotas`, um `dict` que liga cada categoria (`str`) a uma função que responde (recebe a pergunta e devolve um `str`); `classificar`, uma função que recebe a pergunta e devolve o nome de uma categoria (`str`); e `seguro`, a categoria usada quando a classificação vem estranha.
- **Devolve** a resposta (`str`) da rota escolhida.
- Se `classificar` devolver algo que não está em `rotas`, use a rota `seguro`.

Para conferir, troque o modelo por funções de mentira:

```python
rotas = {
    "conversa": lambda p: "Oi! Em que posso ajudar?",
    "pesquisa": lambda p: f"[agente pesquisa: {p}]",
}
def classificar(p):
    return "conversa" if p.lower() in {"oi", "bom dia!", "obrigado"} else "pesquisa"

print(rotear("Bom dia!", rotas, classificar))           # Oi! Em que posso ajudar?
print(rotear("vendas de março?", rotas, classificar))   # [agente pesquisa: vendas de março?]
print(rotear("oi", rotas, lambda p: "Conversa."))       # categoria estranha: [agente pesquisa: oi]
```
??? Dica
Guarde a categoria numa variável. Se `categoria not in rotas`, troque pelo valor de `seguro`. Depois, `rotas[categoria]` é uma função: chame-a com a pergunta.
??? Solução
```python
from typing import Callable

def rotear(pergunta: str, rotas: dict[str, Callable[[str], str]],
           classificar: Callable[[str], str], seguro: str = "pesquisa") -> str:
    categoria = classificar(pergunta)
    if categoria not in rotas:     # "Conversa." ou "acho que é pesquisa": vai para o lado seguro
        categoria = seguro
    return rotas[categoria](pergunta)
```
`Callable[[str], str]` é a dica de tipo para "uma função que recebe um `str` e devolve um `str`". No Atlas, quem garante uma categoria válida é o `Literal` da `Rota`. Sem saída estruturada, a checagem fica no seu código. O [Caderno 5 do laboratório](#lab-l06) tem este exercício com testes prontos.
:::

## Erros comuns

- **Categorias demais.** Com 12 categorias parecidas, o roteador erra muito. Comece com 2 ou 3 bem diferentes.
- **Roteador sem saída segura.** Defina o que acontece quando a classificação falha, por exemplo seguir para o caminho completo.
- **Nunca medir.** Um roteador que erra 20% das pesquisas pode passar despercebido por meses se ninguém olhar.

:::quiz
? Por que o prompt do roteador diz "Na dúvida, escolha 'pesquisa'"?
- Porque pesquisa é mais barata.
+ Porque mandar uma pesquisa para o caminho de conversa é o erro mais grave: a resposta sairia sem dados.
- Porque o modelo rápido não sabe responder conversas.
> Quando os dois erros têm custos diferentes, você inclina o classificador para o erro mais barato. Gastar um pouco mais é melhor que responder errado.

? Para que serve `Literal["conversa", "pesquisa"]` na classe `Rota`?
+ Para a saída estruturada garantir que a categoria seja exatamente uma das duas palavras.
- Para traduzir a resposta para o português.
- Para o roteador usar o modelo mais barato.
> Com o esquema restrito, o seu código pode comparar `categoria == "conversa"` com segurança, sem tratar variações de texto.

? Na estratégia de cascata, quando o modelo grande é chamado?
- Sempre, junto com o pequeno.
+ Só quando a resposta do modelo pequeno não passa numa checagem.
- Nunca; a cascata usa só modelos pequenos.
> A cascata tenta o caminho barato primeiro e só paga pelo modelo grande nos casos difíceis.
:::

@@ licao planejamento | Planejamento: planos em JSON e em código | 14 min

No [[loop do agente]], o modelo decide um passo de cada vez. Para perguntas maiores, como "compare as três lojas, veja quem bateu a meta e sugira ações", funciona melhor pedir **antes** um plano: a lista de passos que o modelo pretende seguir. Esse é o padrão de [[planejamento]].

Com um plano em mãos, o seu código ganha algo valioso: dá para **ler, validar, mostrar ao usuário e limitar** o que vai acontecer antes que aconteça.

## Do texto solto ao código

Um plano pode ser escrito de três jeitos. Cada um é mais fácil de executar com segurança que o anterior, mas pede mais cuidado de quem escreve.

:::flow
Texto livre | "primeiro vejo as vendas, depois..."
JSON | lista de passos com campos fixos
Código | um programa que chama as ferramentas
:::

- **Texto livre** é fácil de gerar e difícil de executar: o seu código teria de "entender" a frase.
- **[[JSON]]** tem campos fixos que o seu código lê e valida com um esquema.
- **Código** é o formato mais expressivo: permite laços, condições e variáveis.

## Planos em JSON no Atlas

O modo equipe do Atlas pede um plano em JSON. O prompt do planejador é curto:

::arquivo src/atlas/prompts/planejador.md

E o formato é uma classe [[Pydantic]] usada como saída estruturada:

::arquivo src/atlas/equipe.py#Plano

Este é o plano mais simples possível: uma lista de 1 a 4 subperguntas independentes. O limite `max_length=4` não é enfeite. Ele impede que um plano exagerado crie 30 trabalhadores e estoure o [[orçamento]].

:::funcao class Plano(subperguntas)
Para que serve: O formato do plano do modo equipe. O planejador usa esta classe como `output_format`.
Campos:
- `subperguntas` (`list[str]`): de 1 a 4 perguntas independentes. `Field(min_length=1, max_length=4)` põe esses limites na validação do Pydantic. No esquema enviado à API só o mínimo vira regra (`minItems: 1`): o SDK tira o máximo, que a saída estruturada não aceita, e o escreve na descrição do campo, como dica para o modelo. Se a resposta vier com 5 itens, `parse` levanta `ValidationError` (resumo da biblioteca em [Bibliotecas do curso](#ap-l04)).
Exemplo:
```python
Plano(subperguntas=["Faturamento da loja Centro em março de 2026?"])   # válido
Plano(subperguntas=[])            # ValidationError: precisa de pelo menos 1
Plano(subperguntas=["p"] * 5)     # ValidationError: no máximo 4 (["p"] * 5 repete o item 5 vezes)
```
Onde aparece: em `pesquisar_em_equipe`, que você lê no módulo 7.
:::

### Um plano mais rico

Para tarefas com dependências, o plano precisa dizer a ordem e o que cada passo usa. Um esboço, que **não** faz parte do Atlas, ficaria assim:

```python title="esboço: um plano com dependências"
from typing import Literal
from pydantic import BaseModel, Field

class Passo(BaseModel):
    id: int
    ferramenta: Literal["consultar_vendas", "buscar_documentos", "calcular"]
    objetivo: str = Field(description="O que este passo deve descobrir")
    depende_de: list[int] = Field(default_factory=list)

class PlanoDetalhado(BaseModel):
    passos: list[Passo] = Field(min_length=1, max_length=6)
```

```json title="um plano que o modelo poderia devolver"
{
  "passos": [
    {"id": 1, "ferramenta": "consultar_vendas", "objetivo": "faturamento por loja em março de 2026"},
    {"id": 2, "ferramenta": "buscar_documentos", "objetivo": "meta mensal de cada loja"},
    {"id": 3, "ferramenta": "calcular", "objetivo": "percentual da meta por loja", "depende_de": [1, 2]}
  ]
}
```

O `Literal` limita as ferramentas às que existem. O `depende_de` diz que o passo 3 só roda depois do 1 e do 2. Os passos 1 e 2 podem rodar [[em paralelo]].

Repare em `Field(default_factory=list)`. Quando o modelo não manda `depende_de`, o Pydantic chama `list()` e cria uma lista vazia nova para aquele passo. É o jeito seguro de dar uma lista como valor padrão (nas dataclasses, escrever `= []` nem é permitido).

:::exercicio Escreva o esquema do plano
Sem olhar o esboço acima, escreva as classes `Passo` e `PlanoDetalhado` com Pydantic:

- `Passo` tem `id` (`int`), `ferramenta` (só `"consultar_vendas"`, `"buscar_documentos"` ou `"calcular"`), `objetivo` (`str`) e `depende_de` (lista de `int`, vazia se não vier).
- `PlanoDetalhado` tem `passos`: uma lista de 1 a 6 `Passo`.

Para conferir, use `PlanoDetalhado.model_validate(dados)`: ele **recebe** um `dict` e **devolve** um `PlanoDetalhado`, ou levanta `ValidationError`.

```python
bom = {"passos": [{"id": 1, "ferramenta": "calcular", "objetivo": "2 + 2"}]}
print(PlanoDetalhado.model_validate(bom).passos[0].depende_de)   # []

ruim = {"passos": [{"id": 1, "ferramenta": "apagar_tudo", "objetivo": "x"}]}
PlanoDetalhado.model_validate(ruim)   # ValidationError: a ferramenta não está na lista
```
??? Dica
Três peças: `Literal[...]` para a lista fechada de ferramentas, `Field(default_factory=list)` para a lista vazia e `Field(min_length=1, max_length=6)` para o tamanho do plano.
??? Solução
```python
from typing import Literal
from pydantic import BaseModel, Field

class Passo(BaseModel):
    id: int
    ferramenta: Literal["consultar_vendas", "buscar_documentos", "calcular"]
    objetivo: str
    depende_de: list[int] = Field(default_factory=list)

class PlanoDetalhado(BaseModel):
    passos: list[Passo] = Field(min_length=1, max_length=6)
```
Um plano com 7 passos também levanta `ValidationError`. Com o modelo, você passaria `output_format=PlanoDetalhado`, e o plano já chegaria validado.
:::

## Planos em código

O JSON tem um limite: só expressa o que você previu nos campos. E se o plano precisar de "para cada loja, busque a meta; se ficou abaixo de 80%, procure reclamações"? Você teria de inventar campos para laços e condições.

A alternativa é pedir ao modelo um **programa**. As ferramentas viram funções que o código chama:

```python title="um plano escrito como código (ilustrativo)"
linhas = consultar_vendas(
    "SELECT loja, SUM(total) FROM vendas WHERE data LIKE '2026-03%' GROUP BY loja"
)
alertas = []
for loja, total in linhas:                 # um laço sobre as lojas
    meta = buscar_meta(loja)
    pct = total / meta * 100
    if pct < 80:                           # uma condição
        alertas.append(f"{loja}: {pct:.0f}% da meta")
print("\n".join(alertas) or "Todas as lojas passaram de 80% da meta.")
```

Dois detalhes de Python: `for loja, total in linhas` desempacota cada linha, um par `(loja, total)`, em duas variáveis; e `texto or "outro"` usa o segundo texto quando o primeiro está vazio, que é o caso de `"\n".join([])`.

Os modelos escrevem código muito bem, porque viram muito código no [[treinamento]]. Além das suas ferramentas, o programa pode usar qualquer biblioteca, como pandas para tabelas. Essa ideia de usar código como ação é chamada de [[CodeAct]].

:::fonte Andrew Ng, curso "Agentic AI", módulo de planejamento (DeepLearning.AI, 2025)
O curso compara planos em JSON com planos em código. A conclusão é que pedir ao modelo para escrever código costuma ser mais expressivo, porque o código acessa milhares de funções prontas em vez de só as ferramentas que você criou. O curso também mostra que esse código deve rodar num ambiente isolado. A ideia vem do artigo *Executable Code Actions Elicit Better LLM Agents* (Wang et al., 2024), que propôs o CodeAct.
:::

## JSON ou código?

:::cols
**Plano em JSON**

- Fácil de validar com um esquema.
- Você controla exatamente quais ferramentas existem.
- Seguro: o seu código executa cada passo.
- Limitado: laços e condições ficam difíceis.
|||
**Plano em código**

- Muito expressivo: laços, condições, bibliotecas.
- Menos passos de ida e volta ao modelo.
- Exige rodar código gerado por modelo, o que pede uma [[sandbox]].
- Mais difícil de revisar antes de rodar.
:::

Uma regra prática: use **JSON** quando as ferramentas são poucas e os passos simples, como no modo equipe do Atlas. Use **código** quando a tarefa é analítica e cheia de lógica, e você tem uma sandbox. O módulo 10 constrói um agente de código com segurança.

## Erros comuns

- **Plano longo demais.** Planos de 20 passos quase sempre têm passos inúteis. Limite o tamanho no esquema.
- **Passos dependentes marcados como independentes.** Se o passo 3 precisa do 1, e os dois rodam ao mesmo tempo, o 3 trabalha sem dados. Peça as dependências explicitamente.
- **Executar o plano às cegas.** O plano é texto gerado por modelo: pode ter ferramentas que não existem, ciclos ou ações perigosas. A próxima lição trata disso.

:::quiz
? Qual é a principal vantagem de um plano em JSON sobre um plano em texto livre?
- Ele é mais curto.
+ O seu código consegue ler e validar o plano com um esquema antes de executar.
- O modelo pensa melhor em JSON.
> Com campos fixos, você confere tipos, ferramentas permitidas e tamanho antes de qualquer passo rodar.

? Quando um plano em código é melhor que um plano em JSON?
+ Quando a tarefa precisa de laços, condições ou bibliotecas, e você tem uma sandbox para rodar o código.
- Sempre, porque código é mais moderno.
- Quando você quer controlar exatamente quais ferramentas o modelo usa.
> O código é mais expressivo, mas executar código gerado por modelo exige isolamento. Para planos simples, o JSON é mais fácil de controlar.

? Por que a classe `Plano` do Atlas tem `max_length=4`?
- Porque a API não aceita listas maiores.
+ Para impedir que um plano exagerado crie trabalhadores demais e estoure custo e tempo.
- Para o modelo responder mais rápido.
> Limites no esquema são uma proteção barata. Se o modelo devolver 30 subperguntas, a validação do Pydantic dentro de `parse` levanta `ValidationError` e nenhum trabalhador é criado.
:::

@@ licao executar-planos | Executando planos com segurança | 13 min

Um plano é saída de um modelo. Ele pode estar ótimo, mas também pode pedir uma ferramenta que não existe, repetir passos, criar dependências circulares ou incluir uma ação perigosa. Executar um plano sem conferir é como assinar um contrato sem ler. Esta lição mostra as camadas de proteção entre "o modelo planejou" e "o sistema executou".

## As camadas

:::flow
Plano | gerado pelo modelo
Validar | formato, ferramentas e dependências
Aprovar | humano confere ações com efeito
Executar | passo a passo, com limites e portões
Replanejar | se algo falha, com um teto de tentativas
:::

### 1. Validar o formato

A primeira barreira é a [[saída estruturada]]. Um campo faltando ou um tipo errado nem chegam ao seu código: a API só gera respostas nesse formato. Limites de tamanho (passos demais) são conferidos pelo Pydantic quando a resposta chega: `parse` levanta `ValidationError`, e o seu código decide se tenta de novo ou avisa. No Atlas, a classe `Plano` só aceita de 1 a 4 subperguntas.

### 2. Validar o conteúdo

O esquema confere o formato, não o sentido. Depois dele, confira com código:

- **Ferramentas permitidas.** Cada passo usa só ferramentas da lista. O `Literal` do esboço da lição anterior já garante isso.
- **Dependências válidas.** Cada `depende_de` aponta para um passo que existe e vem antes. Isso impede ciclos ("1 depende de 2, 2 depende de 1").
- **Argumentos válidos.** Quando o passo roda, o `RegistroDeFerramentas.executar` valida os argumentos com [[Pydantic]], como você viu no módulo 5.

### 3. Aprovar o que tem efeito

Se algum passo **muda** algo no mundo (salva arquivo, envia e-mail, altera o banco), mostre o plano a um humano antes. Ver o plano inteiro é muito mais fácil que aprovar ação por ação, sem saber o que vem depois. Muitos agentes de código usam esse "modo plano": primeiro propõem, a pessoa aprova, depois executam. É uma forma de [[humano no circuito]].

### 4. Limitar e checar entre os passos

- **Limites.** Número máximo de passos, tempo máximo e um [[orçamento]] em dólares. O Atlas aplica `max_passos` e `orcamento_usd` a cada agente.
- **Portões de qualidade.** Entre um passo e outro, o seu código confere o resultado antes de seguir. O exemplo 07 faz isso no encadeamento:

::arquivo exemplos/07_workflows.py:27-32

Se o rascunho passar de 200 palavras, o fluxo para ali, em vez de revisar um texto ruim.

:::atencao assert serve para exemplos
O Python ignora todos os `assert` quando roda com a opção `-O`. Em produção, troque por um `if` que levanta um erro claro ou tenta o passo de novo. A ideia do [[portão|portão de qualidade]] é a mesma.
:::

### 5. Replanejar com teto

Às vezes um passo falha: a consulta volta vazia, a ferramenta dá erro, o resultado contradiz o esperado. Em vez de desistir, você pode devolver o problema ao modelo e pedir um plano novo. Isso é [[replanejamento]]. Ele precisa de um limite, ou vira um loop caro sem fim.

## Um executor, em esboço

O código abaixo **não** faz parte do Atlas. É um esboço que junta as camadas, para você adaptar:

```python title="esboço: executar um plano com segurança"
def executar_plano(pergunta, criar_plano, executar_passo, max_replanos=2):
    observacoes = []
    for rodada in range(max_replanos + 1):
        plano = criar_plano(pergunta, observacoes)   # saída estruturada (camada 1)
        validar(plano)                               # ferramentas e dependências (camada 2)
        resultados, problema = {}, None
        for passo in em_ordem(plano.passos):         # respeita o depende_de
            r = executar_passo(passo, resultados)    # com limites e aprovação (camadas 3 e 4)
            if r.erro:
                problema = f"Passo {passo.id} falhou: {r.conteudo}"
                break
            resultados[passo.id] = r.conteudo
        if problema is None:
            return resultados
        observacoes.append(problema)                 # a pista para o próximo plano (camada 5)
    raise RuntimeError("Não consegui depois de replanejar. Peça ajuda a um humano.")
```

Repare em três detalhes:

1. **O erro vira pista.** O motivo da falha entra nas `observacoes`, e o próximo plano é criado sabendo o que deu errado.
2. **Há um teto.** Depois de `max_replanos`, o sistema para e chama um humano, em vez de insistir.
3. **Os resultados ficam guardados por passo.** Isso facilita depurar e, num sistema maior, retomar do ponto em que parou.

:::funcao def executar_plano(pergunta, criar_plano, executar_passo, max_replanos=2)
Para que serve: Cria um plano, valida, executa passo a passo e, se algo falha, pede um plano novo com a pista do erro, até um teto.
Recebe:
- `pergunta` (`str`).
- `criar_plano`: uma **função** que recebe `(pergunta, observacoes)` e devolve um plano com `.passos`. Por dentro, ela chamaria o modelo com saída estruturada.
- `executar_passo`: uma **função** que recebe `(passo, resultados)` e devolve algo com `.erro` e `.conteudo`, como o `Resultado` do módulo 5.
- `max_replanos` (`int`): quantos planos novos ele pode pedir depois do primeiro. `range(max_replanos + 1)` dá 3 rodadas com o padrão 2.
Devolve: um `dict` que liga o `id` de cada passo ao resultado dele.
Levanta: `RuntimeError` quando nem os replanejamentos resolvem.
Usa: `validar(plano)` e `em_ordem(passos)`, que o esboço deixa para você escrever. O exercício abaixo é o coração do `validar`.
Cuidado: passar funções como parâmetros deixa o executor fácil de testar. Nos testes, você entrega funções de mentira no lugar do modelo e das ferramentas.
:::

:::exercicio Valide um plano antes de executar
Escreva `problemas_do_plano(passos, permitidas)`:

- **Recebe** `passos`, uma lista de `dict` com `id`, `ferramenta` e `depende_de` (como no JSON da lição anterior), e `permitidas`, um `set` com os nomes das ferramentas que existem.
- **Devolve** uma lista de `str`, com um texto por problema. Lista vazia quer dizer plano válido.
- Confira três coisas: ferramenta fora de `permitidas`, `id` repetido e dependência que não aponta para um passo **anterior** na lista.

Para conferir:

```python
permitidas = {"consultar_vendas", "buscar_documentos", "calcular"}
bom = [
    {"id": 1, "ferramenta": "consultar_vendas", "depende_de": []},
    {"id": 2, "ferramenta": "buscar_documentos", "depende_de": []},
    {"id": 3, "ferramenta": "calcular", "depende_de": [1, 2]},
]
ciclo = [
    {"id": 1, "ferramenta": "calcular", "depende_de": [2]},
    {"id": 2, "ferramenta": "enviar_email", "depende_de": [1]},
]
print(problemas_do_plano(bom, permitidas))     # []
print(problemas_do_plano(ciclo, permitidas))   # dois problemas: a dependência do passo 1 e o enviar_email
```
??? Dica 1: passos anteriores
Percorra a lista guardando os `id` já vistos num `set`. Uma dependência só é válida se já estiver nesse conjunto. Acrescente o `id` do passo **depois** de conferir as dependências dele.
??? Dica 2: por que isso pega ciclos
Num ciclo, algum passo sempre depende de outro que vem **depois** dele na lista. Exigir "só depende de anteriores" já basta para barrar ciclos e passos que não existem.
??? Solução
```python
def problemas_do_plano(passos: list[dict], permitidas: set[str]) -> list[str]:
    problemas = []
    vistos: set[int] = set()
    for passo in passos:
        pid = passo["id"]
        if passo["ferramenta"] not in permitidas:
            problemas.append(f"Passo {pid}: a ferramenta '{passo['ferramenta']}' não existe")
        if pid in vistos:
            problemas.append(f"Passo {pid}: id repetido")
        for dep in passo.get("depende_de", []):   # .get com padrão: funciona mesmo sem a chave
            if dep not in vistos:
                problemas.append(f"Passo {pid}: depende do passo {dep}, que não vem antes")
        vistos.add(pid)
    return problemas
```
Bônus: num plano que passa nesta checagem, a própria ordem da lista já respeita as dependências. É o `em_ordem` mais simples possível.
:::

## E se o plano for código?

Planos em código pedem uma camada extra: **nunca** rode o código no mesmo processo do seu app. Rode numa [[sandbox]], um ambiente isolado e descartável, sem acesso a segredos, com tempo e memória limitados, e com só as funções que você liberou. O módulo 10 mostra como.

## Planos longos

Um plano de muitos passos pode levar minutos ou horas. Se o servidor reiniciar no meio, você não quer começar do zero nem repetir passos que já mandaram e-mails. Duas ideias ajudam:

- **Passos que podem ser repetidos sem efeito extra.** Uma consulta pode rodar duas vezes sem problema. Já "enviar e-mail" precisa de uma marca, para não enviar duas vezes.
- **Guardar o progresso.** Salve o resultado de cada passo. Ferramentas de [[execução durável]], que você verá no módulo 14, fazem isso por você.

## Erros comuns

- **Confiar no plano porque "parece certo".** Valide sempre, com código.
- **Replanejar sem limite.** Cada rodada custa um plano novo e os passos de novo.
- **Esconder as falhas.** Se o sistema replanejou três vezes, isso deve aparecer nos logs e no [[trace]]. Replanejamento frequente é um sinal de ferramenta ruim ou de prompt confuso.
- **Executar em paralelo passos que escrevem.** Duas ações com efeito ao mesmo tempo podem conflitar. Paralelize só leituras, como o Atlas faz.

:::quiz
? O plano veio com o passo 2 dependendo do 3, e o 3 dependendo do 2. Em qual camada isso deve ser barrado?
- Na execução: deixa rodar e vê o que acontece.
+ Na validação do conteúdo, que confere se as dependências apontam para passos anteriores.
- Na aprovação humana, porque só uma pessoa percebe ciclos.
> O esquema não pega ciclos, mas uma checagem simples em código pega. Barrar antes de executar evita travar o sistema ou gastar à toa.

? Por que o esboço guarda o motivo da falha em `observacoes`?
+ Para o próximo plano ser criado sabendo o que deu errado.
- Para mostrar a mensagem ao usuário no final.
- Para economizar tokens no replanejamento.
> Sem a pista, o modelo tende a gerar o mesmo plano e falhar do mesmo jeito. Com ela, pode escolher outro caminho.

? Um plano inclui `salvar_relatorio` e `enviar_email`. O que fazer antes de executar?
- Nada; o modelo já decidiu.
+ Mostrar o plano a um humano e pedir aprovação, porque os passos têm efeito no mundo.
- Rodar os dois em paralelo para ganhar tempo.
> Ações com efeito pedem um humano no circuito. Aprovar o plano inteiro de uma vez é mais fácil e mais seguro do que aprovar às cegas, passo a passo.
:::
