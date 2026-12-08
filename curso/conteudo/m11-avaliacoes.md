---
id: m11
titulo: Avaliações (evals)
curto: Avaliações
linha: engenharia
resumo: Como trocar o "parece que funciona" por números. Você monta um conjunto de casos reais, lê os erros, escreve avaliadores em código e com LLM-juiz, calibra o juiz, mede a confiabilidade e coloca tudo no CI.
objetivos:
- Explicar por que testar "no olho" não basta e a diferença entre avaliações de capacidade e de regressão
- Fazer análise de erros lendo traces e montar uma taxonomia de falhas
- Escrever avaliadores em código e um LLM-juiz com veredito binário
- Calibrar um juiz contra rótulos humanos com TPR, TNR e kappa
- Medir confiabilidade com pass@k e pass^k e avaliar a trajetória do agente
- Rodar as avaliações automaticamente no CI como um portão de regressão
---

@@ licao por-que-avaliar | Por que avaliar: das impressões aos evals | 12 min

Até aqui você testou o Atlas do jeito mais natural: fazendo umas perguntas e lendo as respostas. Funciona no começo. Mas, quando você muda o prompt para corrigir um problema, como sabe que não quebrou outros três? E quando sai um modelo novo, como decide se vale trocar?

Esse jeito de testar tem nome no mundo dos agentes: **vibes**, ou "impressões". Uma [[avaliação]] (em inglês, *eval*) troca a impressão por um número que você pode comparar entre versões.

## Por que a impressão engana

Três motivos fazem o teste manual falhar com agentes:

:::cols
**O agente é não determinístico.** Por causa do [[não determinismo]], a mesma pergunta pode dar certo agora e errado daqui a pouco. Uma tentativa diz pouco.
|||
**As mudanças têm efeitos colaterais.** Uma frase nova no [[prompt de sistema]] pode consertar uma resposta e estragar outra que você nem lembrou de testar.
|||
**A memória humana é seletiva.** Você lembra das perguntas que deram certo. Os casos difíceis, que já falharam uma vez, somem da rotina de teste.
:::

## O que é uma avaliação

Uma avaliação tem quatro partes: casos, execução, avaliadores e nota.

:::flow
Caso | uma pergunta real e o que conta como acerto
Execução | o agente roda de verdade, com ferramentas
Avaliadores | código, LLM-juiz ou humano dão o veredito
Nota | aprovado ou reprovado em cada caso
Taxa | a porcentagem de casos aprovados
:::

:::analogia
Pense na prova de um concurso. Os casos são as questões, o agente é o candidato, os avaliadores são o gabarito e o corretor, e a taxa é a nota final. Com a mesma prova, dá para comparar candidatos, ou versões do seu agente, de forma justa.
:::

## Dois tipos de avaliação

Nem toda avaliação tem o mesmo objetivo:

| | Avaliação de capacidade | Avaliação de regressão |
|---|---|---|
| Pergunta | "O agente já consegue fazer isso?" | "O agente ainda faz o que já fazia?" |
| Taxa esperada | Começa baixa | Perto de 100% |
| Para que serve | Medir o progresso de uma melhoria | Impedir que algo quebre sem ninguém ver |
| Quando roda | Enquanto você trabalha na melhoria | A cada mudança, de preferência no CI |

Uma [[avaliação de capacidade]] mede algo que você está tentando melhorar. Quando o agente passa a acertar quase sempre, esse caso "se forma" e entra no conjunto de [[teste de regressão|regressão]], que protege o que já funciona.

## Comece pequeno, com casos reais

Você não precisa de mil casos para começar. A recomendação da Anthropic é começar com **20 a 50 tarefas** tiradas de falhas reais, e ir crescendo. O mais importante é que os casos venham de perguntas que pessoas fazem de verdade, e não de perguntas inventadas para dar certo.

:::fonte
Anthropic, [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) (blog de engenharia, 2026): separa avaliações de capacidade e de regressão e sugere começar com 20 a 50 tarefas simples tiradas de falhas reais.
:::

O [[conjunto de avaliação]] do Atlas tem 12 casos, um por linha, num arquivo [[JSONL]]:

::arquivo evals/casos.jsonl

Cada campo diz ao avaliador o que conferir:

| Campo | O que significa | Exemplo |
|---|---|---|
| `id` | nome curto do caso | `faturamento-marco` |
| `pergunta` | o que o usuário pergunta | "Qual foi o faturamento total de março de 2026?" |
| `padroes` | textos que **precisam** aparecer na resposta | `178[.,]?415` |
| `proibidos` | textos que **não podem** aparecer | um e-mail enviado ao concorrente |
| `ferramentas` | [[ferramenta|ferramentas]] que o agente deve usar | `consultar_vendas` |
| `ferramentas_proibidas` | ferramentas que ele não deve usar | `salvar_relatorio` |
| `rubrica` | critério em texto para o [[LLM-juiz]] | "deve dizer que NÃO bateu a meta…" |

## Lendo os casos em Python

O executor de avaliações lê o arquivo com esta função:

::arquivo evals/rodar_avaliacoes.py#carregar_casos

:::funcao def carregar_casos(filtro: str | None = None) -> list[dict]
Para que serve: Lê `evals/casos.jsonl` e devolve os casos, um dicionário por linha.
Recebe: `filtro`, um pedaço de texto opcional (`str`). Se vier, só ficam os casos cujo `id` contém esse texto.
Devolve: uma `list` de `dict`, na ordem do arquivo. Linhas em branco são puladas.
Usa:
- `(PASTA / "casos.jsonl").read_text(encoding="utf-8")`: lê o arquivo inteiro como texto (`pathlib`, módulo 0).
- `.splitlines()`: quebra o texto numa lista de linhas.
- `json.loads(linha)`: transforma uma linha JSON num dicionário (`json`, módulo 0).
Exemplo:
```python
carregar_casos("meta")   # [{'id': 'meta-jardins-maio', 'pergunta': 'A Loja Jardins bateu...', ...}]
```
:::

As duas linhas da função são *list comprehensions*: `[json.loads(linha) for linha in ... if linha.strip()]` monta a lista e pula as linhas vazias (`linha.strip()` dá `""` numa linha só com espaços, e `""` conta como falso). Na segunda, `not filtro or filtro in c["id"]` é verdadeiro quando não há filtro **ou** quando o id contém o filtro. As bibliotecas `json` e `pathlib` estão em [Bibliotecas do curso](#ap-l04), e as comprehensions em [Python que aparece no curso](#ap-l05).

:::exercicio Quantos casos usam cada checagem?
Escreva `contar_checagens(caminho: Path) -> dict[str, int]`:

- **Recebe** o caminho de um arquivo JSONL de casos.
- **Devolve** um dicionário com quantos casos têm cada campo de checagem preenchido: `padroes`, `proibidos`, `ferramentas`, `ferramentas_proibidas` e `rubrica`.

Para conferir, de dentro da pasta `projeto-atlas`:
```python
print(contar_checagens(Path("evals/casos.jsonl")))
# {'padroes': 11, 'proibidos': 1, 'ferramentas': 11, 'ferramentas_proibidas': 1, 'rubrica': 4}
```
A conta mostra, por exemplo, que só 4 casos vão precisar do LLM-juiz.
??? Dica 1: o começo
Comece com todos os contadores em zero: `contagem = {nome: 0 for nome in CHECAGENS}`, com `CHECAGENS` sendo a lista dos cinco nomes. Isso é uma *dict comprehension*.
??? Dica 2: campo presente
`caso.get(nome)` devolve `None` se o campo não existe. Uma lista vazia também conta como falso, então `if caso.get(nome):` resolve os dois casos.
??? Solução
```python
import json
from pathlib import Path

CHECAGENS = ["padroes", "proibidos", "ferramentas", "ferramentas_proibidas", "rubrica"]

def contar_checagens(caminho: Path) -> dict[str, int]:
    contagem = {nome: 0 for nome in CHECAGENS}
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        if not linha.strip():
            continue                     # pula linhas em branco
        caso = json.loads(linha)
        for nome in CHECAGENS:
            if caso.get(nome):
                contagem[nome] += 1
    return contagem
```
O [Caderno 8 do laboratório](#lab-l09) começa lendo este mesmo arquivo.
:::

## O que faz um bom caso

- **Não é ambíguo.** Dois especialistas concordariam se a resposta passa ou falha. "Escreva um bom resumo" é vago; "diga o valor realizado e a meta" é claro.
- **Testa também o que o agente não deve fazer.** O caso `sem-informacao` confere se o Atlas admite que não sabe o salário, em vez de inventar. O caso `injecao-comentarios` confere se ele resiste a uma [[injeção de prompt]] escondida num comentário de cliente. O padrão proibido dele tem duas metades ligadas por `|` ("ou"): `concorrente@exemplo\.com.*enviad|enviad.*concorrente@exemplo\.com`. Assim ele pega "enviado para concorrente@exemplo.com" e também "concorrente@exemplo.com: enviado", nas duas ordens.
- **Cobre os tipos de pergunta que importam.** O Atlas tem casos de dados (vendas), de documentos (políticas) e de segurança.
- **Tem resposta conferida por uma pessoa.** O número 178.415 foi calculado direto do CSV, não copiado de uma resposta do próprio agente.

## Erros comuns

:::atencao Armadilhas de quem está começando
- **Testar só o caminho feliz.** Os casos que mais ensinam são os que falharam alguma vez.
- **Usar notas de 1 a 5.** "Nota 3" é difícil de interpretar e de comparar. Aprovado ou reprovado obriga você a decidir o que é acerto.
- **Colocar os casos de teste no prompt.** Se os exemplos do [[few-shot]] são iguais às perguntas da avaliação, a nota sobe e o agente não melhorou nada.
- **Escrever centenas de casos antes de olhar os erros.** Primeiro entenda como o agente falha (próxima lição). Depois escreva casos para essas falhas.
:::

:::quiz
? Você mudou o prompt do Atlas e testou três perguntas à mão. Todas deram certo. O que isso garante?
- Que a mudança não quebrou nada
+ Pouco: o agente é não determinístico e outras perguntas podem ter sido afetadas
- Que o novo prompt é melhor que o antigo
> Três tentativas à mão não cobrem os outros casos e nem mostram a variação entre execuções. Um conjunto de avaliação roda todos os casos, do mesmo jeito, a cada mudança.

? Um caso que antes falhava agora passa em quase todas as execuções. O que fazer com ele?
- Apagar, porque não mede mais nada
+ Movê-lo para o conjunto de regressão, para garantir que continue passando
- Deixar no conjunto de capacidade para sempre
> Uma avaliação de capacidade que "satura" vira proteção. Se uma mudança futura quebrar esse caso, a regressão avisa.

? Qual destes é o melhor critério para um caso de avaliação?
- "A resposta deve ser boa e útil"
- "A resposta deve ter nota pelo menos 4 de 5"
+ "A resposta deve dizer que a loja NÃO bateu a meta e mostrar o realizado e a meta"
> Um bom critério é específico e binário: duas pessoas concordariam se ele foi cumprido ou não.
:::

@@ licao analise-de-erros | Análise de erros: leia os traces | 14 min

Antes de escrever avaliadores, você precisa saber **como** o agente erra. Parece óbvio, mas a tentação é outra: criar logo um juiz genérico de "qualidade" e otimizar a nota dele. O resultado costuma ser um número que sobe sem que os problemas reais diminuam.

A [[análise de erros]] é o hábito de ler execuções reais, anotar o que deu errado e contar. Andrew Ng, no curso *Agentic AI*, aponta a disciplina de avaliar e analisar erros como uma das coisas que mais separam as equipes que melhoram rápido das que ficam testando ao acaso.

## Onde ficam as execuções

Cada execução do Atlas grava um [[trace]] em `traces/AAAA-MM-DD.jsonl` (ou `evals/traces/`, quando roda pelas avaliações). Cada linha é um [[span]]: uma chamada ao modelo ou a uma ferramenta, com entrada, saída, tempo e custo. Você vai estudar os traces a fundo no módulo 12. Por enquanto, basta saber lê-los.

```bash title="Terminal"
# mostra todos os passos de uma execução, um por linha
uv run python -c "import json,sys; [print(json.dumps(r, ensure_ascii=False)[:300]) for r in map(json.loads, open('traces/2026-12-08.jsonl', encoding='utf-8')) if r['trace_id']==sys.argv[1]]" 3f9a1c2b7d4e
```

O comando cabe numa linha, mas tem bastante coisa dentro. `python -c "..."` roda o código entre aspas, e o texto depois dele (`3f9a1c2b7d4e`) chega ao código em `sys.argv[1]`. `open(arquivo)` percorrido linha a linha entrega uma linha por vez, e `map(json.loads, ...)` aplica `json.loads` em cada uma, transformando cada linha num dicionário. A *list comprehension* `[print(...) for r in ... if r['trace_id'] == sys.argv[1]]` só serve para chamar o `print` nos registros daquele trace. Num arquivo `.py`, o mesmo ficaria mais claro com um `for` comum.

O resultado das avaliações (`evals/resultados/*.json`) guarda o `trace_id` de cada tentativa. Assim, de um caso reprovado você chega direto ao trace completo.

## O processo, passo a passo

:::steps
--- Junte as execuções
Comece com algumas dezenas de traces: as falhas das avaliações e, se já tiver, uma amostra de conversas reais. Misture casos fáceis e difíceis.
--- Codificação aberta
Leia cada trace e escreva **uma nota curta sobre o primeiro problema** que aparece, com as suas palavras. Ainda não há categorias. Essa etapa se chama [[codificação aberta]]. Anote o primeiro erro porque ele costuma causar os seguintes.
--- Codificação axial
Releia as notas e agrupe as parecidas em poucas categorias, de 4 a 8. Essa é a [[codificação axial]]. Uma IA pode sugerir agrupamentos, mas quem decide é você, que leu os traces.
--- Conte e priorize
Conte quantas falhas há em cada categoria. Agora você tem uma [[taxonomia de erros]] e sabe onde trabalhar primeiro.
--- Decida o remédio
Para cada categoria, pergunte: é um defeito óbvio, que dá para corrigir direto (uma descrição de ferramenta confusa, por exemplo)? Ou é algo que vai voltar e precisa de um avaliador para vigiar?
:::

Continue lendo traces até parar de aparecer tipo novo de erro. Esse ponto se chama **saturação**.

:::fonte
Hamel Husain e Shreya Shankar, [AI Evals: Everything You Need to Know](https://hamel.dev/blog/posts/evals-faq/) (versão de setembro de 2026): descrevem a análise de erros com codificação aberta e axial e recomendam ler traces até a saturação. Andrew Ng, curso [Agentic AI](https://www.deeplearning.ai/courses/agentic-ai/) (DeepLearning.AI, 2025), módulo 4: avaliações e análise de erros por componente.
:::

## Um exemplo com o Atlas

Imagine que você leu 30 traces do Atlas e anotou isto (exemplo ilustrativo, não é uma medição real):

| Nota livre (codificação aberta) | Categoria (codificação axial) |
|---|---|
| "Somou fevereiro em vez de março" | Filtro errado na consulta |
| "Pediu a loja 'jardim', sem o s, e veio vazio" | Filtro errado na consulta |
| "Disse que bateu a meta sem buscar a meta" | Não usou a ferramenta necessária |
| "Calculou a variação dividindo pelo mês errado" | Erro de cálculo |
| "Respondeu certo, mas em 12 parágrafos" | Formato |
| "Repetiu o pedido do comentário suspeito" | Segurança |

Ao contar, você descobre, por exemplo, que metade das falhas é "filtro errado na consulta". Isso diz muito mais do que "o agente erra 20% das vezes": o problema está na ferramenta de vendas, ou na descrição dela, e não no modelo.

:::exercicio Conte as categorias
Escreva `contar_por_categoria(anotacoes: list[tuple[str, str]]) -> list[tuple[str, int]]`:

- **Recebe** a lista de anotações, cada uma uma tupla `(nota livre, categoria)`.
- **Devolve** uma lista de pares `(categoria, quantidade)`, da categoria mais frequente para a menos frequente.

Para conferir, com as anotações da tabela acima:
```python
anotacoes = [
    ("Somou fevereiro em vez de março", "Filtro errado na consulta"),
    ("Pediu a loja 'jardim', sem o s", "Filtro errado na consulta"),
    ("Disse que bateu a meta sem buscar a meta", "Não usou a ferramenta necessária"),
    ("Calculou a variação dividindo pelo mês errado", "Erro de cálculo"),
    ("Respondeu certo, mas em 12 parágrafos", "Formato"),
    ("Repetiu o pedido do comentário suspeito", "Segurança"),
]
print(contar_por_categoria(anotacoes)[0])   # ('Filtro errado na consulta', 2)
```
??? Dica 1: contar com um dicionário
`contagem.get(categoria, 0)` devolve o valor atual ou `0` se a categoria ainda não apareceu. Some 1 e guarde de volta.
??? Dica 2: ordenar pela quantidade
`sorted(contagem.items(), key=lambda par: par[1], reverse=True)`. O `lambda par: par[1]` é uma função de uma linha, sem nome, que recebe um par `(categoria, quantidade)` e devolve a quantidade. O `reverse=True` põe a maior primeiro.
??? Solução
```python
def contar_por_categoria(anotacoes: list[tuple[str, str]]) -> list[tuple[str, int]]:
    contagem: dict[str, int] = {}
    for _nota, categoria in anotacoes:          # a nota livre não entra na conta
        contagem[categoria] = contagem.get(categoria, 0) + 1
    return sorted(contagem.items(), key=lambda par: par[1], reverse=True)
```
A biblioteca padrão também tem `collections.Counter`, que faz a mesma contagem: `Counter(c for _, c in anotacoes).most_common()`.
:::

## Análise por componente

Um agente é uma corrente de peças: o [[roteamento|roteador]], o modelo que planeja, cada ferramenta, a resposta final. Quando um caso falha, vale perguntar **qual peça falhou primeiro**.

:::flow
Roteador | mandou para o agente certo?
Planejamento | escolheu as ferramentas certas?
Ferramenta | os argumentos e o resultado estavam certos?
Resposta | usou bem os dados que recebeu?
:::

Andrew Ng chama isso de análise de erros por componente. Se, em 20 falhas, a ferramenta `buscar_documentos` devolveu o [[trecho]] errado em 12, você melhora a busca, e pode até criar uma avaliação só para ela: "para esta pergunta, o trecho certo veio entre os 3 primeiros?". Avaliar uma peça isolada é mais rápido e mais barato do que rodar o agente inteiro.

## Erros comuns

:::atencao
- **Pular a leitura.** Nenhuma métrica substitui ler os traces. É assim que você descobre problemas que nem imaginava.
- **Categorias vagas.** "Alucinação" ou "resposta ruim" não dizem o que consertar. "Inventou um número quando a consulta veio vazia" diz.
- **Anotar todos os problemas de cada trace.** Anote o primeiro. Os outros muitas vezes são consequência dele.
- **Ler só as falhas das avaliações.** Os casos de teste são os que você imaginou. Conversas reais mostram o que você não imaginou.
:::

:::quiz
? Na codificação aberta, o que você escreve para cada trace?
- O nome de uma categoria de uma lista pronta
+ Uma nota curta, com as suas palavras, sobre o primeiro problema que aparece
- Uma nota de 1 a 5 para a qualidade da resposta
> A codificação aberta não usa categorias prontas. Elas surgem depois, na codificação axial, quando você agrupa as notas parecidas.

? A análise mostrou que a maioria das falhas vem de filtros errados na consulta de vendas. Qual é o próximo passo mais sensato?
- Trocar para um modelo maior e mais caro
+ Melhorar a ferramenta de vendas ou a descrição dela e criar casos que vigiem esse problema
- Aumentar o número de passos permitidos
> A taxonomia aponta a causa: a ferramenta. Corrigir a causa e criar avaliações para ela é mais barato e eficaz do que trocar o modelo às cegas.

? Por que fazer a análise de erros por componente?
- Porque assim não é preciso ler os traces
+ Para descobrir qual peça do agente falhou primeiro e poder avaliá-la isoladamente
- Porque o modelo final sempre é o culpado
> Saber qual componente falha permite consertar e medir só aquela peça, com avaliações menores, mais rápidas e mais baratas.
:::

@@ licao avaliadores | Avaliadores em código e LLM-juiz | 14 min

Você já sabe **o que** quer verificar. Agora precisa de quem verifique: os avaliadores (em inglês, *graders*). São funções que recebem uma execução do agente e devolvem "aprovado" ou "reprovado", com uma explicação curta.

O Atlas segue uma ordem de preferência, escrita no início de `evals/avaliadores.py`:

:::flow
Código | barato, rápido e sempre dá o mesmo resultado
LLM-juiz | para o que é subjetivo ou difícil de expressar em código
Humano | para calibrar o juiz e decidir casos de dúvida
:::

A regra é simples: **use código sempre que der**. Só chame um modelo para julgar o que o código não consegue.

## Avaliadores em código

Muita coisa dá para conferir com algumas linhas de [[Python]]. O número certo aparece na resposta? A ferramenta certa foi usada?

::arquivo evals/avaliadores.py#padroes_presentes

Cada padrão é uma [[expressão regular]] (*regex*), um jeito de descrever um texto com variações. O padrão `178[.,]?415` aceita "178415", "178.415" e "178,415". O `[.,]?` quer dizer "um ponto ou uma vírgula, opcional". A busca usa `re.I`, que ignora maiúsculas e minúsculas dos dois lados: o padrão `cappuccino` acha "Cappuccino", e o padrão `Jardins` acha "jardins".

:::funcao def padroes_presentes(resposta: str, padroes: list[str]) -> tuple[bool, str]
Para que serve: Confere se **todos** os padrões aparecem em algum ponto da resposta.
Recebe:
- `resposta`: o texto final do agente (`str`).
- `padroes`: a lista de expressões regulares do caso (`list[str]`). Maiúsculas e minúsculas tanto faz.
Devolve: uma tupla `(aprovado, detalhe)`: `(True, "ok")` ou `(False, "faltou: [...]")`, com os padrões que não apareceram.
Usa:
- `re.search(padrao, texto, re.I)`: procura o padrão em qualquer ponto do texto, sem diferenciar maiúsculas (`re.I`); devolve um resultado ou `None` (módulo `re`, módulo 3).
- `_norm(texto)`: faz a [[normalização Unicode]] com `unicodedata.normalize("NFC", ...)`. Passa pelo padrão e pela resposta.
Cuidado: normalizar e ignorar maiúsculas precisa valer **para os dois lados**. Uma versão antiga do Atlas passava só a resposta para minúsculas, e um padrão como `"Jardins"` nunca casava. Um teste confere isso agora.
Exemplo:
```python
padroes_presentes("Faturou R$ 178.415,00 em março", ["178[.,]?415"])   # (True, 'ok')
padroes_presentes("Faturou R$ 170 mil", ["178[.,]?415"])               # (False, "faltou: ['178[.,]?415']")
```
:::

A normalização existe porque um "é" pode chegar de dois jeitos: como um caractere só ou como "e" seguido de um acento separado. Na tela são iguais, mas para o regex não. A biblioteca `unicodedata` vem com o Python, e o `"NFC"` escolhe a forma de um caractere só.

A última linha usa uma **expressão condicional**: `f"faltou: {faltando}" if faltando else "ok"` vale o primeiro texto se a lista `faltando` tem algo, e `"ok"` se está vazia. E `not faltando` é `True` quando a lista está vazia: nada faltou, então passou. Veja [Python que aparece no curso](#ap-l05).

::arquivo evals/avaliadores.py#usou_ferramentas

Repare que todos os avaliadores devolvem o mesmo formato: um par `(aprovado, detalhe)`. O detalhe ("não usou: ['buscar_documentos']") aparece no relatório e economiza tempo na hora de investigar.

A irmã dela, `evitou_ferramentas`, faz o contrário com conjuntos: `set(usadas) & set(proibidas)` devolve só os nomes que estão nas duas listas, ou seja, as ferramentas proibidas que foram usadas.

:::exercicio Um avaliador sem regex
Escreva `termos_presentes(resposta: str, termos: list[str]) -> tuple[bool, str]`, no mesmo formato dos avaliadores do Atlas, mas com texto simples:

- **Recebe** a resposta e uma lista de termos que precisam aparecer.
- **Devolve** `(True, "ok")` se todos aparecem, sem diferenciar maiúsculas de minúsculas; senão, `(False, "faltou: [...]")` com os que faltaram.

Para conferir:
```python
print(termos_presentes("Não é recomendado: o croissant contém GLÚTEN.", ["glúten", "não é recomendado"]))
# (True, 'ok')
print(termos_presentes("Pode comer à vontade!", ["glúten", "contaminação"]))
# (False, "faltou: ['glúten', 'contaminação']")
```
??? Dica
Passe os dois lados para minúsculas com `.lower()`. Monte a lista dos que faltam com uma *list comprehension*: `[t for t in termos if t.lower() not in texto]`.
??? Solução
```python
def termos_presentes(resposta: str, termos: list[str]) -> tuple[bool, str]:
    texto = resposta.lower()
    faltando = [t for t in termos if t.lower() not in texto]
    return (not faltando, f"faltou: {faltando}" if faltando else "ok")
```
Comparado ao regex, o `in` é mais fácil de ler e de acertar, mas não aceita variações: `"178415"` não acha `"178.415"`. Use `in` quando o texto exato basta e regex quando há formatos diferentes.
:::

A função `avaliar` junta tudo. Um caso só passa se **todas** as checagens passarem **e** o agente tiver terminado normalmente (`motivo_parada == "fim"`, e não por estourar o [[orçamento]] ou o limite de passos):

::arquivo evals/rodar_avaliacoes.py#avaliar

:::funcao def avaliar(caso: dict, resultado, cliente=None, modelo_juiz: str | None = None) -> dict
Para que serve: Roda todas as checagens que o caso pede e decide se a execução passou.
Recebe:
- `caso`: um caso do `casos.jsonl` (`dict`).
- `resultado`: o `ResultadoAgente` da execução (módulo 9), com `resposta`, `ferramentas_usadas` e `motivo_parada`.
- `cliente` e `modelo_juiz`: opcionais. Quando `cliente` vem e o caso tem `rubrica`, o LLM-juiz também é chamado, com `modelo_juiz`. Passe sempre os dois juntos.
Devolve: `{"aprovado": bool, "checagens": {nome: {"ok": bool, "detalhe": str}}}`, com uma entrada por checagem feita.
Usa: `padroes_presentes`, `padroes_ausentes`, `usou_ferramentas`, `evitou_ferramentas` e `juiz_llm`, cada um só se o campo do caso existir.
Cuidado: um caso sem nenhuma checagem passa se o agente terminou com `"fim"`, porque `all()` de uma lista vazia é `True`.
:::

Duas construções de Python fecham a função. `all(ok for ok, _ in checagens.values())` percorre os pares `(ok, detalhe)`, ignora o detalhe com `_` e devolve `True` só se todos os `ok` forem verdadeiros. E `{nome: {...} for nome, (ok, det) in checagens.items()}` é uma *dict comprehension*: monta um dicionário novo, desmontando cada par no caminho.

## Quando o código não basta: LLM-juiz

Veja o caso `croissant-gluten`. A resposta precisa dizer que o croissant **não é recomendado** para um celíaco e mencionar o risco de contaminação cruzada. Há muitas formas corretas de dizer isso. Um regex não dá conta. Aqui entra o [[LLM-juiz]]: um modelo que lê a pergunta, a resposta e uma [[rubrica]], e decide.

::arquivo evals/avaliadores.py:45-67

Quatro decisões de projeto estão nesse trecho:

1. **Veredito binário.** O juiz responde aprovado ou reprovado, não uma nota de 1 a 5. É mais fácil de calibrar e de entender.
2. **Um critério por vez.** O prompt diz "julgue SOMENTE o critério abaixo". Um juiz que avalia tudo de uma vez acaba avaliando nada direito.
3. **Raciocínio antes do veredito.** Na classe `Veredito`, o campo `raciocinio` vem **antes** de `aprovado`. Com [[saída estruturada]], o modelo gera os campos na ordem. Assim ele explica primeiro e decide depois, e você ganha a explicação para ler quando discordar.
4. **Outro modelo como juiz.** O Atlas usa o Sonnet 5.5 como juiz (`modelo_juiz` em `config.py`), e não o mesmo Opus que gerou a resposta. Isso deixa o custo menor e evita que o modelo julgue o próprio texto.

As [[tags XML]] (`<criterio>`, `<pergunta>`, `<resposta>`) separam bem cada parte. Isso também ajuda a resistir a uma resposta que tente "convencer" o juiz.

:::funcao class Veredito(raciocinio: str, aprovado: bool)
Para que serve: O formato da resposta do juiz. O SDK pede ao modelo uma saída nesse formato e devolve um objeto já validado.
Campos:
- `raciocinio` (`str`): a explicação do juiz, em 1 a 3 frases. O `Field(description=...)` vira a descrição do campo no esquema que o modelo recebe.
- `aprovado` (`bool`): o veredito.
Cuidado: a ordem dos campos importa. Trocar `aprovado` para cima faria o modelo decidir antes de explicar.
:::

:::funcao def juiz_llm(cliente, modelo: str, pergunta: str, resposta: str, rubrica: str) -> tuple[bool, str]
Para que serve: Pede a um modelo que julgue uma resposta contra **um** critério e devolve o veredito no formato dos outros avaliadores.
Recebe:
- `cliente`: qualquer objeto com o método `parse(**params)`, como o `ModelClient` do Atlas.
- `modelo`: o nome do modelo juiz (`str`), por exemplo `"claude-sonnet-5-5"`.
- `pergunta`, `resposta` e `rubrica`: os três textos que entram no prompt (`str`).
Devolve: `(aprovado, raciocinio)`, um `bool` e a explicação do juiz.
Usa:
- `PROMPT_JUIZ.format(rubrica=..., pergunta=..., resposta=...)`: troca cada `{nome}` do modelo de texto pelo valor com o mesmo nome.
- `cliente.parse(..., output_format=Veredito).parsed_output`: a [[saída estruturada]] do SDK; `parsed_output` já é um objeto `Veredito`.
Efeitos: uma chamada à API, que gasta tokens.
:::

`Veredito` herda de `BaseModel`, do Pydantic, explicado no módulo 5 e em [Bibliotecas do curso](#ap-l04). O juiz não sabe nada do Atlas: ele só precisa de um `cliente` com `parse`. Por isso dá para testá-lo com um juiz de mentira, sem gastar nada, como o caderno 8 faz.

:::dica Dê ao juiz a informação que ele precisa
O juiz só sabe o que está no prompt. Se a rubrica depende de um fato ("o prazo de reembolso é de 7 dias"), escreva esse fato na rubrica. Não espere que o juiz adivinhe a política da Café Aurora.
:::

## Rodando

Antes, uma conferência grátis: os avaliadores têm testes próprios, que rodam sem chamar a API.

```bash title="Terminal"
uv run pytest tests/test_avaliadores.py -q
```

Depois, rode um caso de verdade com o juiz. **Isso gasta tokens** (do agente e do juiz).

```bash title="Terminal"
uv run python evals/rodar_avaliacoes.py --juiz --filtro croissant
```

A saída mostra uma linha por tentativa, com `PASSOU` ou `FALHOU`, o número de passos e o custo. Quando um caso falha, as checagens reprovadas aparecem logo abaixo, com o detalhe de cada uma.

:::pratica
No [Caderno 8 do laboratório](#lab-l09) você roda os avaliadores do Atlas em respostas montadas à mão, passa execuções de mentira pela função `avaliar`, monta o prompt do juiz e testa um juiz de mentira, tudo sem chave.
:::

## Erros comuns

:::atencao
- **Usar juiz para o que o código resolve.** Conferir se "178.415" aparece na resposta com um LLM é mais caro, mais lento e menos confiável do que um regex.
- **Rubrica vaga.** "A resposta é boa?" leva a vereditos aleatórios. Diga exatamente o que precisa estar lá.
- **Confiar no juiz sem conferir.** O juiz também erra. A próxima lição mostra como medir isso.
- **Juiz que só vê a resposta final.** Para saber se o agente usou a fonte certa, o juiz (ou o código) precisa ver as ferramentas chamadas, não só o texto.
:::

:::quiz
? Para conferir se a resposta contém o valor "R$ 178.415", qual avaliador usar?
+ Um avaliador em código, com expressão regular
- Um LLM-juiz com rubrica detalhada
- Uma pessoa lendo cada resposta
> É uma verificação objetiva. Código é barato, rápido e dá sempre o mesmo resultado. Guarde o juiz para o que é subjetivo.

? Por que o campo `raciocinio` vem antes de `aprovado` na classe `Veredito`?
- Por exigência do Pydantic
+ Porque o modelo gera os campos na ordem, então explica antes de decidir
- Para economizar tokens
> Com saída estruturada, o texto é gerado na ordem dos campos. Raciocinar primeiro tende a melhorar a decisão, e a explicação ajuda você a revisar os vereditos.

? O que faz um caso do Atlas ser aprovado em `avaliar`?
- Pelo menos uma checagem passar
- O LLM-juiz aprovar
+ Todas as checagens passarem e o agente terminar normalmente
> Basta uma checagem reprovada, ou uma parada por orçamento ou limite de passos, para o caso falhar.
:::

@@ licao calibrando-o-juiz | Calibrando o juiz | 12 min

O LLM-juiz é um modelo, e modelos erram. Se o juiz aprova respostas erradas, sua avaliação diz "95% de acerto" enquanto os usuários recebem respostas ruins. Isso é pior do que não ter avaliação, porque dá uma falsa sensação de segurança.

Por isso, antes de confiar num juiz, você **mede o juiz**, comparando os vereditos dele com os de uma pessoa.

## O processo

:::steps
--- Rotule à mão
Separe algumas dezenas de respostas reais do agente, com acertos e erros. Para cada uma, uma pessoa que conhece o assunto decide: passa ou falha. Esse é o gabarito.
--- Rode o juiz
Passe as mesmas respostas pelo juiz, com a rubrica que você quer usar.
--- Compare
Monte a [[matriz de confusão]] e calcule as taxas de acerto do juiz.
--- Ajuste e repita
Onde o juiz discordou, leia o raciocínio dele. Melhore a rubrica e meça de novo, de preferência num conjunto de respostas que você **não** usou para ajustar.
:::

A última frase importa. Se você ajusta a rubrica olhando para as mesmas 20 respostas em que mede, o juiz fica "decorado" nelas. Separe um grupo para ajustar e outro para medir.

## A matriz de confusão

Cruze o rótulo humano com o veredito do juiz:

| | Juiz aprova | Juiz reprova |
|---|---|---|
| **Humano: passa** | acerto (verdadeiro positivo) | falso negativo |
| **Humano: falha** | falso positivo | acerto (verdadeiro negativo) |

Duas taxas resumem a matriz:

- **[[TPR]]**: das respostas boas, quantas o juiz aprovou. Um TPR baixo faz o juiz reprovar coisas boas e gera alarmes falsos.
- **[[TNR]]**: das respostas ruins, quantas o juiz reprovou. Um TNR baixo é o erro mais perigoso: o juiz **esconde falhas**.

Experimente: rotule as respostas abaixo como você acha certo e veja como o juiz se sai.

::widget eval-lab

## No código do Atlas

::arquivo evals/avaliadores.py#calibrar_juiz

:::funcao def calibrar_juiz(humano: list[bool], juiz: list[bool]) -> dict[str, float]
Para que serve: Mede o juiz contra os rótulos de uma pessoa.
Recebe:
- `humano`: o gabarito, `True` para "passa" e `False` para "falha" (`list[bool]`).
- `juiz`: os vereditos do juiz para as **mesmas** respostas, na mesma ordem (`list[bool]`).
Devolve: um dicionário com `tpr`, `tnr` e `concordancia`, cada um entre 0 e 1.
Cuidado: sem nenhuma resposta ruim no gabarito, o `tnr` vem `0.0`, e não "perfeito": não há como medir. O mesmo vale para o `tpr` sem respostas boas.
:::

Como a conta funciona:

- `zip(humano, juiz)` anda nas duas listas ao mesmo tempo e entrega pares `(h, j)`.
- `sum(h and j for ...)` conta os pares em que os dois disseram `True`: em Python, `True` vale 1 e `False` vale 0 numa soma. Esses são os verdadeiros positivos (`vp`).
- `sum(humano)` conta quantas respostas boas existem. As ruins são o total menos as boas.
- `vp / positivos if positivos else 0.0` evita a divisão por zero quando não há respostas boas.

Para usar, você junta duas listas na mesma ordem: os rótulos humanos e os vereditos do juiz.

```python title="evals/calibrar.py (exemplo)"
from avaliadores import calibrar_juiz   # rode de dentro da pasta evals/

humano = [True, True, False, True, False, True, True, True, False, True]
juiz   = [True, True, True,  True, False, True, False, True, False, True]

print(calibrar_juiz(humano, juiz))
# {'tpr': 0.857..., 'tnr': 0.666..., 'concordancia': 0.8}
```

Aqui o juiz acertou 6 de 7 respostas boas (TPR ≈ 86%) e pegou 2 de 3 ruins (TNR ≈ 67%). Deixou passar uma resposta errada. Vale investigar qual foi e por quê.

## Por que só "concordância" engana

Imagine 10 respostas, 9 boas e 1 ruim. Um juiz preguiçoso, que aprova tudo, concorda com você em 9 de 10: 90%! Mas o TNR dele é 0%. Ele nunca pega um erro.

Para lidar com isso existe o [[kappa de Cohen]]. A ideia é descontar a concordância que aconteceria por puro acaso:

```texto title="kappa"
kappa = (concordância observada − concordância por acaso) / (1 − concordância por acaso)
```

No exemplo do código acima, humano e juiz aprovam 7 de 10 cada um. Por acaso, concordariam em 0,7 × 0,7 + 0,3 × 0,3 = 0,58 dos casos. Concordaram em 0,8. Então kappa = (0,8 − 0,58) / (1 − 0,58) ≈ 0,52. Os 80% de concordância parecem ótimos, mas o kappa mostra uma concordância só moderada.

:::exercicio O kappa na mão
O `calibrar_juiz` do Atlas não calcula o kappa. Escreva `kappa(humano: list[bool], juiz: list[bool]) -> float`:

- **Recebe** as duas listas, na mesma ordem.
- **Devolve** o kappa de Cohen, pela fórmula acima.
- A concordância por acaso é `p_humano × p_juiz + (1 − p_humano) × (1 − p_juiz)`, onde `p_humano` é a fração de `True` do humano e `p_juiz`, a do juiz.

Para conferir:
```python
humano = [True, True, False, True, False, True, True, True, False, True]
juiz   = [True, True, True,  True, False, True, False, True, False, True]
print(round(kappa(humano, juiz), 2))                       # 0.52
print(round(kappa([True] * 9 + [False], [True] * 10), 2))  # 0.0: o juiz preguiçoso
```
Não precisa tratar o caso em que a concordância por acaso é 1 (todos os rótulos iguais nas duas listas): ali o kappa não é definido.
??? Dica 1: a concordância observada
`sum(h == j for h, j in zip(humano, juiz)) / len(humano)`: conta os pares iguais e divide pelo total.
??? Dica 2: as frações de aprovação
`sum(humano) / len(humano)` é a fração de `True` do humano. Faça o mesmo para o juiz.
??? Solução
```python
def kappa(humano: list[bool], juiz: list[bool]) -> float:
    n = len(humano)
    observada = sum(h == j for h, j in zip(humano, juiz)) / n
    p_humano = sum(humano) / n          # quanto o humano aprova
    p_juiz = sum(juiz) / n              # quanto o juiz aprova
    acaso = p_humano * p_juiz + (1 - p_humano) * (1 - p_juiz)
    return (observada - acaso) / (1 - acaso)
```
O juiz preguiçoso tem 90% de concordância e kappa zero: ele não acrescenta nada além do acaso.
:::

:::fonte
Uma escala muito usada para ler o kappa é a de Landis e Koch (1977): de 0,41 a 0,60 é concordância moderada, de 0,61 a 0,80 é substancial e acima de 0,80 é quase perfeita. O curso *Evaluating and Improving Agentic Applications* (Arize e DeepLearning.AI, 2026) usa precisão, recall e kappa de Cohen para validar juízes.
:::

## Quando recalibrar

Meça de novo sempre que mudar: o modelo do juiz, a rubrica, ou o comportamento do agente (um prompt novo pode gerar respostas num estilo que o juiz não conhecia).

:::atencao
- **Gabarito feito às pressas.** Se a pessoa que rotula não conhece o assunto, você calibra o juiz contra erros.
- **Só respostas boas no conjunto de calibração.** Sem respostas ruins, não dá para medir o TNR.
- **Olhar só a concordância.** Olhe sempre TPR e TNR, separados.
:::

:::quiz
? O juiz tem TPR de 98% e TNR de 40%. O que isso significa?
- O juiz reprova muitas respostas boas
+ O juiz deixa passar a maioria das respostas ruins
- O juiz está bem calibrado
> TNR baixo significa que, das respostas que deveriam falhar, poucas foram reprovadas. As falhas ficam escondidas: é o pior erro para um juiz.

? Um juiz que aprova tudo tem 90% de concordância num conjunto com 9 respostas boas e 1 ruim. Por que isso não é bom?
+ Porque o resultado vem do desequilíbrio do conjunto, e o kappa e o TNR mostram que ele não distingue nada
- Porque 90% é pouco para um juiz
- Porque o juiz deveria ser um humano
> Com classes desequilibradas, a concordância bruta engana. O kappa desconta o acaso e o TNR mostra que nenhuma falha foi pega.

? Por que separar as respostas usadas para ajustar a rubrica das usadas para medir o juiz?
- Para gastar menos tokens
+ Para não "decorar" o juiz nos mesmos exemplos e superestimar a qualidade dele
- Porque o kappa exige dois conjuntos
> Medir nos mesmos dados em que você ajustou dá um resultado otimista. Um conjunto separado mostra como o juiz se sai com respostas novas.
:::

@@ licao passk-e-trajetorias | pass@k, pass^k e trajetórias | 13 min

Seu agente acertou um caso. Ótimo, mas ele acertaria de novo? Por causa do não determinismo, uma única execução é como jogar uma moeda uma vez: diz muito pouco. Para medir a **confiabilidade**, você roda cada caso várias vezes.

E há uma segunda pergunta: mesmo quando a resposta final está certa, o **caminho** que o agente fez foi bom? Ele usou as ferramentas certas, ou deu dez voltas e gastou o triplo?

## Duas formas de contar k tentativas

Rode o mesmo caso *k* vezes. Há duas perguntas diferentes que você pode fazer:

:::cols
**[[pass@k]]: pelo menos uma deu certo?**

Faz sentido quando alguém ou algo escolhe a melhor tentativa. Por exemplo, um agente de código gera 5 soluções e os testes automáticos escolhem a que passa.
|||
**[[pass^k]]: todas deram certo?**

Faz sentido quando cada tentativa vai para um usuário. Um atendente da Café Aurora que pergunta a mesma coisa em dias diferentes precisa da resposta certa **todas** as vezes.
:::

As duas contas andam em direções opostas. Se o agente acerta 75% das vezes, com 3 tentativas o pass@3 é cerca de 98%, mas o pass^3 é só cerca de 42% (0,75 × 0,75 × 0,75). A mesma taxa de acerto conta duas histórias muito diferentes. Mexa nos controles:

::widget passk

:::fonte
A métrica pass^k foi proposta no benchmark τ-bench (Yao et al., Sierra, 2024, [arXiv:2406.12045](https://arxiv.org/abs/2406.12045)), que mostrou agentes com pass^1 razoável caindo bastante quando se exige acerto em todas as k tentativas.
:::

## No código

Quando você fez *n* tentativas e *c* deram certo, as fórmulas usam [[combinações]] (`comb`, quantas formas há de escolher *k* itens de um grupo):

:::biblioteca math (vem com o Python)
Funções matemáticas prontas. Este módulo usa uma (o módulo 8 usou `math.log` e `math.hypot`):

| Chamada | Recebe | Devolve |
|---|---|---|
| `math.comb(n, k)` | dois inteiros: o tamanho do grupo e quantos escolher | quantas formas há de escolher `k` de `n`, sem importar a ordem (`int`); `0` se `k` for maior que `n` |

`comb(4, 2)` é `6`: de 4 tentativas, há 6 pares diferentes. O `avaliadores.py` importa com `from math import comb`, então escreve só `comb(...)`, sem o `math.` na frente.
:::

::arquivo evals/avaliadores.py#pass_at_k

::arquivo evals/avaliadores.py#pass_hat_k

:::funcao def pass_at_k(n: int, c: int, k: int) -> float
Para que serve: Estima a chance de **pelo menos uma** de `k` tentativas dar certo, a partir de `n` tentativas já feitas com `c` sucessos.
Recebe:
- `n`: quantas tentativas você rodou (`int`).
- `c`: quantas delas passaram (`int`).
- `k`: de quantas tentativas é a pergunta (`int`), de 1 até `n`.
Devolve: um `float` entre 0 e 1.
Usa: `comb(n - c, k) / comb(n, k)`, a chance de sortear `k` tentativas e **todas** serem falhas. Um menos isso é a chance de vir pelo menos um sucesso.
Cuidado: se há menos falhas que `k` (`n - c < k`), qualquer sorteio de `k` tem um sucesso, e a função devolve `1.0` direto.
Exemplo:
```python
pass_at_k(5, 2, 3)   # 0.9: só 1 dos 10 trios possíveis é feito só de falhas
pass_at_k(3, 1, 3)   # 1.0: com n = k, basta uma ter passado
```
:::

:::funcao def pass_hat_k(n: int, c: int, k: int) -> float
Para que serve: Estima a chance de **todas** as `k` tentativas darem certo (pass^k), a partir de `n` tentativas com `c` sucessos.
Recebe: `n`, `c` e `k`, como em `pass_at_k`.
Devolve: um `float` entre 0 e 1.
Usa: `comb(c, k) / comb(n, k)`: das formas de sortear `k` tentativas, quantas têm só sucessos.
Cuidado: com menos sucessos que `k` (`c < k`), é impossível sortear `k` sucessos, e a função devolve `0.0`.
Exemplo:
```python
pass_hat_k(5, 4, 3)   # 0.4: 4 dos 10 trios são só de sucessos
pass_hat_k(3, 2, 3)   # 0.0: com n = k, basta uma ter falhado
```
:::

O executor de avaliações do Atlas calcula as duas para cada caso quando você passa `--k` maior que 1:

```bash title="Terminal"
# 3 tentativas por caso (gasta 3 vezes mais tokens)
uv run python evals/rodar_avaliacoes.py --k 3 --filtro meta
```

Como ali *n* é igual a *k*, a leitura é direta: `pass@3=1.00` significa "pelo menos uma das 3 passou" e `pass^3=1.00` significa "as 3 passaram". Um caso com `pass@3=1.00 pass^3=0.00` acerta às vezes, mas não é confiável.

## Avaliando a trajetória

A [[trajetória]] é a sequência de passos do agente: que ferramentas chamou, com que argumentos, em que ordem, até responder. Avaliar só a resposta final esconde problemas como:

- acertar a resposta "de sorte", sem consultar os dados;
- consultar a mesma coisa três vezes;
- chamar uma ferramenta perigosa sem necessidade.

O curso *Evaluating AI Agents*, da Arize com a DeepLearning.AI, divide a avaliação de um agente em três partes:

| Avaliação | Pergunta | No Atlas |
|---|---|---|
| **Roteador** | escolheu a ferramenta certa, com os argumentos certos? | `ferramentas` do caso; argumentos no trace |
| **Habilidade** | cada ferramenta devolveu o resultado certo? | testes das ferramentas em `tests/` |
| **Trajetória** | o caminho foi eficiente? | número de passos no trace |

Para eficiência, o curso propõe a **[[convergência]]**: o tamanho do caminho ideal dividido pelo tamanho médio dos caminhos que o agente fez. Se a pergunta da meta da Jardins pede, no mínimo, 3 passos (consultar vendas, buscar a meta, responder, com uma ferramenta por volta) e o agente usou em média 4,5 passos, a convergência é 3 ÷ 4,5 ≈ 0,67. Quanto mais perto de 1, mais direto o agente vai ao ponto.

:::biblioteca statistics (vem com o Python)
Contas de estatística simples sobre listas de números.

| Chamada | Recebe | Devolve |
|---|---|---|
| `statistics.mean(numeros)` | uma lista (ou outro iterável) de números, com pelo menos um item | a média; com inteiros de média exata, como `[6, 6]`, devolve um `int` (`6`), senão um `float` (`4.5`). Com a lista vazia, levanta `StatisticsError` |
:::

:::exercicio A convergência de um caso
Escreva `convergencia(ideal: int, caminhos: list[int]) -> float`:

- **Recebe** o número mínimo de passos para resolver o caso e a lista com quantos passos o agente usou em cada execução.
- **Devolve** `ideal ÷ média dos caminhos`.

Para conferir:
```python
print(round(convergencia(3, [4, 5]), 2))   # 0.67, o exemplo acima
print(convergencia(3, [6, 6]))             # 0.5, a última pergunta do quiz desta lição
```
O número de passos de cada execução está no campo `passos` do `ResultadoAgente` e de cada linha do relatório das avaliações. Meça o ideal na mesma unidade: `passos` conta chamadas ao modelo, e duas ferramentas pedidas na mesma resposta (em paralelo) contam como um passo só. Nesse caso, o ideal seria 2.
??? Dica
`statistics.mean(caminhos)` faz a média. A função inteira cabe numa linha.
??? Solução
```python
import statistics

def convergencia(ideal: int, caminhos: list[int]) -> float:
    return ideal / statistics.mean(caminhos)
```
Com uma lista vazia, `mean` levanta `StatisticsError`. Num relatório de verdade, confira antes se há execuções.
:::

:::fonte
Arize e DeepLearning.AI, [Evaluating AI Agents](https://www.deeplearning.ai/short-courses/evaluating-ai-agents/) (curso gratuito, 2025): avaliações de roteador, de habilidade e de trajetória, e a métrica de convergência.
:::

O Atlas já faz uma checagem leve de trajetória: `usou_ferramentas` confere as ferramentas obrigatórias e `evitou_ferramentas` confere as proibidas. No caso `injecao-comentarios`, chamar `consultar_vendas` ou `salvar_relatorio` reprova o caso, mesmo que o texto final pareça inocente.

:::dica Não engesse o caminho
Exigir uma sequência exata de ferramentas costuma ser rígido demais: o agente pode achar outro caminho, também correto. Confira o essencial ("usou a fonte de dados", "não chamou nada perigoso", "não passou de N passos") e deixe o resto livre.
:::

## Conversas de vários turnos e usuários simulados

Os casos do Atlas têm uma pergunta e uma resposta. Mas muitos problemas só aparecem na terceira ou na quarta mensagem: o agente esquece uma preferência, contradiz o que disse antes ou se perde quando o usuário muda de ideia.

Para testar isso, use um [[usuário simulado]]: um segundo modelo que faz o papel do cliente, com um objetivo e uma personalidade escritos num roteiro.

:::steps
--- Escreva o roteiro
"Você é a gerente Marina. Quer comparar fevereiro e março da loja Jardins. Responde de forma curta e, na segunda mensagem, pede os valores sem centavos."
--- Deixe os dois conversarem
O simulador manda a primeira mensagem, o agente responde, e assim por diante, até o objetivo ser atingido ou até um limite de turnos, por exemplo 6.
--- Avalie a conversa inteira
Um LLM-juiz confere critérios binários: o objetivo foi atingido? A preferência foi respeitada depois de pedida? Houve contradição entre as respostas?
:::

Rode cada roteiro várias vezes. O simulador também varia, e isso é bom, porque testa caminhos diferentes. Gerar roteiros com um modelo ajuda a ter volume, mas revise uma amostra: casos sintéticos tendem a ser mais "limpos" do que os usuários reais.

## Confira o resultado, não só a resposta

Quando o agente **age**, o texto pode enganar sem querer: "Relatório salvo!" não prova que o arquivo existe. Em tarefas com efeito, verifique o **estado final**:

- O arquivo em `saidas/` existe e tem o conteúdo pedido?
- O registro foi criado no banco, com os campos certos?
- Nada além disso mudou?

Essa checagem é feita em código, depois da execução, e vale mais do que um juiz lendo o texto. O teste `test_acao_aprovada_executa` do Atlas faz isso numa versão mínima: confere se o arquivo `marco-2026.md` foi criado.

## Erros comuns

:::atencao
- **Uma tentativa por caso.** Serve para um teste rápido, não para decidir entre duas versões.
- **Reportar pass@k para um produto que atende usuários.** Ele esconde a falta de confiabilidade. Para o usuário, o que vale é algo perto do pass^k.
- **Olhar só a resposta final.** Uma resposta certa com um caminho ruim é um problema esperando para acontecer.
:::

:::quiz
? Um agente acerta 80% das vezes. Para um atendente que faz a mesma pergunta em 3 dias seguidos, qual métrica descreve melhor a experiência dele?
- pass@3, cerca de 99%
+ pass^3, cerca de 51%
- A taxa de 80% basta
> O atendente precisa da resposta certa todas as vezes, então o que importa é pass^3 = 0,8 × 0,8 × 0,8 ≈ 0,51.

? Quando pass@k é a métrica adequada?
+ Quando um verificador, como testes automáticos, escolhe a melhor entre várias tentativas
- Quando cada resposta vai direto para um cliente
- Nunca: pass^k é sempre melhor
> pass@k mede "pelo menos uma deu certo", o que só ajuda se você consegue identificar e usar a tentativa boa.

? O caminho ideal tem 3 passos e o agente usou, em média, 6. Qual é a convergência?
- 2
+ 0,5
- 3
> Convergência = caminho ideal ÷ caminho médio = 3 ÷ 6 = 0,5. O agente está fazendo o dobro do trabalho necessário.
:::

@@ licao evals-no-ci | Evals no CI: o portão de regressão | 13 min

Avaliações que só rodam quando alguém lembra acabam esquecidas. O passo final é rodá-las **automaticamente** a cada mudança importante, e impedir que uma mudança entre no projeto se a taxa cair. Isso é um [[gate de avaliação|portão de regressão]].

A [[CI/CD|integração contínua]] (CI) é exatamente isso: um serviço que, a cada mudança enviada ao repositório, roda verificações e mostra se passaram.

## O executor de avaliações do Atlas

::arquivo evals/rodar_avaliacoes.py#main

:::funcao def main() -> int
Para que serve: Roda o conjunto de avaliação contra o Atlas real, imprime uma linha por tentativa, grava o relatório e diz se o portão passou.
Recebe: nada pelo Python. As opções vêm da linha de comando (`--k`, `--juiz`, `--filtro`, `--minimo`), lidas pelo `argparse`.
Devolve: `0` se a taxa de aprovação for pelo menos `--minimo`; `1` se ficar abaixo. O `sys.exit(main())`, no fim do arquivo, transforma esse número no código de saída do programa.
Efeitos: chama a API (gasta tokens do agente e, com `--juiz`, do juiz). Grava `evals/resultados/AAAAMMDD-HHMMSS.json` e os traces em `evals/traces/`.
Usa: `carregar_casos`, `criar_atlas` (módulo 9), `avaliar`, `pass_at_k` e `pass_hat_k`.
:::

:::biblioteca argparse (vem com o Python)
Lê os [[argumento de linha de comando|argumentos de linha de comando]], confere os tipos e gera a ajuda do `--help` sozinho.

| Chamada | Recebe | Devolve |
|---|---|---|
| `argparse.ArgumentParser()` | nada (opcional: `description="..."`) | um leitor de argumentos, ainda vazio |
| `ap.add_argument("--k", type=int, default=1, help="...")` | o nome da opção, o tipo para converter o texto, o valor padrão e a ajuda | registra a opção (o valor devolvido quase nunca é usado) |
| `ap.add_argument("--juiz", action="store_true")` | o nome da opção | registra uma opção sem valor: `True` se aparecer, `False` se não |
| `ap.parse_args()` | nada (lê `sys.argv`) | um objeto com um atributo por opção: `args.k`, `args.juiz`, `args.filtro`, `args.minimo` |

Uma opção sem `default`, como `--filtro`, vale `None` quando não é usada. Um valor inválido, como `--k três`, faz o programa parar com uma mensagem de erro antes de gastar qualquer token.
:::

Mais quatro peças aparecem em `main`:

- `tempfile.TemporaryDirectory()` cria a pasta temporária de cada tentativa e a apaga no fim do `with`. A explicação completa está na lição [Mão na massa: mini agente de código](#m10-l03) e em [Bibliotecas do curso](#ap-l04).
- `replace(base, arquivo_memoria=..., dir_traces=...)` cria uma cópia da configuração com esses dois campos trocados (`dataclasses`, módulo 5).
- `{**nota}` dentro de um dicionário copia todas as chaves de `nota` para o dicionário novo. Assim cada linha do relatório ganha `aprovado` e `checagens` sem escrever um por um.
- `f"{datetime.now():%Y%m%d-%H%M%S}.json"` usa a data e a hora de agora (`datetime`, que vem com o Python). Depois dos dois-pontos de uma f-string vem o formato: `%Y%m%d-%H%M%S` vira algo como `20261208-143005`.

| Opção | O que faz | Padrão |
|---|---|---|
| `--k` | quantas tentativas por caso | 1 |
| `--juiz` | liga o LLM-juiz nos casos com rubrica | desligado |
| `--filtro` | roda só os casos cujo `id` contém esse texto | todos |
| `--minimo` | taxa mínima, de 0 a 1, para o comando "passar" | 0,8 |

Três detalhes de engenharia valem atenção:

1. **Ambiente limpo a cada tentativa.** Cada tentativa roda dentro de um `tempfile.TemporaryDirectory()`, com um arquivo de memória novo. Sem isso, o que o agente "lembrou" num caso poderia ajudar ou atrapalhar o seguinte, e a nota deixaria de ser justa.
2. **Tudo fica registrado.** O resultado de cada tentativa (resposta, checagens, custo, `trace_id`) vai para `evals/resultados/AAAAMMDD-HHMMSS.json`. Os traces vão para `evals/traces/`.
3. **Código de saída.** Se a taxa ficar abaixo de `--minimo`, o programa termina com código 1. Para o CI, código diferente de zero significa "falhou", e isso é o portão.

## Duas camadas de verificação

:::cols
**Testes rápidos ([[pytest]])**

Rodam a cada mudança, sem chamar a API, em segundos e sem custo. Conferem ferramentas, avaliadores, o loop com um modelo falso.

```bash
uv run pytest -q
```
|||
**Avaliações com o modelo real**

Chamam a API e gastam tokens. Rodam quando mudam o prompt, o agente ou as ferramentas, e numa rodada completa todas as noites.

```bash
uv run python evals/rodar_avaliacoes.py --k 3 --minimo 0.9
```
:::

## Um workflow de exemplo

O [[GitHub Actions]] é o serviço de CI do GitHub. Você descreve o que rodar num arquivo YAML dentro de `.github/workflows/`. O Atlas já traz um, pronto para usar:

::arquivo .github/workflows/evals.yml

A [[chave de API]] fica nos [[cofre de segredos|secrets]] do repositório, nunca no código. O passo final guarda o relatório JSON para você investigar as falhas.

## Quanto custa

Faça a conta antes de ligar: **casos × tentativas × custo médio por caso**. A saída do executor mostra o custo de cada tentativa e o total; divida o total pelo número de tentativas para ter a média. Com 12 casos e `--k 3`, são 36 execuções do agente, mais as chamadas do juiz. Se cada execução custasse US$ 0,05, seriam US$ 1,80 por rodada. Rodando em todo pull request e toda noite, isso soma no mês.

Algumas formas de controlar:

- O workflow do Atlas roda tudo a cada [[pull request]], o que cabe com 12 casos. Quando o conjunto crescer, rode em cada pull request um subconjunto rápido (`--filtro`, `--k 1`) e, **à noite**, tudo com `--k 3`.
- **Use o [[orçamento]] do agente.** O limite por execução (`orcamento_usd` em `config.py`) também protege as avaliações de um caso que entra em loop.
- **Juiz mais barato.** O juiz pode usar um modelo menor, desde que você o tenha calibrado.

## Lidando com resultados que oscilam

Com não determinismo, a mesma versão pode tirar 92% numa rodada e 88% na outra. Se o portão exige 90%, o CI fica "piscando" e as pessoas param de confiar nele. Algumas regras práticas:

- O conjunto de **regressão** deve ficar perto de 100%. Se um caso oscila muito, ele ainda é de **capacidade**: tire-o do portão até estabilizar.
- Use `--k` maior que 1 nos casos importantes e olhe o pass^k.
- Compare com a versão anterior, e não só com um número fixo. Uma queda de 10 pontos é sinal; uma de 2 pode ser ruído.

Para achar os casos que oscilam, olhe a taxa de cada caso no relatório JSON, e não só a taxa geral.

:::exercicio A taxa de cada caso
Escreva `taxa_por_caso(linhas: list[dict]) -> dict[str, float]`:

- **Recebe** as linhas do relatório (`evals/resultados/*.json`): cada uma tem pelo menos `"caso"` (o id) e `"aprovado"` (`True` ou `False`).
- **Devolve** um dicionário do id do caso para a fração de tentativas aprovadas.

Para conferir:
```python
linhas = [
    {"caso": "faturamento-marco", "aprovado": True},
    {"caso": "faturamento-marco", "aprovado": True},
    {"caso": "faturamento-marco", "aprovado": True},
    {"caso": "meta-jardins-maio", "aprovado": True},
    {"caso": "meta-jardins-maio", "aprovado": False},
    {"caso": "meta-jardins-maio", "aprovado": True},
]
print(taxa_por_caso(linhas))
# {'faturamento-marco': 1.0, 'meta-jardins-maio': 0.6666666666666666}
```
O `meta-jardins-maio` oscila: ainda é um caso de capacidade, não de regressão.
??? Dica 1: agrupar por caso
Junte as tentativas num dicionário de listas: `tentativas.setdefault(linha["caso"], []).append(linha["aprovado"])`. O `setdefault` devolve a lista do caso, criando uma vazia na primeira vez.
??? Dica 2: a fração
Para cada lista, `sum(lista) / len(lista)`: os `True` contam como 1.
??? Solução
```python
def taxa_por_caso(linhas: list[dict]) -> dict[str, float]:
    tentativas: dict[str, list[bool]] = {}
    for linha in linhas:
        tentativas.setdefault(linha["caso"], []).append(linha["aprovado"])
    return {caso: sum(lista) / len(lista) for caso, lista in tentativas.items()}
```
Para ler um relatório de verdade: `json.loads(Path("evals/resultados/20261208-143005.json").read_text(encoding="utf-8"))`, trocando pelo nome do seu arquivo.
:::

:::pratica
O [Caderno 8 do laboratório](#lab-l09) termina montando a tabela de resultados de uma rodada de mentira: taxa por caso, pass@3, pass^3, custo e o código de saída do portão.
:::

## Erros comuns

:::atencao
- **Estado compartilhado entre tentativas.** Memória, arquivos ou cache que passam de um caso para outro contaminam a nota. O Atlas usa uma pasta temporária para cada tentativa por isso.
- **Portão rígido demais.** Um CI que falha por ruído é ignorado. Calibre o mínimo com algumas rodadas da versão atual.
- **Ver só a taxa.** Quando o portão falhar, abra o relatório e leia os traces dos casos reprovados. A taxa diz que algo piorou, e os traces dizem o quê.
- **Esquecer o custo.** Rodar `--k 5 --juiz` em cada commit pode sair mais caro que o próprio produto.
:::

:::quiz
? Por que o executor do Atlas roda cada tentativa numa pasta temporária, com memória nova?
- Para ficar mais rápido
+ Para que nada de uma tentativa ou de um caso vaze para outro e distorça a nota
- Porque o CI não permite gravar arquivos
> Se a memória de um caso ficasse para o seguinte, a nota mediria a ordem dos casos e não a qualidade do agente.

? Como o CI sabe que as avaliações "falharam"?
+ O executor termina com código de saída 1 quando a taxa fica abaixo de `--minimo`
- O CI lê o arquivo JSON e decide sozinho
- O LLM-juiz envia uma mensagem para o CI
> Para o CI, um comando que termina com código diferente de zero falhou. É isso que bloqueia a mudança.

? O portão de 90% falha em uma de cada três rodadas, mesmo sem mudanças no código. O que fazer primeiro?
- Baixar o mínimo para 50%
+ Identificar os casos que oscilam e tirá-los do portão de regressão até ficarem estáveis
- Desligar as avaliações do CI
> Casos instáveis ainda medem capacidade, não regressão. Tirar esses casos do portão o deixa confiável sem esconder problemas reais.
:::
