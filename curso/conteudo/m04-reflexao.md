---
id: m04
titulo: Reflexão
curto: Reflexão
linha: padroes
resumo: O primeiro padrão agêntico. Você gera um rascunho, critica com critérios claros e revisa. Vai ver quando a reflexão compensa, por que o feedback externo vale mais que a autocrítica e como o Atlas revisa os próprios relatórios.
objetivos:
- Explicar o ciclo rascunho → crítica → revisão e quando ele compensa
- Diferenciar autocrítica de feedback externo (execução, testes, validadores)
- Escrever rubricas binárias para um crítico
- Implementar e testar o workflow avaliador-otimizador do Atlas sem gastar tokens
---

@@ licao por-que-refletir | Por que refletir | 12 min

Lembra da comparação de Andrew Ng no módulo 2? Uma resposta em uma única chamada é uma redação escrita sem a tecla de apagar. A [[reflexão]] devolve essa tecla ao modelo: ele lê a versão inteira, encontra problemas e escreve uma versão melhor. É o padrão agêntico mais simples de implementar, e um dos que mais trazem resultado.

## O ciclo

:::flow loop repete até o crítico aprovar ou até o limite de rodadas
Rascunho | o modelo escreve uma primeira versão
Crítica | o mesmo ou outro modelo aponta problemas concretos
Revisão | uma nova versão corrige só os problemas apontados
Decisão | aprovado? entrega. Não? Volta para a crítica, até um limite de rodadas
:::

O motivo de funcionar é simples. Enquanto gera, o modelo escreve um token depois do outro e não volta atrás. Na crítica, ele tem o texto **inteiro** à frente e pode julgá-lo como um todo: vê que o fim contradiz o começo, que faltou um número, que passou do tamanho.

:::analogia
É o que você faz com um e-mail importante: escreve, lê de novo antes de enviar e corrige. A segunda leitura pega erros que passaram na primeira, porque agora você está no papel de leitor, não de autor.
:::

## Quanto a reflexão ajuda?

A resposta honesta é: **depende da tarefa, e você precisa medir**. O curso de Andrew Ng mostra como fazer essa medição com um exemplo de geração de consultas [[SQL]].

:::fonte
Curso *Agentic AI* (Andrew Ng, DeepLearning.AI, 2025), módulo sobre reflexão. Em um conjunto de perguntas com respostas conhecidas, a versão sem reflexão acertou 87% e a versão com uma etapa de reflexão acertou 95%. O número vale para aquele exemplo; a lição é sempre comparar com e sem reflexão nos seus próprios casos.
:::

Medir assim é exatamente o que você vai fazer com o Atlas no módulo 11: um conjunto de casos, a métrica antes e a métrica depois.

## Onde a reflexão brilha

| Tarefa | Por que a reflexão ajuda |
|---|---|
| Código e SQL | Dá para conferir sintaxe e lógica, e melhor ainda rodando o código |
| Saídas com formato rígido ([[JSON]], HTML, tabelas) | Erros de formato são fáceis de ver depois de pronto |
| Textos com regras (tamanho, tom, fonte em cada número) | Cada regra vira uma pergunta objetiva |
| Relatórios para a diretoria | Pegar uma afirmação sem base antes de ela chegar à reunião |

## Onde ela não ajuda

- **Sem critérios claros.** "Melhore o texto" gera mudanças aleatórias, às vezes para pior.
- **Quando falta informação.** Se o modelo não tem os dados, reler o texto não faz o número aparecer. Ele precisa de uma ferramenta, não de mais uma leitura.
- **Quando a primeira versão já é boa.** Cada rodada custa duas chamadas extras (crítica e revisão) e aumenta a [[latência]]. Em tarefas simples, isso é desperdício.

## Um primeiro exemplo

O exemplo `exemplos/04_reflexao.py` escreve um post para o novo cold brew do Café Aurora, a R$ 15,00. O crítico confere quatro critérios: tem um número concreto? Tem no máximo 80 palavras? Termina com uma chamada para ação? Evita promessas impossíveis? Uma execução típica se parece com isto:

```texto title="Saída ilustrativa"
--- rodada 1: aprovado=False
problemas:
  - Diz "o melhor cold brew da cidade": promessa que a loja não pode provar.
  - Não termina com uma chamada para ação.
--- rodada 2: aprovado=True

VERSÃO FINAL:
Chegou o cold brew do Café Aurora: preparado a frio, gelado
e suave, por R$ 15,00. Peça o seu hoje em qualquer loja!
```

Repare que o crítico não reescreve nada. Ele só aponta problemas **específicos**, e é a revisão que corrige. Você vai montar esse ciclo, linha por linha, na última lição do módulo.

:::nota2026
Os modelos de 2026 já "pensam" antes de responder ([[raciocínio adaptativo]]), o que é uma forma de reflexão interna. A reflexão explícita continua valendo a pena em três situações: quando existe **feedback de fora** (um teste, um erro de execução), quando os critérios são **regras do seu negócio** que o modelo não conhece de cabeça e quando você quer um **histórico** de revisões para auditar e medir.
:::

:::quiz
? Por que um modelo consegue melhorar um texto relendo-o?
- Porque a segunda chamada usa um modelo mais inteligente.
+ Porque, na crítica, ele vê o texto inteiro pronto e pode julgá-lo como um todo.
- Porque a revisão sempre usa mais tokens.
> Ao gerar, o modelo avança token por token sem voltar. Na crítica, ele lê o resultado completo e percebe problemas que só aparecem no conjunto.

? O exemplo de SQL do curso de Andrew Ng foi de 87% para 95% de acerto com reflexão. Qual é a lição principal?
- A reflexão sempre adiciona 8 pontos percentuais.
+ É preciso medir o efeito da reflexão nos seus próprios casos, com e sem ela.
- A reflexão só funciona com SQL.
> O ganho varia muito conforme a tarefa. O método é o que se transfere: casos com respostas conhecidas e comparação antes e depois.

? Em qual situação a reflexão provavelmente NÃO ajuda?
- Um relatório que precisa citar a fonte de cada número.
+ Uma resposta errada porque faltam os dados de vendas.
- Um JSON que precisa seguir um formato rígido.
> Reler não cria informação. Se faltam dados, a solução é dar ao modelo uma ferramenta para buscá-los.
:::

@@ licao feedback-externo | Feedback externo vs autocrítica | 14 min

Esta é a lição prática mais importante sobre reflexão. Perguntar ao modelo "tem certeza?" ajuda pouco. Dar a ele um **sinal real, vindo de fora**, ajuda muito. Esse sinal se chama [[feedback externo]].

## Por que a autocrítica pura é fraca

Quando o mesmo modelo critica a própria resposta sem nenhuma informação nova, ele tende a repetir o mesmo raciocínio que o levou ao erro. Às vezes ainda "corrige" o que estava certo.

:::fonte
Huang e colegas, *Large Language Models Cannot Self-Correct Reasoning Yet* (ICLR 2024): em tarefas de raciocínio, pedir ao modelo que revisasse a própria resposta sem feedback externo não melhorou o resultado e, em alguns casos, piorou. Já trabalhos como *Reflexion* (Shinn e colegas, 2023) mostraram ganhos grandes quando a reflexão usa sinais externos, como resultados de testes. O curso *Agentic AI* de Andrew Ng chega à mesma conclusão: a reflexão funciona muito melhor com feedback externo.
:::

:::analogia
Revisar sozinho o próprio texto ajuda um pouco. Receber o texto de volta da professora, com os erros marcados em vermelho, ajuda muito mais. Melhor ainda é o caso do programador: ele não precisa achar que o código está certo, porque **roda os testes** e vê.
:::

## Tipos de feedback externo

| Fonte | Que sinal dá | Exemplo no Café Aurora |
|---|---|---|
| Execução de código | Erro, [[traceback]] ou resultado | Um script de análise que quebra na linha 12 |
| Banco de dados | Erro de SQL ou resultado vazio | `no such column: valor` |
| Testes automáticos ([[pytest]]) | Quais casos passaram ou falharam | `test_relatorio_tem_fonte` falhou |
| Validadores em código | Formato, tamanho, campos obrigatórios | O texto tem 132 palavras; o limite é 80 |
| Esquemas ([[Pydantic]], [[JSON Schema]]) | Campo faltando ou tipo errado | `data` veio como "março" em vez de AAAA-MM-DD |
| Busca e ferramentas | Confirma ou desmente um fato | A meta da Jardins é R$ 110.000,00, não R$ 100.000,00 |
| Pessoas ([[humano no circuito]]) | Aprovação ou comentário | "Faltou comparar com fevereiro" |

## O Atlas já reflete com feedback externo

Você não precisa de um workflow especial para ter reflexão com feedback externo: o próprio loop do agente faz isso. Quando uma ferramenta falha, o harness **não** deixa o programa quebrar. O erro vira um texto que volta para o modelo:

::arquivo src/atlas/tools/base.py#RegistroDeFerramentas.executar

Em resumo: `executar(nome, argumentos)` **recebe** o nome da ferramenta e o dicionário de argumentos que o modelo mandou e **devolve** um `Resultado`, com `conteudo` (o texto que volta ao modelo) e `erro` (`True` ou `False`). Os três `return` com `erro=True` são os três jeitos de dar errado: ferramenta inexistente, argumentos inválidos e falha da função. A ficha completa, com cada chamada explicada, está em [As ferramentas do Atlas](#m05-l04).

Veja o que acontece quando o modelo erra o nome de uma coluna:

```texto title="Trecho do histórico (ilustrativo)"
assistant · tool_use   consultar_vendas(sql="SELECT loja, SUM(valor) FROM vendas
                       WHERE data LIKE '2026-03%' GROUP BY loja")
user · tool_result     Erro ao executar consultar_vendas: OperationalError:
                       no such column: valor          (is_error = true)
assistant · tool_use   consultar_vendas(sql="SELECT loja, SUM(total) FROM vendas
                       WHERE data LIKE '2026-03%' GROUP BY loja")
user · tool_result     loja | SUM(total)
                       Loja Centro | 63598.0
                       Loja Jardins | 72952.5
                       Loja Praia | 41864.5
```

O modelo leu o erro, conferiu as colunas na descrição da ferramenta (`data`, `loja`, `produto`, `categoria`, `quantidade`, `preco_unitario`, `total`) e corrigiu sozinho. Isso é reflexão com feedback externo, de graça, dentro do loop.

## Mensagens de erro que ensinam

A qualidade da correção depende da qualidade do erro. Compare as mensagens do Atlas:

| Situação | Mensagem devolvida ao modelo |
|---|---|
| Ferramenta inexistente | "Ferramenta 'x' não existe. Disponíveis: buscar_documentos, calcular, ..." |
| Argumento inválido | "Argumentos inválidos para consultar_vendas: ..." (com o campo e o problema) |
| SQL perigoso | "Erro ao executar consultar_vendas: ValueError: Recusado: apenas UMA consulta SELECT é permitida." |
| Resultado grande demais | "[... mais linhas omitidas; use GROUP BY/LIMIT para resumir]" |

Cada mensagem diz **o que deu errado** e, sempre que possível, **como acertar**. Uma mensagem como "erro" ou "falhou" não dá nada para o modelo trabalhar.

## Comece pelo que o código consegue medir

Antes de chamar um LLM como crítico, pergunte: **o código consegue checar isso?** Tamanho, presença de um valor, formato de data e campos obrigatórios são checagens [[determinístico|determinísticas]]: custam zero tokens e nunca erram.

```python title="Checagens em código antes do crítico (exemplo)"
import re


def checar_post(texto: str) -> list[str]:
    """Devolve a lista de problemas; vazia se estiver tudo certo."""
    problemas = []
    if len(texto.split()) > 80:
        problemas.append(f"Tem {len(texto.split())} palavras; o limite é 80.")
    if not re.search(r"R\$ ?\d", texto):
        problemas.append("Não cita o preço em R$.")
    return problemas
```

:::funcao def checar_post(texto: str) -> list[str]
Para que serve: Confere em código, sem chamar o modelo, duas regras do post: o tamanho e a presença do preço.
Recebe: `texto`, o post (`str`).
Devolve: a lista de problemas (`list[str]`). Uma lista vazia quer dizer "passou".
Usa:
- `texto.split()`: corta o texto nos espaços e quebras de linha e devolve a lista de palavras. `len(...)` conta quantas são.
- `re.search(r"R\$ ?\d", texto)`: procura "R$", um espaço opcional e um dígito. Devolve `None` se não achar, e `not None` é verdadeiro. A barra em `\$` é necessária porque o `$` sozinho tem outro sentido no padrão.
:::

A biblioteca `re`, de [[expressões regulares]], tem a tabela completa e um dicionário de padrões em [Prompts como código](#m03-l04).

Deixe para o LLM só os critérios que exigem leitura e julgamento, como "a chamada para ação está clara?". Essa combinação é a mais barata e a mais confiável.

:::exercicio Um validador para o relatório
Escreva `checar_relatorio(texto, max_palavras=250)`, que confere duas regras do crítico do Atlas sem gastar tokens:

- **Recebe** o relatório (`str`) e o limite de palavras (`int`, padrão 250).
- **Devolve** a lista de problemas (`list[str]`): um aviso se passar do limite de palavras e um aviso para cada linha que tem um valor em R$ mas nenhuma fonte entre colchetes, como `[vendas]`.

Para conferir:

```python
relatorio = "A Jardins faturou R$ 72.952,50 [vendas].\nA Centro faturou R$ 63.598,00."
print(checar_relatorio(relatorio))          # ['Valor sem fonte: A Centro faturou R$ 63.598,00.']
print(checar_relatorio("palavra " * 300))   # ['Tem 300 palavras; o limite é 250.']
print(checar_relatorio("Tudo certo: R$ 10,00 [vendas]."))   # []
```
??? Dica 1: as linhas
`texto.splitlines()` devolve a lista de linhas. Para cada uma, faça duas perguntas com `re.search`: tem um valor (`r"R\$ ?\d"`)? Tem uma fonte entre colchetes?
??? Dica 2: o padrão da fonte
Use `r"\[[^\]]+\]"`. Com a barra, `\[` e `\]` são colchetes de verdade, porque colchetes sozinhos têm outro sentido no padrão. E `[^\]]+` quer dizer "um ou mais caracteres que não são `]`".
??? Solução
```python
import re


def checar_relatorio(texto: str, max_palavras: int = 250) -> list[str]:
    problemas = []
    n = len(texto.split())
    if n > max_palavras:
        problemas.append(f"Tem {n} palavras; o limite é {max_palavras}.")
    for linha in texto.splitlines():
        if re.search(r"R\$ ?\d", linha) and not re.search(r"\[[^\]]+\]", linha):
            problemas.append(f"Valor sem fonte: {linha.strip()}")
    return problemas
```
É o critério "Todo número tem fonte citada entre colchetes?" do crítico, feito em código. Ele serve de primeira barreira: o LLM crítico fica só com o que exige julgamento. O desafio da última lição deste módulo usa a mesma ideia.
:::

## Erros comuns

- **"Revise sua resposta" sem nada novo.** Sem um sinal externo ou critérios claros, a revisão vira sorteio.
- **Esconder o erro do modelo.** Se a ferramenta falha e o harness devolve "ok" ou nada, o modelo segue como se tivesse dado certo, e inventa.
- **Laços sem fim.** Se o feedback nunca melhora, o modelo pode tentar a mesma coisa várias vezes. Limite as rodadas e os passos.

:::quiz
? Qual destes é um exemplo de feedback externo?
- Pedir ao modelo: "tem certeza da sua resposta?".
+ A mensagem de erro "no such column: valor" devolvida pelo banco.
- Repetir a mesma pergunta duas vezes.
> O erro vem de fora do modelo e traz informação nova: a coluna não existe. Com isso ele consegue corrigir de verdade.

? Por que o `RegistroDeFerramentas.executar` do Atlas devolve erros como texto, em vez de deixar a exceção estourar?
+ Para o modelo ler o erro e se corrigir na próxima volta do loop.
- Para esconder os erros do usuário.
- Porque o Python não permite exceções dentro de ferramentas.
> Uma exceção derrubaria o agente. Como texto, o erro vira feedback externo e o modelo tenta de novo do jeito certo.

? Você quer garantir que um post tenha no máximo 80 palavras. Qual é a melhor abordagem?
- Pedir a um LLM crítico que conte as palavras.
+ Contar no código, com `len(texto.split())`, e deixar o LLM para os critérios subjetivos.
- Confiar que o modelo respeitou o limite.
> Contar palavras é uma checagem determinística: é grátis e não erra. LLMs são ruins de contagem e custam tokens.
:::

@@ licao rubricas-critico | Rubricas binárias e o crítico | 13 min

Um [[crítico]] é tão bom quanto os seus critérios. Pedir "dê uma nota de 1 a 10" produz notas instáveis e sem explicação: o mesmo texto recebe 7 numa chamada e 8 na outra, e ninguém sabe o que mudar. Perguntas de sim ou não, reunidas em uma [[rubrica]], resolvem os dois problemas.

## Por que critérios binários

| Nota de 1 a 10 | Critérios de sim ou não |
|---|---|
| "Nota 7" | "Todo número tem fonte? **Não**: o valor de R$ 72.952,50 está sem fonte." |
| Muda entre execuções sem motivo | Muito mais estável: ou cumpre ou não cumpre |
| Não diz o que corrigir | Cada "não" é uma tarefa para a revisão |
| Difícil de medir se o crítico acertou | Dá para comparar com a opinião de uma pessoa, critério por critério |

:::fonte
O curso *Agentic AI* (Andrew Ng, DeepLearning.AI, 2025) recomenda rubricas com critérios binários para avaliar saídas com um LLM. Hamel Husain e Shreya Shankar, que ensinam avaliação de aplicações com LLM, fazem a mesma recomendação para juízes: decisões de passa ou não passa, com uma explicação.
:::

O Atlas aprendeu isso na prática. A primeira versão do crítico dava nota de 1 a 10. A versão 1.1 trocou a nota por critérios binários. A 1.2 separou um critério que juntava três perguntas ("claro, curto e começando pela conclusão") e reescreveu outro para que "sim" fosse sempre a resposta boa. As duas mudanças estão registradas no histórico dos prompts (módulo 3).

## O crítico do Atlas

::arquivo src/atlas/prompts/critico.md

Leia observando cinco decisões:

1. **Contexto de quem vai ler.** "Antes de irem para a diretoria" diz ao crítico qual é o padrão de exigência.
2. **Cinco critérios, todos de sim ou não.** Cada um checa uma coisa só, observável no texto, e em todos o "sim" é a resposta boa: cada "não" vira uma tarefa para a revisão.
3. **Regra de aprovação explícita.** Aprovado só se **todos** forem atendidos. Nada de "mais ou menos".
4. **Pedido de especificidade.** "Seja específico" faz cada problema apontar o trecho exato.
5. **Limite de papel.** "Não reescreva o relatório inteiro." O crítico aponta; quem corrige é a revisão.

A resposta do crítico não é um texto livre. Ela segue um esquema de [[saída estruturada]]:

::arquivo src/atlas/workflows.py#Revisao

:::funcao class Revisao(BaseModel)
Para que serve: Define o formato da resposta do crítico. O SDK manda o esquema desta classe junto com o pedido e devolve um objeto `Revisao` já validado.
Campos:
- `aprovado` (`bool`): a decisão que o código usa para parar ou revisar.
- `problemas` (`list[str]`): os problemas concretos, vazia quando aprovado. `Field(default_factory=list, ...)` quer dizer: se o campo não vier, comece com uma lista vazia nova. A `description` vai para o esquema que o modelo lê.
Exemplo:
```python
from atlas.workflows import Revisao

r = Revisao.model_validate({"aprovado": False, "problemas": ["número sem fonte"]})
r.aprovado                          # False
Revisao(aprovado=True).problemas    # []
```
Onde aparece: em `refinar_relatorio`, na chamada `cliente.parse(..., output_format=Revisao)`. A resposta validada fica em `resposta.parsed_output`.
:::

`Revisao` é uma classe do [[Pydantic]]. A tabela da biblioteca está em [As ferramentas do Atlas](#m05-l04) e em [Bibliotecas do curso](#ap-l04).

O campo `aprovado` é a decisão que o **código** usa para parar ou continuar. A lista `problemas` é o material de trabalho da revisão. Como vimos no módulo 1, a saída estruturada garante a forma, e o prompt cuida do conteúdo.

## Como escrever bons critérios

| Critério vago | Critério binário |
|---|---|
| "O texto é bom?" | "Começa pela conclusão?" |
| "Está bem fundamentado?" | "Todo número tem a fonte citada entre colchetes?" |
| "Tem tamanho adequado?" | "Tem no máximo 250 palavras?" (e isso pode ser checado em código) |
| "O tom é profissional?" | "Evita gírias e emojis?" |
| "Está correto?" | "Toda afirmação tem base nos dados fornecidos?" |

Quatro regras práticas:

- **Uma coisa por critério.** "É curto e claro?" mistura duas perguntas. Separe.
- **Observável no texto.** O crítico precisa conseguir apontar o trecho. "O leitor vai gostar?" não é observável.
- **Entre 3 e 6 critérios.** Com muitos, o crítico se perde e as rodadas se multiplicam.
- **Vindos de erros reais.** Os melhores critérios nascem de ler respostas ruins e anotar o que falhou. Esse método tem nome, [[análise de erros]], e é o começo do módulo 11.

:::exercicio Transforme uma lista de critérios em rubrica
Guardar os critérios numa lista do Python facilita acrescentar, tirar e testar um de cada vez. Escreva `montar_rubrica(criterios)`:

- **Recebe** uma lista de perguntas de sim ou não (`list[str]`).
- **Devolve** um `str` com os critérios numerados dentro de `<criterios>` e, na linha seguinte, a regra de aprovação.

Para conferir, `print(montar_rubrica(["Todo número tem fonte?", "Tem no máximo 250 palavras?"]))` deve mostrar:

```prompt
<criterios>
1. Todo número tem fonte?
2. Tem no máximo 250 palavras?
</criterios>
Aprove apenas se TODOS os critérios forem atendidos.
```
??? Dica
`enumerate(criterios, start=1)` entrega pares `(número, critério)`, contando a partir de 1. Monte cada linha com uma f-string, `f"{i}. {c}"`, e junte as linhas com `"\n".join(...)`.
??? Solução
```python
def montar_rubrica(criterios: list[str]) -> str:
    linhas = [f"{i}. {c}" for i, c in enumerate(criterios, start=1)]
    return (
        "<criterios>\n"
        + "\n".join(linhas)
        + "\n</criterios>\nAprove apenas se TODOS os critérios forem atendidos."
    )
```
Os parênteses em volta do `return` deixam a expressão ocupar várias linhas. O `+` entre textos cola um no outro.
:::

## Crítico em produção, juiz nas avaliações

O crítico e o [[LLM-juiz]] usam a mesma técnica: um LLM julga uma saída com uma rubrica. A diferença está em **quando** cada um trabalha:

:::cols
**Crítico (online)**

Roda em produção, a cada pedido, **antes** de entregar a resposta. O objetivo é melhorar aquela resposta específica.
|||
**LLM-juiz (offline)**

Roda nas avaliações, sobre um conjunto de casos, **depois** das respostas prontas. O objetivo é medir a qualidade do sistema.
:::

No Atlas, os dois usam o mesmo modelo, `settings.modelo_juiz` (Claude Sonnet 5.5). Um modelo mais barato que o gerador reduz o custo de cada rodada, e um modelo diferente traz uma segunda opinião.

:::atencao O crítico também erra
Um crítico pode reprovar um texto bom ou aprovar um ruim. Antes de confiar nele, leia umas 20 críticas e confira se você concorda. No módulo 11 você vai medir isso com números ([[TPR]] e [[TNR]]), do mesmo jeito que se mede um juiz.
:::

:::quiz
? Por que o Atlas trocou a nota de 1 a 10 por critérios de sim ou não no crítico?
- Porque critérios binários gastam menos tokens.
+ Porque são mais estáveis e cada "não" diz exatamente o que corrigir.
- Porque a API não aceita números na saída estruturada.
> Notas numéricas variam sem motivo e não explicam o problema. Critérios binários dão decisões estáveis e uma lista de tarefas para a revisão.

? Qual destes é um bom critério binário para o crítico?
- "O relatório é de alta qualidade?"
+ "Todo número tem a fonte citada entre colchetes?"
- "O relatório é curto e claro e começa pela conclusão?"
> Um bom critério checa uma única coisa observável no texto. A terceira opção mistura três perguntas em uma.

? Qual é a diferença entre o crítico e o LLM-juiz?
+ O crítico melhora cada resposta em produção; o juiz mede a qualidade do sistema nas avaliações.
- O crítico usa critérios; o juiz dá notas de 1 a 10.
- Não há diferença: são nomes diferentes para a mesma coisa em momentos iguais.
> A técnica é a mesma, mas o momento e o objetivo mudam: o crítico trabalha online, antes de entregar, e o juiz trabalha offline, para medir.
:::

@@ licao avaliador-otimizador | Mão na massa: avaliador-otimizador | 18 min

Agora você vai juntar tudo em um [[workflow]] com nome próprio: o [[avaliador-otimizador]]. Um modelo gera, outro avalia com uma rubrica, o primeiro revisa, e o ciclo se repete até aprovar ou até o limite de rodadas. Primeiro você roda um exemplo isolado, depois lê a versão do Atlas e, por fim, testa tudo **sem gastar nenhum token**.

:::flow loop o código repete até `aprovado` ou até o limite de rodadas
Pedido | o que o usuário quer
Gerador | escreve a primeira versão
Crítico | devolve aprovado e a lista de problemas
Decisão do código | aprovado ou limite atingido? entrega. Senão, revisa e volta ao crítico
:::

Repare que quem decide parar é o **código**, lendo o campo `aprovado`. Por isso este padrão é um workflow, e não um agente: o caminho é fixo, só o número de voltas varia.

:::steps
--- Rode o exemplo isolado
O exemplo usa o Opus como gerador e o Sonnet como crítico, e custa poucos centavos:

```bash
uv run python exemplos/04_reflexao.py
```

::arquivo exemplos/04_reflexao.py

As peças são: `CRITERIOS` (a rubrica), `Critica` (o esquema da resposta do crítico), `gerar` e `criticar` (uma chamada cada) e o `for rodada in range(MAX_REVISOES + 1)`, que é o limite de rodadas. Reflexão também custa, então o limite é obrigatório.

Repare no `+ 1`: com `MAX_REVISOES = 2`, o texto é revisado no máximo duas vezes, mas o crítico roda até três vezes, uma para cada versão. Assim a versão final também passa pela crítica. Se ela ainda tiver problemas quando o limite acabar, o programa avisa em vez de entregar calado um texto que ninguém avaliou.

:::funcao def gerar(pedido: str) -> str
Para que serve: Faz uma chamada simples ao modelo e devolve só o texto. Serve para o rascunho e para cada revisão: o que muda é o pedido.
Recebe: `pedido`, o texto completo do pedido (`str`).
Devolve: o texto da resposta (`str`), com os blocos de texto juntos.
:::

:::funcao def criticar(texto: str) -> Critica
Para que serve: Pede a um segundo modelo que avalie o texto pelos `CRITERIOS` e devolva a decisão num formato fixo.
Recebe: `texto`, a versão atual do post (`str`).
Devolve: um objeto `Critica`, com `aprovado` (`bool`) e `problemas` (`list[str]`).
Usa: `client.messages.parse(..., output_format=Critica)`, que manda o esquema da classe junto com o pedido e devolve a resposta já validada em `r.parsed_output` ([[saída estruturada]], módulo 1).
:::

Uma linha do laço merece atenção: `print("problemas:", *critica.problemas, sep="\n  - ")`. O asterisco **espalha** a lista: cada problema vira um argumento separado do `print`. E `sep` é o que o `print` põe entre os argumentos, aqui uma quebra de linha e um travessão. Mais em [Python que aparece no curso](#ap-l05).
--- Leia a versão do Atlas
No projeto, o mesmo padrão vira uma função reutilizável:

::arquivo src/atlas/workflows.py#refinar_relatorio

O que muda em relação ao exemplo:
- O prompt do crítico vem de `prompts.carregar("critico")`, versionado.
- Os modelos vêm de `Settings`: o crítico usa `modelo_juiz` e a revisão usa `modelo`.
- A revisão recebe a ordem de corrigir **só** os problemas listados.
- A função devolve a versão final **e** o histórico de críticas.
- Cada chamada vira um [[span]] no tracer (`critico` e `revisor`), com tokens e custo.
- `max_rodadas=2` é o padrão.

:::funcao def refinar_relatorio(cliente: Cliente, settings: Settings, pergunta: str, rascunho: str, max_rodadas: int = 2, tracer: Tracer | None = None) -> tuple[str, list[Revisao]]
Para que serve: Passa um relatório pronto pelo ciclo crítica → revisão até o crítico aprovar ou até acabar o limite de rodadas.
Recebe:
- `cliente`: quem fala com o modelo (o `ModelClient` real ou um cliente falso nos testes).
- `settings`: a configuração, de onde saem `modelo_juiz` (o crítico) e `modelo` (a revisão).
- `pergunta` e `rascunho`: o pedido original e a primeira versão do relatório (`str`).
- `max_rodadas`: quantas revisões no máximo (`int`, padrão 2). O crítico roda uma vez a mais, para avaliar também a última versão.
- `tracer`: onde registrar os spans. A linha `tracer = tracer or Tracer()` usa o que veio ou, se veio `None`, cria um novo.
Devolve: uma tupla `(texto_final, historico)`: a última versão (`str`) e a lista de `Revisao`, uma por crítica. A última crítica do histórico sempre fala do texto devolvido.
Efeitos: cada rodada faz até duas chamadas ao modelo (crítico e revisor) e grava um span para cada uma. Com `max_rodadas=2`, são no máximo 3 críticas e 2 revisões.
Cuidado: se a última crítica reprovar, o texto volta mesmo assim, com os problemas registrados em `historico[-1].problemas`. Quem chama decide o que fazer, por exemplo avisar a pessoa.
:::

Duas construções aparecem aqui. Em `for rodada in range(max_rodadas + 1)`, a variável `rodada` conta as voltas (0, 1, 2), e `rodada == max_rodadas` é a última: nela o laço para depois da crítica, sem revisar. E `"\n".join(f"- {p}" for p in critica.problemas)` monta uma linha com travessão para cada problema e junta todas, sem criar uma lista no meio.
--- Teste sem gastar tokens
Um cliente falso (`ClienteFalso`, em `tests/conftest.py`) devolve respostas prontas, na ordem, sem chamar a API. Assim o teste confere a **lógica** do ciclo: reprovar, revisar, aprovar e parar.

::arquivo tests/test_api_workflows.py#test_reflexao_revisa_ate_aprovar

:::funcao class ClienteFalso(respostas: list[Any], parseados: list[Any] | None = None)
Para que serve: Imita o cliente do modelo nos testes, sem rede e sem custo. Devolve respostas prontas, na ordem em que estão nas listas.
Campos:
- `respostas`: o que `create` devolve, uma por chamada (objetos `Message` montados à mão, como o `texto(...)` do teste).
- `parseados`: o que `parse` devolve em `parsed_output`, um por chamada (aqui, objetos `Revisao`).
- `chamadas`: a lista de tudo o que o cliente recebeu, para o teste conferir depois.
Métodos:
- `create(*, on_text=None, **params)`: guarda os parâmetros e devolve a próxima resposta. O `**params` recebe qualquer parâmetro com nome (`model=`, `messages=`...) e o guarda num dicionário.
- `parse(**params)`: guarda os parâmetros e devolve um objeto cujo `parsed_output` é o próximo item de `parseados`.
Onde aparece: em `tests/conftest.py`. Os testes do agente, da memória, dos workflows e da API usam esse cliente.
:::

```bash
uv run pytest tests/test_api_workflows.py -k reflexao -q
```

O crítico falso reprova a versão 1 com o problema "número sem fonte" e aprova a versão 2. O teste confirma que a função devolve a versão revisada e que o histórico registra `[False, True]`.

Outro teste, `test_reflexao_critica_tambem_a_ultima_versao`, reprova todas as versões e confere que a terceira também passou pelo crítico: o histórico tem três críticas.
--- Encaixe depois do agente
O agente pesquisa e escreve o rascunho; o workflow revisa antes de entregar:

```python title="Usando a reflexão depois do agente"
from atlas.workflows import refinar_relatorio

resultado = agente.executar(pergunta)
final, revisoes = refinar_relatorio(agente.cliente, settings, pergunta, resultado.resposta)
print(final)
print("rodadas:", len(revisoes), "| aprovado no fim:", revisoes[-1].aprovado)
```

O Atlas já vem com esse encaixe pronto. No terminal, `uv run atlas --revisar "escreva o relatório de março"` passa a resposta pelo crítico. Na API, basta enviar `"revisar": true` no `/chat`. Nos dois casos, o custo do crítico entra no total da execução.
:::

:::exercicio O ciclo de reflexão, sem modelo
Escreva `ciclo_de_reflexao(gerar, criticar, max_rodadas=2)`, o mesmo laço de `refinar_relatorio`, mas recebendo as duas etapas como funções. Assim você testa a lógica com funções de mentira:

- **Recebe** `gerar`, uma função que recebe a lista de problemas a corrigir (`list[str]`, vazia na primeira vez) e devolve um texto; `criticar`, uma função que recebe um texto e devolve uma `Revisao`; e `max_rodadas` (`int`), o número máximo de revisões.
- **Devolve** uma tupla `(texto_final, historico)`: o último texto e a lista de `Revisao`.
- Para quando o crítico aprova ou quando acabam as revisões. Toda versão passa pelo crítico, inclusive a última.

Para conferir:

```python
from atlas.workflows import Revisao

versoes = iter(["Faturamos R$ 72.952,50.", "Faturamos R$ 72.952,50 [vendas]."])


def gerar_falso(problemas):
    return next(versoes)          # next() pega o próximo item do iterador


def criticar_falso(texto):
    if "[" in texto:
        return Revisao(aprovado=True)
    return Revisao(aprovado=False, problemas=["número sem fonte"])


final, historico = ciclo_de_reflexao(gerar_falso, criticar_falso)
print(final, [h.aprovado for h in historico])   # Faturamos R$ 72.952,50 [vendas]. [False, True]
```
??? Dica
Gere a primeira versão antes do laço, com `gerar([])`. Dentro de `for rodada in range(max_rodadas + 1):`, critique e guarde a crítica no histórico. Saia com `break` se ela aprovou ou se `rodada == max_rodadas` (acabaram as revisões). Se não saiu, gere de novo passando `critica.problemas`.
??? Solução
```python
from atlas.workflows import Revisao


def ciclo_de_reflexao(gerar, criticar, max_rodadas: int = 2) -> tuple[str, list[Revisao]]:
    texto = gerar([])                      # primeira versão: nada a corrigir
    historico = []
    for rodada in range(max_rodadas + 1):  # uma crítica a mais que revisões
        critica = criticar(texto)
        historico.append(critica)
        if critica.aprovado or rodada == max_rodadas:
            break
        texto = gerar(critica.problemas)   # revisa só o que foi apontado
    return texto, historico
```
Receber funções como parâmetros é o que deixa o código fácil de testar: no teste, funções de mentira; em produção, funções que chamam o modelo.
:::

:::pratica
O [Caderno 3 do laboratório](#lab-l04) tem este exercício com testes prontos para os três casos (aprova na segunda rodada, aprova de primeira e nunca aprova) e roda o `refinar_relatorio` de verdade com um cliente falso.
:::

## Por que o código foi escrito assim

| Decisão | Motivo |
|---|---|
| Limite de 2 revisões | Cada revisão custa duas chamadas (ela e a crítica seguinte). Se não aprovou depois de duas, o problema costuma estar nos dados ou no pedido, e não na redação. |
| Corrigir **só** os problemas listados | Reescrever tudo pode estragar o que já estava certo, uma regressão dentro da própria resposta. |
| Devolver o histórico | Permite registrar quantas rodadas foram necessárias e quais problemas mais aparecem. Isso alimenta a análise de erros. |
| Crítico com outro modelo | Mais barato por rodada e com um olhar diferente do gerador. |
| Pergunta e rascunho em [[tags XML]] | O crítico sabe exatamente o que é o pedido e o que é o texto avaliado. |

## E se nunca aprovar?

A função devolve a última versão mesmo sem aprovação, e o histórico mostra os problemas pendentes. Em produção, você tem três saídas:

1. **Entregar com aviso.** "Não consegui confirmar a fonte do valor de abril."
2. **Pedir ajuda a uma pessoa**, com o [[humano no circuito]].
3. **Registrar e investigar.** Muitas reprovações seguidas costumam indicar um critério mal escrito ou uma ferramenta que não traz o dado certo.

:::pratica Desafio
1. Crie uma função `checar_relatorio(texto)` que conte as palavras e reprove acima de 250, **sem chamar o LLM**.
2. Mude `refinar_relatorio` para rodar essa checagem antes do crítico: se ela já reprovar, pule a chamada ao crítico e vá direto para a revisão.
3. Escreva um teste com o `ClienteFalso` que comprove que, nesse caso, o crítico não foi chamado. Dica: o `ClienteFalso` guarda cada chamada recebida em `cliente.chamadas`.
:::

## Como saber se valeu a pena

Faça como no exemplo de Andrew Ng: rode os casos de avaliação com e sem `refinar_relatorio` e compare a taxa de acerto, o custo e o tempo. Se a qualidade não subir o suficiente para pagar as chamadas extras, desligue a reflexão nesse fluxo. O módulo 11 mostra como montar essa comparação.

:::quiz
? Por que o avaliador-otimizador é um workflow, e não um agente?
- Porque usa dois modelos diferentes.
+ Porque o caminho é fixo (gerar, criticar, revisar) e quem decide parar é o código.
- Porque não usa ferramentas.
> O modelo não escolhe os passos. O código lê o campo `aprovado` e decide se para ou revisa, até o limite de rodadas.

? Para que serve o `ClienteFalso` no teste da reflexão?
+ Para testar a lógica do ciclo com respostas prontas, sem chamar a API nem gastar tokens.
- Para simular um usuário mal-intencionado.
- Para deixar o modelo real mais rápido.
> O teste confere o comportamento do seu código: reprovar, revisar, aprovar, parar. Ele roda em milissegundos e de graça, a cada mudança.

? Por que a revisão do Atlas recebe a instrução de corrigir SÓ os problemas listados?
- Para gastar menos tokens de saída.
+ Para não estragar partes que o crítico já considerou corretas.
- Porque o modelo não consegue reescrever textos longos.
> Uma reescrita completa pode introduzir erros novos em trechos que estavam certos. Corrigir só o apontado mantém a revisão focada e previsível.
:::
