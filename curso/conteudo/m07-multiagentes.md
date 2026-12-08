---
id: m07
titulo: Multiagentes
curto: Multiagentes
linha: padroes
resumo: Quando vale a pena dividir o trabalho entre vários agentes, como o modo equipe do Atlas funciona, como agentes conversam entre si (inclusive pelo protocolo A2A) e quais armadilhas evitar.
objetivos:
- Decidir com critérios se uma tarefa pede um ou vários agentes
- Ler e explicar o orquestrador-trabalhadores do Atlas, linha por linha
- Comparar padrões de comunicação entre agentes e saber para que serve o A2A
- Reconhecer as falhas típicas de sistemas multiagente e avaliá-los contra um agente único
---

@@ licao quando-vale | Quando vários agentes valem a pena | 12 min

Sistemas [[multiagente]] chamam atenção: uma "equipe" de IAs, cada uma com uma função, conversando entre si. Às vezes eles funcionam muito bem. Muitas vezes só gastam mais e erram mais que um [[agente]] único bem feito. Esta lição mostra os números e os critérios para decidir.

## O que muda com vários agentes

Num sistema multiagente, um agente principal, o [[orquestrador]], divide o trabalho e entrega partes a [[subagentes]]. Cada subagente tem a própria [[janela de contexto]], limpa, e trabalha sozinho na sua parte. No fim, alguém junta os resultados.

:::flow
Pergunta ampla | "compare as lojas e sugira ações"
Orquestrador | divide em partes independentes
Subagentes | cada um pesquisa uma parte, em paralelo
Síntese | junta tudo numa resposta
:::

:::analogia
Pense numa reportagem grande. Um editor divide a pauta: um repórter cobre a economia, outro a política, outro entrevista especialistas. Cada um trabalha com o seu bloco de anotações e entrega um texto curto. O editor junta tudo. Funciona porque as partes são independentes. Agora imagine cinco pessoas escrevendo o **mesmo** parágrafo ao mesmo tempo, sem conversar: vira bagunça.
:::

## O que os números dizem

O relato mais detalhado de um sistema multiagente em produção é o do recurso de pesquisa do Claude.

:::fonte Anthropic, "How we built our multi-agent research system" (jun/2025)
- Um sistema com Claude Opus 4 como orquestrador e subagentes Claude Sonnet 4 superou o Claude Opus 4 sozinho em **90,2%** na avaliação interna de pesquisa da empresa.
- Na avaliação BrowseComp (um teste de perguntas difíceis que exigem muita navegação na web), só a quantidade de tokens usados explicou cerca de **80%** da variação de desempenho.
- Agentes usam cerca de **4 vezes** mais tokens que uma conversa comum. Sistemas multiagente, cerca de **15 vezes**.

[Leia o artigo](https://www.anthropic.com/engineering/multi-agent-research-system).
:::

Juntando os números, a lição fica clara. Vários agentes funcionam, em boa parte, porque **gastam mais tokens**: cada subagente lê, busca e pensa em paralelo, na própria janela. Isso melhora o resultado, mas multiplica a conta. Só compensa quando a tarefa vale esse preço.

## Ler em paralelo funciona, escrever em paralelo não

O mesmo artigo diz que o padrão brilha em consultas **em largura**: muitas direções independentes ao mesmo tempo, como "quais são os concorrentes de cada loja e o que eles oferecem?". E avisa que tarefas em que todos os agentes precisam do mesmo contexto, ou com muitas dependências entre eles, não combinam com o padrão. A maioria das tarefas de programação, por exemplo, tem menos partes realmente paralelizáveis do que uma pesquisa.

:::fonte Cognition, "Don't Build Multi-Agents" (jun/2025)
A empresa por trás do agente de código Devin defende o oposto para tarefas de construção. O exemplo do texto: um subagente faz o fundo de um jogo no estilo de um jogo famoso e outro faz um personagem num estilo diferente. Cada um tomou decisões sensatas, mas incompatíveis. Os dois princípios do artigo: **compartilhe o contexto**, de preferência o histórico completo, e lembre que **ações carregam decisões implícitas**. Decisões conflitantes geram resultados ruins. [Leia o artigo](https://cognition.ai/blog/dont-build-multi-agents).
:::

Os dois textos não se contradizem. Quando o trabalho é **ler e coletar** informação, as partes são independentes e o paralelismo ajuda. Quando o trabalho é **escrever ou construir** algo coerente, cada decisão afeta as outras, e um agente só com todo o contexto erra menos.

## Um checklist de decisão

| Pergunta | Se a resposta for "sim"... |
|---|---|
| A tarefa se divide em partes que não precisam conversar? | ponto para multiagente |
| Cada parte exige muita leitura ou busca? | ponto para multiagente |
| O resultado vale pagar várias vezes mais tokens? | ponto para multiagente |
| As partes precisam tomar decisões juntas, como estilo e nomes? | ponto para um agente só |
| O resultado final é um texto ou código único e coerente? | ponto para um agente só |
| Latência e custo baixos são essenciais? | ponto para um agente só |

## Ajuste o esforço ao tamanho da pergunta

Mesmo quando o padrão serve, nem toda pergunta merece uma equipe. A Anthropic conta que as primeiras versões do sistema de pesquisa criavam dezenas de subagentes para perguntas simples. A solução foi escrever no prompt do orquestrador regras de esforço:

:::fonte Anthropic, "How we built our multi-agent research system" (jun/2025)
Busca de um fato simples: 1 agente com 3 a 10 chamadas de ferramentas. Comparações diretas: 2 a 4 subagentes, com 10 a 15 chamadas cada. Pesquisas complexas: mais de 10 subagentes, com responsabilidades bem divididas.
:::

O Atlas segue a mesma ideia num tamanho menor: o planejador devolve **1** subpergunta se a pergunta for simples e no máximo **4**.

:::quiz
? Segundo a Anthropic, quantas vezes mais tokens um sistema multiagente usa em relação a uma conversa comum?
- Cerca de 2 vezes.
- Cerca de 4 vezes.
+ Cerca de 15 vezes.
> Agentes usam cerca de 4 vezes mais que uma conversa e sistemas multiagente cerca de 15 vezes. Por isso o padrão só compensa em tarefas de alto valor.

? Qual destas tarefas combina melhor com vários agentes em paralelo?
+ Levantar, para cada uma das três lojas, as avaliações de clientes, os concorrentes próximos e as vendas do trimestre.
- Escrever um único relatório executivo com tom e estrutura coerentes.
- Refatorar um módulo de código em que cada função depende das outras.
> Coletar informação em frentes independentes é leitura em largura, o caso ideal. Escrever um texto ou mexer em código acoplado exige decisões compartilhadas.

? Qual é o argumento central do texto "Don't Build Multi-Agents"?
- Agentes nunca devem usar ferramentas.
+ Agentes que trabalham sem compartilhar contexto tomam decisões implícitas que entram em conflito.
- Sistemas multiagente são sempre mais baratos.
> Cada ação carrega escolhas, como estilo e formato. Sem ver o que os outros decidiram, os subagentes produzem peças que não se encaixam.
:::

@@ licao orquestrador-atlas | Orquestrador-trabalhadores no Atlas | 15 min

O modo equipe do Atlas é um [[orquestrador-trabalhadores]] completo em pouco mais de 70 linhas. Ele junta tudo o que você viu: [[saída estruturada]] para o plano, o [[loop do agente]] em cada trabalhador, [[paralelização]] com linhas de execução e uma síntese final. Vale ler devagar.

## O desenho

:::flow
Pergunta | "compare as lojas e sugira ações"
Planejador | modelo principal divide em até 4 subperguntas
Trabalhadores | um agente por subpergunta, com modelo rápido, em paralelo
Sintetizador | modelo principal escreve a resposta final
:::

Para rodar:

```bash
uv run atlas --equipe "compare as três lojas em março de 2026 e sugira ações para a que ficou mais longe da meta"
```

O terminal mostra primeiro as subperguntas criadas e depois a resposta final.

## O código

::arquivo src/atlas/equipe.py#pesquisar_em_equipe

As bibliotecas são velhas conhecidas do módulo 5: `ThreadPoolExecutor`, de `concurrent.futures`, roda os trabalhadores em linhas de execução paralelas, e `@dataclass`, de `dataclasses`, cria a classe `ResultadoEquipe` sem escrever o `__init__`. O resumo das duas está em [Bibliotecas do curso](#ap-l04).

:::funcao def pesquisar_em_equipe(cliente: Cliente, registro: RegistroDeFerramentas, settings: Settings, pergunta: str, tracer: Tracer | None = None) -> ResultadoEquipe
Para que serve: Roda o modo equipe inteiro: planeja, executa os trabalhadores em paralelo e sintetiza.
Recebe:
- `cliente`: quem fala com o modelo. Precisa de `parse` (para o plano) e `create` (para o resto).
- `registro`: as ferramentas que **todos** os trabalhadores recebem (`RegistroDeFerramentas`, do módulo 5).
- `settings`: daqui saem `settings.modelo` (planejador e sintetizador) e `settings.modelo_rapido` (trabalhadores).
- `pergunta` (`str`): a pergunta ampla do usuário.
- `tracer` (opcional): registra os spans `planejador` e `sintetizador`.
Devolve: um `ResultadoEquipe` (ficha abaixo).
Usa: `cliente.parse(..., output_format=Plano)`, `Agente(...).executar(...)` em cada trabalhador e `anotar_uso(span, modelo, resposta)`, que devolve o custo da chamada.
Efeitos: duas chamadas ao modelo principal, mais todas as chamadas de cada trabalhador.
Cuidado: com 4 subperguntas, são 4 agentes completos rodando ao mesmo tempo, cada um com até `max_passos` voltas e o próprio orçamento.
:::

:::funcao def trabalhar(subpergunta: str) -> ResultadoAgente
Para que serve: O serviço de um trabalhador: cria um agente novo, com o modelo rápido e um `Tracer` só dele, e responde uma subpergunta.
Recebe: `subpergunta` (`str`).
Devolve: o `ResultadoAgente` do loop do módulo 5, com `resposta`, `custo_usd`, `passos` e o histórico.
Onde aparece: é definida **dentro** de `pesquisar_em_equipe`. Por isso enxerga `cliente`, `registro`, `settings` e `tracer` sem recebê-los como parâmetros. Uma função assim, que usa variáveis da função de fora, se chama *closure*.
:::

:::funcao class ResultadoEquipe(resposta: str, subperguntas: list[str], parciais: list[ResultadoAgente], custo_usd: float)
Para que serve: Guarda tudo o que o modo equipe produziu, para mostrar ao usuário e investigar depois.
Campos:
- `resposta` (`str`): o texto final do sintetizador.
- `subperguntas` (`list[str]`): o plano.
- `parciais` (`list[ResultadoAgente]`): o resultado de cada trabalhador, **na mesma ordem** das subperguntas.
- `custo_usd` (`float`): planejador + sintetizador + todos os trabalhadores, arredondado em 6 casas.
:::

:::conceito O Python de pesquisar_em_equipe
- **`pool.map(trabalhar, plano.subperguntas)`** chama `trabalhar` com cada subpergunta, ao mesmo tempo, e devolve os resultados na ordem do plano. `max_workers=len(plano.subperguntas)` cria uma linha de execução por subpergunta.
- **`zip(plano.subperguntas, parciais)`** junta cada subpergunta ao resultado dela, em pares.
- **`"\n\n".join(f"..." for sp, r in zip(...))`** monta um texto por par e cola todos com uma linha em branco entre eles. O `for` dentro dos parênteses é uma expressão geradora: uma lista feita na hora, sem colchetes.
- **`sum(r.custo_usd for r in parciais)`** soma o custo de todos os trabalhadores do mesmo jeito.

Mais em [Python que aparece no curso](#ap-l05).
:::

## Passo a passo

:::steps
--- Planejar
O planejador usa o modelo principal (`settings.modelo`), o prompt `planejador.md` e a classe `Plano` como formato de saída. Você viu os dois no módulo 6. O resultado é uma lista de 1 a 4 subperguntas **independentes** e **autossuficientes**, ou seja, cada uma traz o contexto de que precisa.
--- Criar um trabalhador por subpergunta
A função interna `trabalhar` cria um `Agente` novo para cada subpergunta. É o mesmo agente do módulo 5, com as mesmas ferramentas, limites e [[orçamento]]. Duas diferenças: usa o `modelo_rapido`, mais barato, e começa com o histórico **vazio**. A frase "Responda de forma objetiva, citando as fontes" é acrescentada para o resultado sair curto e verificável.
--- Rodar em paralelo
O `ThreadPoolExecutor` roda todos os trabalhadores ao mesmo tempo, um por subpergunta. Como cada um passa a maior parte do tempo esperando a API, rodar em paralelo reduz muito o tempo total. Um trabalhador não enxerga os outros.
--- Embrulhar os achados
Cada resposta vira um bloco `<achado subpergunta="...">`. As [[tags XML]] ajudam o sintetizador a saber de onde veio cada informação e qual pergunta ela responde.

O valor do atributo passa por `quoteattr`, da biblioteca `xml.sax.saxutils`, que vem com o Python. `quoteattr(texto)` recebe o texto e devolve esse texto **já entre aspas**, escolhendo as aspas certas e escapando o que for preciso. Sem isso, uma subpergunta como "Qual o café d'Aurora?" fecharia o atributo no apóstrofo e deixaria a tag quebrada. Por exemplo, `quoteattr("café d'Aurora")` devolve `"café d'Aurora"`, com aspas duplas por fora.
--- Sintetizar
O modelo principal recebe a pergunta original e os achados, com o prompt de sistema do Atlas, e escreve a resposta final "coerente e sem repetir", mantendo as fontes.
--- Devolver tudo
O `ResultadoEquipe` traz a resposta, as subperguntas e os resultados parciais de cada trabalhador. Os parciais permitem investigar depois qual trabalhador trouxe o quê.
:::

## As decisões que fazem funcionar

### Modelo forte nas pontas, modelo rápido no meio

Planejar e sintetizar exigem julgamento: dividir bem a pergunta e escrever uma resposta coerente. Por isso usam o modelo principal. Pesquisar uma subpergunta bem definida é mais simples, e o modelo rápido dá conta por uma fração do preço. É o mesmo arranjo do sistema de pesquisa da Anthropic: um modelo maior orquestra e modelos menores trabalham.

### Contexto limpo por trabalhador

Cada trabalhador começa do zero. Isso é uma vantagem: a janela de contexto dele não se enche com os documentos que os outros leram. Também é um risco: ele só sabe o que está na subpergunta. Por isso o prompt do planejador insiste em subperguntas autossuficientes.

:::cols
**Subpergunta ruim**

```texto
E a segunda loja?
```

O trabalhador não sabe qual é a primeira, nem o período, nem o que comparar.
|||
**Subpergunta boa**

```texto
Qual foi o faturamento da loja Centro do
Café Aurora em março de 2026, e qual era a
meta mensal dessa loja?
```

Traz loja, empresa, período e o que medir.
:::

### Achados curtos e com fonte

O sintetizador não recebe os documentos que os trabalhadores leram, só as respostas deles. Isso mantém a síntese pequena e barata. O preço é que um erro de um trabalhador passa adiante sem ser percebido. Pedir fontes em cada achado deixa a resposta final verificável.

## O que o modo equipe não faz

Conhecer os limites é parte do desenho:

- **Não há conversa entre trabalhadores.** Se dois descobrirem coisas conflitantes, quem resolve é o sintetizador, e só se perceber.
- **Não há replanejamento.** Se uma subpergunta voltar sem resposta, o sistema não cria outra. Você pode acrescentar isso com o executor da última lição do módulo 6.
- **Todos os trabalhadores têm todas as ferramentas.** Um trabalhador de vendas não precisa de `buscar_documentos`. Dar a cada um só as ferramentas da sua parte reduz erros e tokens.

:::pratica
Rode a mesma pergunta com e sem `--equipe` e compare a qualidade da resposta e o tempo total. No macOS e no Linux, basta pôr `time` antes do comando. Repita com uma pergunta simples, como "qual o preço do cappuccino?", e veja se o planejador criou só uma subpergunta. Para comparar o custo, conte **todas** as chamadas: planejador, trabalhadores e sintetizador. O modo `--equipe` já faz essa soma e imprime o total no fim. Cada trabalhador grava os próprios [[traces]], com um `Tracer` só dele: em paralelo, um não pode bagunçar o registro do outro.
:::

:::exercicio O orquestrador em miniatura
Escreva `orquestrar(pergunta, planejar, trabalhar, sintetizar)`, o esqueleto de `pesquisar_em_equipe` sem o modelo:

- **Recebe** a `pergunta` (`str`) e três funções: `planejar(pergunta)` devolve uma `list[str]` de subperguntas; `trabalhar(subpergunta)` devolve um `str`; `sintetizar(pergunta, achados)` devolve um `str`.
- **Devolve** o texto da síntese (`str`).
- Os trabalhadores rodam em paralelo. `achados` é um texto só, com um bloco `<achado subpergunta="...">` por subpergunta, na ordem do plano. Use `quoteattr` para o atributo não quebrar com apóstrofos.

Para conferir, com funções de mentira:

```python
planejar = lambda p: ["vendas da Centro?", "meta da Centro?"]
trabalhar = lambda sp: f"resposta para {sp}"
sintetizar = lambda p, achados: f"{p} -> {achados.count('<achado')} achados"
print(orquestrar("A Centro bateu a meta?", planejar, trabalhar, sintetizar))
# A Centro bateu a meta? -> 2 achados
```
??? Dica
São três partes: chame `planejar`; rode `pool.map(trabalhar, subperguntas)` dentro de um `with ThreadPoolExecutor(...) as pool:`; junte os pares de `zip(subperguntas, respostas)` com `"\n\n".join(...)` e passe para `sintetizar`.
??? Solução
```python
from concurrent.futures import ThreadPoolExecutor
from xml.sax.saxutils import quoteattr

def orquestrar(pergunta, planejar, trabalhar, sintetizar) -> str:
    subperguntas = planejar(pergunta)
    with ThreadPoolExecutor(max_workers=len(subperguntas)) as pool:
        respostas = list(pool.map(trabalhar, subperguntas))
    achados = "\n\n".join(
        f"<achado subpergunta={quoteattr(sp)}>\n{r}\n</achado>" for sp, r in zip(subperguntas, respostas)
    )
    return sintetizar(pergunta, achados)
```
No Atlas, `planejar` é uma chamada com `output_format=Plano`, `trabalhar` é um `Agente` com o modelo rápido e `sintetizar` é uma chamada ao modelo principal. O formato do fluxo é o mesmo.
:::

:::pratica Sem gastar tokens
No [Caderno 5 do laboratório](#lab-l06), você roda o `pesquisar_em_equipe` de verdade com um cliente falso, que responde sem chamar a API. Dá para ver as subperguntas, o achado de cada trabalhador e o custo somado, tudo na tela.
:::

:::quiz
? Por que os trabalhadores usam o `modelo_rapido` e o planejador usa o modelo principal?
+ Planejar e sintetizar exigem mais julgamento. Pesquisar uma subpergunta bem definida é mais simples e sai mais barato num modelo menor.
- Porque o modelo rápido não aceita saída estruturada.
- Porque a API não permite usar o mesmo modelo em paralelo.
> Gastar o modelo caro onde o julgamento importa e o barato no trabalho repetitivo é o arranjo clássico do orquestrador-trabalhadores.

? Por que o prompt do planejador pede subperguntas "autossuficientes"?
- Para gastar menos tokens no planejamento.
+ Porque cada trabalhador começa com o contexto vazio e só sabe o que está escrito na subpergunta.
- Porque o modelo rápido não entende perguntas longas.
> O contexto limpo é uma vantagem e um risco. Se a subpergunta depende de algo que só o orquestrador sabe, o trabalhador responde a pergunta errada.

? Dois trabalhadores trazem números diferentes para o faturamento da mesma loja. O que o modo equipe atual faz?
- Pede automaticamente que os dois conversem e cheguem a um acordo.
- Cria uma nova subpergunta para desempatar.
+ Passa os dois achados ao sintetizador, que só resolve o conflito se perceber.
> Não há comunicação entre trabalhadores nem replanejamento. Conflitos assim são uma das armadilhas da última lição deste módulo.
:::

@@ licao comunicacao-a2a | Padrões de comunicação e A2A | 13 min

Num sistema com vários agentes, a pergunta central é: **quem fala com quem, e o que cada um sabe?** O desenho da comunicação decide se a equipe trabalha bem ou vira um telefone sem fio. Nesta lição você vai ver os padrões mais comuns e o [[A2A]], o protocolo aberto para agentes de sistemas diferentes conversarem.

## Os padrões

### Linear

Cada agente faz uma etapa e passa o resultado ao próximo, como numa linha de montagem: um pesquisa, outro escreve, outro revisa. É o [[encadeamento de prompts]] com agentes no lugar de chamadas simples.

### Hierárquico

Um orquestrador distribui o trabalho e recebe os resultados. Os trabalhadores não falam entre si. É o modo equipe do Atlas. Numa versão mais profunda, um trabalhador pode ter seus próprios subagentes, como num organograma com vários níveis.

### Handoff

No [[handoff]], um agente passa a conversa inteira para outro, que assume dali em diante. Um agente de triagem atende o cliente, percebe que o assunto é reembolso e passa a vez para o agente de reembolso. Diferente do hierárquico, quem passou a vez não espera o resultado de volta.

### Quadro-negro

No [[quadro-negro]], os agentes não conversam direto. Cada um lê e escreve num espaço compartilhado, como um arquivo de progresso, uma tabela ou uma lista de tarefas. Um agente anota "faturamento da Centro: feito", e outro vê e pega a próxima tarefa livre.

### Todos com todos

Qualquer agente pode mandar mensagem para qualquer outro. É flexível, mas imprevisível: as conversas se multiplicam, os custos sobem e fica difícil saber quem decidiu o quê. Raramente vale a pena em produção.

:::fonte Andrew Ng, curso "Agentic AI", módulo de multiagentes (DeepLearning.AI, 2025)
O curso apresenta os padrões linear, hierárquico, hierárquico profundo e todos com todos. Ele recomenda começar pelos mais simples e controláveis, e avisa que o "todos com todos" é o menos previsível e o menos usado na prática.
:::

## Comparando

| Padrão | Previsível? | Bom para | Cuidado com |
|---|---|---|---|
| Linear | Muito | Etapas fixas | Erro no início contamina o resto |
| Hierárquico | Sim | Pesquisa em largura | Orquestrador vira gargalo |
| Handoff | Sim | Atendimento com especialistas | Contexto perdido na troca |
| Quadro-negro | Médio | Tarefas longas, vários turnos | Dois agentes pegando a mesma tarefa |
| Todos com todos | Pouco | Experimentos | Custo e confusão |

## O que passar de um agente para outro

Escolher o padrão é metade do trabalho. A outra metade é decidir **o que vai na mensagem**. Três regras práticas:

1. **Mensagens estruturadas.** Use [[JSON]] com campos fixos, validados com [[Pydantic]], em vez de texto livre. Quem recebe sabe exatamente onde está cada coisa.
2. **Tarefas completas.** Uma boa delegação diz o objetivo, o formato da resposta, as ferramentas e fontes sugeridas e os limites da tarefa (o que **não** fazer).
3. **Contexto suficiente.** Na dúvida, mande mais contexto, não menos. Lembre a lição anterior: o trabalhador só sabe o que você escreveu para ele.

:::fonte Anthropic, "How we built our multi-agent research system" (jun/2025)
O artigo lista o que cada subagente precisa receber do orquestrador: um objetivo, um formato de saída, orientação sobre ferramentas e fontes, e limites claros da tarefa. Sem isso, subagentes repetiam o trabalho uns dos outros ou deixavam lacunas.
:::

:::exercicio Uma delegação completa
Transforme as regras acima em código, com o `BaseModel` e o `Field` do Pydantic (resumo em [Bibliotecas do curso](#ap-l04)). Escreva:

- A classe Pydantic `Delegacao`, com `objetivo` (`str`), `formato_resposta` (`str`), `fontes` (lista de `str`, vazia se não vier) e `limites` (lista de `str`, vazia se não vier).
- A função `para_texto(d)`, que **recebe** uma `Delegacao` e **devolve** a mensagem (`str`) que o trabalhador vai ler, com uma tag XML por item. Lista vazia vira um texto padrão, como "à sua escolha" ou "nenhum".

Para conferir:

```python
d = Delegacao(
    objetivo="Faturamento da loja Centro em março de 2026",
    formato_resposta="Um valor em reais e a fonte entre colchetes",
    fontes=["consultar_vendas"],
    limites=["Não compare com outras lojas"],
)
print(para_texto(d))
# <objetivo>Faturamento da loja Centro em março de 2026</objetivo>
# <formato>Um valor em reais e a fonte entre colchetes</formato>
# <fontes>consultar_vendas</fontes>
# <limites>Não compare com outras lojas</limites>

Delegacao(objetivo="x")   # ValidationError: falta formato_resposta
```
??? Dica
Para a lista vazia, use `Field(default_factory=list)`, como no `Passo` do módulo 6. Para juntar a lista num texto, `", ".join(d.fontes)`; e `texto or "nenhum"` troca o texto vazio pelo padrão.
??? Solução
```python
from pydantic import BaseModel, Field

class Delegacao(BaseModel):
    objetivo: str
    formato_resposta: str
    fontes: list[str] = Field(default_factory=list)
    limites: list[str] = Field(default_factory=list)

def para_texto(d: Delegacao) -> str:
    return (
        f"<objetivo>{d.objetivo}</objetivo>\n"
        f"<formato>{d.formato_resposta}</formato>\n"
        f"<fontes>{', '.join(d.fontes) or 'à sua escolha'}</fontes>\n"
        f"<limites>{'; '.join(d.limites) or 'nenhum'}</limites>"
    )
```
Com o modelo, a classe pode ir no `output_format` do orquestrador: ele devolveria uma lista de `Delegacao` em vez de subperguntas soltas, como as do `Plano` do Atlas.
:::

## A2A: agentes de sistemas diferentes

Tudo até aqui acontece dentro de um mesmo programa. Mas e se o Atlas precisar pedir algo a um agente de outra empresa, como o agente de estoque de um fornecedor? Os dois foram feitos por equipes diferentes, talvez em linguagens e frameworks diferentes. O A2A (*Agent2Agent*) define como eles se encontram e conversam.

:::fonte Protocolo A2A (2025–2026)
O A2A foi lançado pelo Google em abril de 2025 e doado à Linux Foundation em junho do mesmo ano. Hoje está na versão 1.0. Especificação em [a2a-protocol.org](https://a2a-protocol.org).
:::

As peças principais:

- **[[Agent card]].** Um documento JSON publicado num endereço conhecido do servidor, em `/.well-known/agent-card.json`, que apresenta o agente: o que faz, que habilidades tem, onde recebe pedidos e como autenticar.
- **Tarefa.** A unidade de trabalho. Ela passa por estados como enviada, em andamento, precisando de informação, concluída ou com falha. Isso permite trabalhos longos, que levam horas.
- **Mensagens e artefatos.** Os agentes trocam mensagens durante a tarefa, e o resultado final vem como artefatos: textos, arquivos ou dados.

Um agent card para o Atlas poderia ser assim:

```json title="agent card do Atlas (exemplo simplificado)"
{
  "name": "Atlas — pesquisa do Café Aurora",
  "description": "Responde perguntas sobre vendas, cardápio e políticas do Café Aurora, citando as fontes.",
  "version": "1.0.0",
  "supportedInterfaces": [
    {"url": "https://atlas.exemplo.com/a2a", "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}
  ],
  "capabilities": {"streaming": true},
  "defaultInputModes": ["text/plain"],
  "defaultOutputModes": ["text/plain"],
  "skills": [
    {
      "id": "analise-vendas",
      "name": "Análise de vendas",
      "description": "Faturamento, rankings e comparações entre lojas e meses.",
      "tags": ["vendas", "relatórios"]
    }
  ]
}
```

O campo `supportedInterfaces` diz **onde** e **como** falar com o agente: o endereço e o formato das mensagens (JSON-RPC, gRPC ou HTTP com JSON). Um mesmo agente pode oferecer mais de um. Os outros campos obrigatórios da versão 1.0 aparecem no exemplo: nome, descrição, versão, capacidades, formatos de entrada e de saída e habilidades. Os detalhes de cada campo estão na especificação. Na prática, você usa um SDK do A2A, que monta o card e o servidor para você.

## MCP ou A2A?

Os dois protocolos se completam:

:::cols
**[[MCP]]: agente ↔ ferramentas**

O agente usa uma ferramenta ou lê dados. A ferramenta não tem objetivo próprio: executa e devolve. Exemplo: o Claude Code usando `consultar_vendas` do Atlas.
|||
**A2A: agente ↔ agente**

Um agente delega uma tarefa a outro agente, que tem raciocínio, ferramentas e decisões próprias, e pode levar horas. Exemplo: o Atlas pedindo ao agente do fornecedor uma previsão de entrega.
:::

:::atencao Agente externo é contexto não confiável
Tudo o que outro agente devolve é texto de fora, como uma página da web. Trate como [[contexto não confiável]]: valide, não execute instruções que vierem nele e dê ao agente externo só o mínimo de dados de que ele precisa.
:::

:::quiz
? Um agente de triagem identifica que o cliente quer reembolso e passa a conversa inteira para o agente de reembolso, que continua dali. Que padrão é esse?
- Hierárquico.
+ Handoff.
- Quadro-negro.
> No handoff, quem recebe assume a conversa. No hierárquico, o orquestrador espera o resultado de volta e continua no comando.

? Para que serve o agent card no A2A?
+ Para um agente se apresentar a outros: o que faz, que habilidades tem, onde recebe pedidos e como autenticar.
- Para guardar o histórico de conversas do agente.
- Para listar as ferramentas MCP disponíveis no computador.
> O agent card é o "cartão de visitas" lido por outros agentes antes de delegar uma tarefa.

? Qual é a diferença principal entre MCP e A2A?
- O MCP é só para modelos da Anthropic e o A2A só para modelos do Google.
+ O MCP conecta um agente a ferramentas e dados. O A2A conecta um agente a outro agente, com raciocínio e tarefas próprias.
- Não há diferença; são versões do mesmo protocolo.
> Os dois são abertos e se completam. Uma ferramenta executa e devolve. Um agente recebe uma tarefa e decide como cumpri-la.
:::

@@ licao armadilhas | Armadilhas e como avaliar | 14 min

Um agente único já é difícil de depurar. Com vários agentes, cada erro pode nascer num lugar e aparecer em outro. Esta lição reúne as falhas mais comuns, as defesas para cada uma e o teste que nenhum sistema multiagente pode pular: compará-lo com um agente só.

## Onde os sistemas multiagente falham

Um estudo de 2025 analisou execuções de vários frameworks multiagente e organizou as falhas que encontrou.

:::fonte Cemri et al., "Why Do Multi-Agent LLM Systems Fail?" (2025)
O estudo propõe a taxonomia MAST, com 14 modos de falha em 3 grupos: problemas de **especificação e desenho do sistema**, **desalinhamento entre agentes** e falhas de **verificação da tarefa**. Entre os exemplos estão ignorar a especificação da tarefa, repetir passos, perder o histórico da conversa, não pedir esclarecimento, esconder informação de outro agente, encerrar cedo demais e não verificar o resultado. [Leia o artigo](https://arxiv.org/abs/2503.13657).
:::

A boa notícia: a maior parte dessas falhas vem do **desenho** do sistema, e não de o modelo ser fraco. Ou seja, dá para corrigir.

## As armadilhas, uma a uma

### Perda de contexto

O orquestrador sabe que a pergunta é sobre março de 2026, mas a subpergunta diz só "faturamento da loja Centro". O trabalhador soma o ano inteiro. **Defesa:** subperguntas autossuficientes, com período, entidades e objetivo explícitos. Revise as subperguntas criadas nos [[traces]].

### Resultados conflitantes

Um trabalhador considera "faturamento" com desconto e outro sem. Cada resposta está certa, mas juntas não fecham. **Defesa:** defina os termos no prompt do orquestrador ("faturamento = soma da coluna total") e peça ao sintetizador que aponte divergências em vez de escolher uma em silêncio.

### Trabalho duplicado

Dois trabalhadores pesquisam a mesma coisa com palavras diferentes e outra parte fica sem ninguém. **Defesa:** peça ao planejador subtarefas que não se sobreponham, com limites claros, e confira a lista antes de executar.

### Custo que explode

Um planejador entusiasmado cria muitos trabalhadores, cada um faz muitas chamadas e o custo multiplica. **Defesa:** limite o número de subtarefas no esquema (o `max_length=4` do Atlas), use um [[orçamento]] por trabalhador, regras de esforço no prompt do orquestrador e o modelo mais barato que resolve.

### Erros que se espalham

Um trabalhador inventa um número, o sintetizador confia e o relatório final sai errado, com cara de certo. **Defesa:** exija fontes em cada achado e, para resultados importantes, acrescente uma etapa de verificação, como um [[LLM-juiz]] ou checagens em código.

### Depuração difícil

O mesmo pedido gera planos diferentes a cada execução, porque os modelos não são determinísticos. Sem registro, você não consegue reproduzir o erro. **Defesa:** registre tudo num [[trace]] com hierarquia: o plano, cada trabalhador como um [[span]] filho, cada chamada de ferramenta dentro dele. O módulo 12 mostra como.

## Como avaliar um sistema multiagente

### 1. Compare com um agente só

Esta é a pergunta mais importante, e a mais esquecida. Rode o **mesmo** conjunto de perguntas com o agente único e com a equipe. Compare qualidade, tempo e custo. Se a equipe não for claramente melhor nas perguntas que importam, fique com o agente único: ele é mais barato e mais fácil de manter.

### 2. Comece pequeno

Você não precisa de centenas de casos para começar. Algumas dezenas de perguntas reais já mostram as diferenças grandes.

:::fonte Anthropic, "How we built our multi-agent research system" (jun/2025)
A equipe conta que começou a avaliar com cerca de 20 perguntas que representavam o uso real. No início, cada mudança de prompt tinha efeitos grandes, fáceis de ver com poucos casos.
:::

### 3. Avalie o resultado e o caminho

- **O resultado final.** Está correto? Cita fontes? As fontes dizem o que a resposta afirma? Está completo? Uma [[rubrica]] com critérios assim, aplicada por um LLM-juiz, funciona bem para respostas abertas.
- **A [[trajetória]].** O plano fazia sentido? Houve trabalho duplicado? Quantas chamadas de ferramenta foram feitas? Um sistema que acerta gastando 10 vezes mais também é um problema.

### 4. Leia as execuções

Números escondem histórias. Leia algumas execuções completas, do plano à síntese, procurando os padrões desta lição. O módulo 11 transforma essa leitura num método, a [[análise de erros]].

## Um checklist antes de colocar em produção

| Item | Pergunta |
|---|---|
| Necessidade | A equipe vence o agente único na sua avaliação? |
| Delegação | Cada subtarefa tem objetivo, formato, ferramentas e limites? |
| Limites | Há teto de subtarefas, de passos e de custo? |
| Conflitos | O sintetizador aponta divergências em vez de escondê-las? |
| Verificação | Os achados trazem fontes, e algo confere o resultado final? |
| Observabilidade | Dá para ver no trace o plano, cada trabalhador e cada ferramenta? |

:::quiz
? Qual é o teste mais importante antes de adotar um sistema multiagente?
- Verificar se ele usa o modelo mais recente.
+ Comparar, no mesmo conjunto de perguntas, a equipe com um agente único, em qualidade, tempo e custo.
- Contar quantos agentes ele tem.
> Vários agentes custam bem mais. Só vale a pena se o ganho aparecer na sua avaliação, nas perguntas que importam para você.

? Um trabalhador somou o ano inteiro porque a subpergunta não dizia o período. Que falha é essa e qual a defesa?
+ Perda de contexto. A defesa é escrever subperguntas autossuficientes, com período, entidades e objetivo.
- Custo que explode. A defesa é usar um modelo mais barato.
- Resultado conflitante. A defesa é aumentar o limite de passos.
> O trabalhador começa com o contexto vazio. Tudo o que ele precisa saber tem de estar na tarefa que recebe.

? Segundo o estudo MAST, de onde vem grande parte das falhas de sistemas multiagente?
- Da falta de GPUs.
+ Do desenho do sistema: especificação, coordenação entre agentes e verificação.
- Exclusivamente de modelos pequenos demais.
> As três categorias da taxonomia são especificação e desenho, desalinhamento entre agentes e verificação. Quase todas se corrigem com melhores prompts, estruturas e checagens.
:::
