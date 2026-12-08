---
id: m02
titulo: O que é um agente
curto: Agentes
linha: fundamentos
resumo: A diferença entre chatbot, workflow e agente, os quatro padrões agênticos, quando um agente não vale a pena e as peças que transformam um modelo em agente.
objetivos:
- Explicar o que é autonomia e situar um sistema na régua que vai da chamada única ao agente autônomo
- Distinguir workflow de agente e escolher o mais simples que resolve
- Reconhecer os quatro padrões agênticos: reflexão, ferramentas, planejamento e multiagente
- Avaliar custo, latência e confiabilidade (pass^k) antes de optar por um agente
- Nomear as peças de um harness e encontrá-las no código do Atlas
---

@@ licao chatbot-agente | De chatbot a agente: autonomia | 20 min

Em 2026, quase todo produto com IA se diz "agente". Para construir bem, você precisa de uma definição que ajude a decidir. A pergunta certa não é "isso é um agente?", e sim "**quem decide o próximo passo: o meu código ou o modelo?**".

## O que um chatbot não consegue fazer

Imagine que a gerente do Café Aurora pergunta: *"Qual loja faturou mais em março e ela bateu a meta?"*

Um chatbot comum manda a pergunta para o [[LLM]] e devolve o texto gerado. Como vimos no módulo 1, o modelo não tem os dados de vendas. No melhor caso ele diz que não sabe. No pior, inventa um número com toda a confiança, uma [[alucinação]].

Uma pessoa resolveria assim:

1. Abre a planilha de vendas e soma março por loja.
2. Vê que a Loja Jardins ficou em primeiro, com R$ 72.952,50.
3. Procura no documento de metas a meta da Jardins: R$ 110.000,00.
4. Compara e responde: ficou abaixo, com cerca de 66% da meta.

Ninguém deu essa receita a ela. Ela **decidiu** cada passo olhando o resultado do passo anterior. É exatamente isso que um [[agente]] faz: o LLM escolhe o próximo passo, usa uma [[ferramenta]], vê o resultado e decide de novo, em loop, até terminar.

:::flow loop
Pergunta | "qual loja faturou mais em março?"
Modelo decide | "preciso somar as vendas por loja"
Ferramenta | o seu código roda o [[SQL]] e devolve a tabela
Modelo decide de novo | "agora preciso da meta da Jardins"
:::

## Autonomia é uma régua, não um interruptor

Andrew Ng sugere tratar "agêntico" como um adjetivo com graus. Em vez de discutir se algo "é ou não é" agente, pergunte **o quanto** ele decide sozinho. Esse é o grau de [[autonomia]]. Arraste a régua e compare os níveis:

::widget autonomia

:::fonte
Andrew Ng, curso *Agentic AI* (DeepLearning.AI, 2025): propõe falar em sistemas "mais ou menos agênticos" e organiza a construção de agentes em níveis de autonomia, do fluxo fixo ao agente que decide tudo.
:::

Repare em três coisas ao mover a régua:

- **A barra código × modelo.** À esquerda, o seu código decide quase tudo. À direita, o modelo decide quase tudo.
- **Previsibilidade cai** conforme a autonomia sobe. Com mais decisões nas mãos do modelo, fica mais difícil saber de antemão o que vai acontecer.
- **Custo e flexibilidade sobem juntos.** Mais autonomia resolve problemas mais abertos, mas gasta mais chamadas ao modelo.

:::analogia
Pense em dois funcionários novos. O primeiro recebe um checklist: "abra a planilha, filtre março, some por loja, copie o maior valor". Ele é previsível, mas trava se a planilha mudar de formato. O segundo recebe um objetivo: "descubra qual loja foi melhor em março e se bateu a meta". Ele resolve casos que o checklist não previa, mas você precisa confiar no julgamento dele e definir limites, como "não apague nada" e "não gaste mais que uma hora". O checklist é um **workflow**; o objetivo com limites é um **agente**.
:::

## O fluxo agêntico: pensar em etapas

Ng usa uma comparação famosa. Pedir a um LLM uma resposta em uma única chamada é como pedir a alguém que escreva uma redação inteira do começo ao fim, **sem nunca apertar a tecla de apagar**. Uma pessoa faria diferente: um esboço, uma pesquisa, um rascunho, uma revisão.

Um fluxo agêntico faz o modelo trabalhar assim, em várias etapas, com chance de corrigir o que fez. É por isso que agentes conseguem tarefas que uma chamada única não consegue, mesmo usando o mesmo modelo.

## O Atlas mistura níveis

Sistemas reais combinam níveis de autonomia. No modo conversa do terminal do Atlas, cada mensagem passa primeiro por um classificador barato. Conversa simples ("bom dia!") recebe uma resposta direta, sem ferramentas. Só perguntas de pesquisa chegam ao agente completo:

::arquivo src/atlas/cli.py:88-93

O roteador é um nível baixo de autonomia: o modelo só escolhe entre dois caminhos que você definiu. O agente (`sessao.perguntar`) é um nível alto: o modelo decide quais ferramentas usar e quando parar. Você vai construir os dois nos módulos 5 e 6.

O `rotear` tem ficha no módulo 1. As outras duas funções do trecho:

:::funcao def responder_conversa(cliente: Cliente, settings: Settings, mensagem: str, tracer: Tracer | None = None) -> str
Para que serve: O caminho barato: responde uma conversa simples com o modelo rápido, sem ferramentas.
Recebe: os mesmos parâmetros do `rotear`: o cliente do modelo, a configuração, a mensagem do usuário (`str`) e, opcionalmente, o tracer.
Devolve: o texto da resposta (`str`), com os blocos de texto juntos.
Usa: `cliente.create(...)` com `settings.modelo_rapido` (o Haiku), esforço `"low"` e um prompt de sistema de uma linha, que pede respostas de até 2 frases.
:::

:::funcao def perguntar(self, pergunta: str) -> ResultadoAgente
Para que serve: Faz uma pergunta ao agente dentro de uma conversa, levando junto o histórico das perguntas anteriores. É um método da classe `Sessao`, em `contexto.py`.
Recebe: a pergunta (`str`).
Devolve: um `ResultadoAgente` (ficha na última lição deste módulo), com `resposta`, `passos`, `custo_usd` e `motivo_parada`.
Efeitos: guarda o histórico atualizado em `self.mensagens`. Se o histórico passar de cerca de 60 mil tokens, resume as mensagens antigas antes de perguntar ([[compactação]], módulo 8).
:::

Na última linha do trecho, a [[f-string]] usa `{r.custo_usd:.4f}`, que mostra o custo com quatro casas decimais, e o `\n` no começo do texto pula uma linha.

## Como a pergunta chega: o comando `atlas`

Esse trecho fica dentro de `main`, a função que roda quando você digita `uv run atlas` no [[terminal]], de dentro de `projeto-atlas/`. O `uv run` é necessário porque o comando `atlas` fica dentro do `.venv`. É o `pyproject.toml` que liga o comando à função, com a linha `atlas = "atlas.cli:main"`. O começo de `main` lê o que você escreveu depois da palavra `atlas`:

::arquivo src/atlas/cli.py:38-43

E as duas últimas linhas do arquivo chamam `main` quando o arquivo é rodado como programa:

::arquivo src/atlas/cli.py:96-97

`if __name__ == "__main__":` só é verdade quando o arquivo é executado diretamente, como em `uv run python -m atlas.cli`. Quando outro arquivo faz `import`, o bloco não roda. As duas bibliotecas do trecho:

:::biblioteca argparse (vem com o Python)
Lê os argumentos digitados no terminal depois do nome do comando, converte os tipos e gera a ajuda (`--help`) sozinho.

| Chamada | Recebe | Devolve |
|---|---|---|
| `argparse.ArgumentParser(description=...)` | o texto que aparece na ajuda | um leitor de argumentos, o *parser* |
| `parser.add_argument("pergunta", nargs="?", help=...)` | um nome sem `--`: um argumento por posição. `nargs="?"` o torna opcional | uma `Action`, que o curso não usa. O efeito é o parser passar a aceitar o argumento |
| `parser.add_argument("--revisar", action="store_true", help=...)` | um nome com `--`: uma opção. `action="store_true"` faz valer `True` quando a opção aparece. Opcionais: `type=int` converte o texto e `default=` dá o padrão | idem |
| `parser.parse_args(argv)` | a lista de textos digitados. Com `None`, lê do terminal (`sys.argv[1:]`) | um `Namespace`: um objeto com um atributo por argumento, como `args.pergunta` e `args.revisar` |
:::

:::biblioteca sys (vem com o Python)
Informações e controles do próprio Python que está rodando.

| Chamada | Recebe | Devolve |
|---|---|---|
| `sys.argv` | nada | a lista de textos do comando: `sys.argv[0]` é o programa e o resto são os argumentos |
| `sys.exit(codigo)` | o [[código de saída]]: `0` para sucesso, outro número para erro | não volta: encerra o programa |
| `sys.executable` | nada | o caminho do Python em uso. O módulo 10 o usa para rodar código num processo separado |
| `sys.path.insert(0, pasta)` | uma posição e uma pasta | `None`. Faz o Python procurar módulos nessa pasta também (as avaliações do módulo 11 usam) |
:::

:::funcao def main(argv: list[str] | None = None) -> int
Para que serve: O ponto de entrada do comando `atlas`: lê os argumentos, monta o agente e escolhe o modo (equipe, pergunta única ou conversa).
Recebe: `argv`, a lista de argumentos (`list[str]`). Com `None`, o padrão, o `argparse` lê o que foi digitado no terminal. Também dá para chamar `main(["qual produto mais vendeu?"])` de outro código, como se a pergunta viesse do terminal (essa chamada usa o modelo de verdade).
Devolve: o código de saída (`int`): `0` quando tudo deu certo. O `sys.exit(main())` repassa esse número ao terminal.
Usa: `Settings.do_ambiente()` e `criar_atlas(...)` para montar o agente; `rotear`, `responder_conversa` e `Sessao.perguntar` no modo conversa.
Efeitos: imprime no terminal. No modo conversa, fica lendo perguntas com `input()` até você digitar `/sair` ou apertar Ctrl+C.
:::

:::exercicio Um comando com argparse
Escreva `ler_argumentos(argv: list[str]) -> argparse.Namespace` para um comando que aceita:

- uma `pergunta` opcional, por posição;
- a opção `--revisar`, que vale `True` quando aparece e `False` quando não;
- a opção `--max-passos`, um número inteiro com padrão `12`.

A função **recebe** a lista de textos digitados depois do comando e **devolve** o `Namespace` com `pergunta`, `revisar` e `max_passos`.

Para conferir: `ler_argumentos(["qual loja vendeu mais?", "--revisar"])` tem `revisar` igual a `True` e `max_passos` igual a `12`; `ler_argumentos([]).pergunta` é `None`; e `ler_argumentos(["--max-passos", "3"]).max_passos` é `3`, já como `int`.
??? Dica 1
Siga a forma das linhas 39 a 43 de `cli.py`. Para o número: `add_argument("--max-passos", type=int, default=12)`.
??? Dica 2
O `argparse` troca o hífen do nome por sublinhado: a opção `--max-passos` vira o atributo `args.max_passos`.
??? Solução
```python
import argparse

def ler_argumentos(argv: list[str]) -> argparse.Namespace:
    """Lê a pergunta e as opções do comando."""
    parser = argparse.ArgumentParser(description="Mini Atlas")
    parser.add_argument("pergunta", nargs="?", help="pergunta única")
    parser.add_argument("--revisar", action="store_true", help="passa a resposta pelo crítico")
    parser.add_argument("--max-passos", type=int, default=12, help="voltas máximas do loop")
    return parser.parse_args(argv)

args = ler_argumentos(["qual loja vendeu mais?", "--revisar"])
print(args.pergunta, args.revisar, args.max_passos)            # qual loja vendeu mais? True 12
print(ler_argumentos([]).pergunta)                             # None
print(ler_argumentos(["--max-passos", "3"]).max_passos + 1)    # 4: já é um int
```
Para ver a ajuda automática, salve num arquivo `mini.py`, acrescente `import sys` e `print(ler_argumentos(sys.argv[1:]))` no fim, e rode `uv run python mini.py --help`.
:::

## Erros comuns

- **Achar que mais autonomia é sempre melhor.** Autonomia é custo e risco. Use o menor nível que resolve.
- **Dar autonomia sem limites.** Um agente sem limite de passos, [[orçamento]] ou aprovação pode entrar em loop, gastar demais ou fazer algo irreversível. Os limites são parte do agente, não um extra.
- **Chamar de agente o que é um prompt.** Uma chamada única com um prompt grande continua sendo uma chamada única. Isso não é ruim: muitas vezes é a melhor solução.

:::quiz
? O que define, na prática, o grau de autonomia de um sistema?
- O tamanho do modelo usado.
+ Quem decide o próximo passo: o seu código ou o modelo.
- A quantidade de ferramentas disponíveis.
> Um sistema com muitas ferramentas pode ter pouca autonomia, se o código decidir quando cada uma é usada. O que importa é quem escolhe o caminho.

? A gerente pergunta "qual loja faturou mais em março?". Por que um chatbot sem ferramentas falha?
- Porque a pergunta é difícil demais para um LLM.
+ Porque o modelo não tem os dados de vendas e não pode buscá-los.
- Porque chatbots só respondem em inglês.
> O problema não é inteligência, é acesso. Um agente resolve porque pode pedir ao seu código que rode uma consulta e então raciocinar sobre o resultado.

? Na comparação de Andrew Ng, a resposta em uma única chamada é como...
- ...um especialista consultando vários livros.
+ ...escrever uma redação inteira sem poder apagar nada.
- ...um time trabalhando em paralelo.
> O modelo gera um token depois do outro e não volta atrás. Fluxos agênticos dão a ele etapas de pesquisa, rascunho e revisão, como uma pessoa faria.
:::

@@ licao workflows-agentes | Workflows × agentes | 20 min

Esta é a distinção mais usada pela indústria, e a que mais economiza dinheiro quando aplicada direito. Saber nomear o que você está construindo ajuda a escolher a solução mais simples que funciona.

## As duas definições

:::conceito Workflow e agente
- **[[Workflow]]**: os LLMs e as ferramentas são chamados por **caminhos definidos no seu código**. Você sabe de antemão quais passos acontecem e em que ordem.
- **[[Agente]]**: o LLM **dirige o próprio processo**. Ele decide quais ferramentas usar, em que ordem e quando parar.
:::

:::fonte
Anthropic, *Building Effective Agents* (dezembro de 2024). As definições e o catálogo de workflows desse texto continuam sendo a referência mais citada em 2026, inclusive no curso *Agentic AI* da DeepLearning.AI.
:::

Os dois partem da mesma peça: um LLM "aumentado", com acesso a ferramentas, busca e memória. A diferença está em **quem monta a sequência de passos**.

## O catálogo de workflows

A Anthropic descreve cinco workflows que aparecem em quase todo sistema de produção. Você vai estudar cada um no módulo 6; por enquanto, conheça os nomes:

| Workflow | Ideia em uma frase |
|---|---|
| [[Encadeamento de prompts]] | A saída de um passo é a entrada do próximo, com checagens no meio. |
| [[Roteamento]] | Um classificador escolhe para onde mandar cada pedido. |
| [[Paralelização]] | Partes independentes rodam ao mesmo tempo, ou a mesma tarefa roda várias vezes para votar. |
| [[Orquestrador]]-trabalhadores | Um modelo divide a tarefa em partes na hora e distribui para outros. |
| [[Avaliador-otimizador]] | Um modelo gera, outro critica, o primeiro revisa, até aprovar. |

Explore cada padrão. Círculos são chamadas ao LLM; quadrados são código seu:

::widget padroes

Compare o último padrão, **Agente**, com os outros: ele é o único em que não há setas fixas entre os passos. O modelo decide o caminho a cada volta.

## Como isso aparece no código

A diferença fica muito clara lado a lado:

:::cols
**Workflow (encadeamento)**

```python
topicos = llm("Liste 3 tópicos...")
rascunho = llm(f"Escreva usando {topicos}")
assert len(rascunho.split()) < 200
final = llm(f"Revise: {rascunho}")
```

Três chamadas, sempre nessa ordem. O `assert` é um [[portão|portão de qualidade]]: o seu código confere o resultado antes de seguir.
|||
**Agente (loop)**

```python
while passos < limite:
    resposta = modelo(historico)
    if resposta.pediu_ferramenta:
        historico += executar(resposta)
        continue
    break  # o modelo decidiu parar
```

O número de voltas e as ferramentas usadas dependem do que o **modelo** decide a cada passo.
:::

O exemplo da esquerda existe no projeto. É a primeira parte de `exemplos/07_workflows.py`:

::arquivo exemplos/07_workflows.py:27-32

Cada passo usa a resposta do anterior dentro de uma [[f-string]]: `f"...tópicos:\n{topicos}"` coloca o texto de `topicos` no prompt, depois de uma quebra de linha. E o `assert condição, "mensagem"` para o programa com essa mensagem se a condição for falsa. A função `llm`, usada em cada passo, fica no começo do mesmo arquivo:

::arquivo exemplos/07_workflows.py#llm

:::funcao def llm(prompt: str, modelo: str = "claude-opus-5-5", esforco: str = "low") -> str
Para que serve: Um atalho para workflows: manda um prompt e devolve só o texto da resposta.
Recebe:
- `prompt`: o texto do pedido (`str`), enviado como uma única mensagem de usuário.
- `modelo` (opcional, padrão `"claude-opus-5-5"`) e `esforco` (opcional, padrão `"low"`): para trocar o modelo ou o esforço num passo específico, como `llm(prompt, esforco="high")`.
Devolve: o texto da resposta (`str`), com os blocos de texto juntos e o raciocínio deixado de fora.
Usa: `client.messages.create(...)` com `max_tokens=2000`, e `"".join(b.text for b in r.content if b.type == "text")` para juntar os textos.
Cuidado: cada chamada é independente, sem histórico. Num workflow, quem leva a informação de um passo para o outro é o seu código.
:::

:::exercicio Um workflow com portão de qualidade
Escreva `email_em_tres_passos(llm: Callable[[str], str], assunto: str) -> str`:

- **Recebe** uma função `llm`, que recebe um prompt e devolve o texto da resposta, e o assunto do e-mail (`str`).
- Faz três chamadas, nesta ordem: pede 3 tópicos sobre o assunto; pede um rascunho de e-mail usando os tópicos; pede a revisão do rascunho.
- Entre o rascunho e a revisão, confere o tamanho: se o rascunho tiver 200 palavras ou mais, levanta `ValueError("rascunho longo demais")`, sem fazer a terceira chamada.
- **Devolve** o texto revisado (`str`).

Receber o `llm` como parâmetro deixa você testar o workflow sem API, com uma função falsa no lugar do modelo. Para conferir:

```python
def llm_falso(prompt: str) -> str:
    return f"[resposta para: {prompt[:24]}]"      # prompt[:24]: os 24 primeiros caracteres

print(email_em_tres_passos(llm_falso, "novo horário de domingo"))
# [resposta para: Revise o e-mail: tom aco]

def llm_prolixo(prompt: str) -> str:
    return "palavra " * 300                       # um texto de 300 palavras

email_em_tres_passos(llm_prolixo, "novo horário")   # ValueError: rascunho longo demais
```
??? Dica 1: passar a saída adiante
Guarde cada resposta numa variável e ponha-a no prompt seguinte com uma f-string, como em `llm(f"Escreva um e-mail de até 120 palavras cobrindo estes tópicos:\n{topicos}")`.
??? Dica 2: o portão
`len(rascunho.split())` conta as palavras. Use `if ...: raise ValueError(...)`. No lugar do `assert` do exemplo, o `raise` é mais seguro: o Python ignora os `assert` quando roda no modo otimizado (`python -O`), e um `raise` sempre vale.
??? Solução
```python
from typing import Callable

def email_em_tres_passos(llm: Callable[[str], str], assunto: str) -> str:
    """Encadeamento: tópicos -> rascunho -> revisão, com um portão no meio."""
    topicos = llm(f"Liste 3 tópicos curtos para um e-mail aos clientes sobre: {assunto}")
    rascunho = llm(f"Escreva um e-mail de até 120 palavras cobrindo estes tópicos:\n{topicos}")
    if len(rascunho.split()) >= 200:
        raise ValueError("rascunho longo demais")   # o portão: para antes de gastar outra chamada
    return llm(f"Revise o e-mail: tom acolhedor, sem erros. Devolva só o e-mail.\n\n{rascunho}")
```
Com a chave configurada, troque o falso pela função `llm` do exemplo 07: `email_em_tres_passos(llm, "novo horário de domingo")`.
:::

## Comparando lado a lado

| | Workflow | Agente |
|---|---|---|
| Quem decide o caminho | O seu código | O modelo |
| Previsibilidade | Alta: dá para testar cada passo | Menor: o caminho muda a cada execução |
| Custo e [[latência]] | Conhecidos de antemão | Variam; costumam ser maiores |
| Quando brilha | Tarefas com passos conhecidos | Problemas abertos, em que o caminho depende do que se descobre |
| No Atlas | `rotear`, `refinar_relatorio` | `Agente.executar` |

O próprio módulo de workflows do Atlas resume a regra no topo do arquivo:

::arquivo src/atlas/workflows.py:1-8

## Sistemas reais são híbridos

Quase nenhum produto é "só workflow" ou "só agente". O Atlas tem as três peças abaixo, embora nem sempre no mesmo caminho: no modo conversa do terminal, o roteador vem antes do agente; com `--revisar` (ou `"revisar": true` na API), o crítico vem depois.

:::flow
Roteador | workflow: conversa ou pesquisa?
Agente | pesquisa com ferramentas, em loop
Crítico | workflow: o relatório atende aos critérios?
Resposta | entregue com fontes
:::

O agente fica só no trecho em que o caminho não pode ser previsto. Antes e depois dele, o código mantém o controle.

:::dica Comece pelo mais simples
A recomendação da Anthropic, de Andrew Ng e da maioria dos times de produção é a mesma: comece com uma chamada única bem feita, com bom contexto. Se não bastar, passe para um workflow. Só use um agente quando o caminho realmente não puder ser previsto, e quando você conseguir medir se ele está funcionando.
:::

## Erros comuns

- **Usar agente para um processo fixo.** Se os passos são sempre os mesmos, um workflow faz o mesmo trabalho com menos custo e mais previsibilidade.
- **Usar workflow para um problema aberto.** Se você começa a escrever dezenas de `if` para prever cada caso, talvez seja hora de deixar o modelo decidir.
- **Adotar um framework antes de entender o padrão.** Frameworks escondem o loop e o prompt. O curso escreve o harness à mão justamente para você entender o que acontece por baixo.

:::quiz
? Qual é a diferença essencial entre workflow e agente?
- Workflows usam modelos menores.
+ No workflow o código define os passos; no agente o modelo decide os passos.
- Agentes não usam ferramentas.
> Os dois podem usar qualquer modelo e qualquer ferramenta. A diferença é quem monta a sequência de passos.

? O Café Aurora quer gerar todo domingo o mesmo resumo semanal, com as mesmas seções. O que você usa?
+ Um workflow: os passos são conhecidos e se repetem.
- Um agente autônomo, para ele decidir as seções.
- Um sistema multiagente, um agente por seção.
> Passos fixos e repetidos são o caso perfeito para workflow: mais barato, mais rápido e fácil de testar.

? No código do workflow de encadeamento, para que serve o `assert` entre os passos?
- Para deixar o código mais rápido.
+ Para o código conferir o resultado antes de seguir: um portão de qualidade.
- Para pedir ao modelo que revise o texto.
> É uma checagem feita pelo seu código, sem gastar tokens. Se o rascunho vier longo demais, o fluxo para antes de gastar mais uma chamada.
:::

@@ licao quatro-padroes | Os 4 padrões agênticos | 14 min

Andrew Ng organizou o mundo dos agentes em quatro padrões de design. Eles funcionam como um vocabulário: quase todo agente que você encontrar, inclusive os mais sofisticados, é uma combinação deles. O Atlas usa os quatro.

:::fonte
Andrew Ng, série *Agentic Design Patterns* (newsletter The Batch, 2024) e curso *Agentic AI* (DeepLearning.AI, 2025). O curso dedica um módulo a cada padrão.
:::

## 1. Reflexão

Na [[reflexão]], o modelo (ou outro modelo) lê uma resposta, aponta problemas e gera uma versão melhor.

:::flow
Rascunho | o modelo escreve uma primeira versão
Crítica | aponta problemas com critérios claros
Revisão | corrige os problemas apontados
:::

**No Atlas:** quando você pede revisão (`--revisar`), um crítico confere se cada número tem fonte e se a resposta começa pela conclusão. É o tema do **módulo 4**.

## 2. Uso de ferramentas

Com [[tool use]], o modelo pede ao seu código que execute uma função: consultar um banco, buscar um documento, calcular, enviar um e-mail. O modelo **nunca executa nada sozinho**; ele só pede, e o seu código decide se executa.

:::flow loop
Modelo | pede consultar_vendas(sql=...)
Seu código | valida e executa a consulta
Resultado | volta para o modelo como mensagem
:::

**No Atlas:** `consultar_vendas`, `buscar_documentos`, `calcular`, `lembrar` e `salvar_relatorio`. É o tema do **módulo 5**.

## 3. Planejamento

No [[planejamento]], o modelo escreve um plano antes de agir: uma lista de passos, muitas vezes em [[JSON]], que depois é executada. O plano é decidido **na hora**, conforme a pergunta. Por isso ele é mais flexível que um workflow fixo.

:::flow
Pergunta | "compare o 1º trimestre das três lojas"
Plano | passo 1: vendas por loja e mês · passo 2: metas · passo 3: comparar
Execução | o código executa cada passo, conferindo o plano
Resposta | síntese dos resultados
:::

**No Atlas:** o prompt `planejador.md` divide uma pergunta ampla em subperguntas independentes. É o tema do **módulo 6**.

## 4. Multiagente

No padrão [[multiagente]], vários agentes com papéis diferentes trabalham juntos. O arranjo mais comum é o [[orquestrador]], que divide o trabalho entre [[subagente|subagentes]]. Cada subagente começa com o contexto limpo, e no fim alguém junta os resultados.

:::flow
Orquestrador | divide em subperguntas
Subagentes | pesquisam em paralelo, cada um com contexto limpo
Sintetizador | junta tudo em uma resposta
:::

**No Atlas:** o arquivo `equipe.py` monta uma pequena equipe de pesquisa. É o tema do **módulo 7**.

## Os quatro lado a lado

| Padrão | Analogia | Maturidade | Onde fica no Atlas |
|---|---|---|---|
| Reflexão | Revisar o texto antes de entregar | Alta: fácil de controlar | `workflows.py` · `refinar_relatorio` |
| Ferramentas | Usar calculadora, planilha e arquivo | Alta: base de todo agente | `tools/` e `agente.py` |
| Planejamento | Fazer uma lista de tarefas antes de começar | Média: planos podem sair errados | `prompts/planejador.md` |
| Multiagente | Dividir um projeto entre colegas | Média: caro e difícil de depurar | `equipe.py` |

A coluna "maturidade" segue a avaliação do próprio Ng: reflexão e ferramentas são técnicas robustas, que funcionam bem com pouca surpresa. Planejamento e multiagente são mais poderosos, mas menos previsíveis.

Veja onde cada padrão mora no projeto:

:::tree
projeto-atlas/
  src/atlas/
    workflows.py        # reflexão: refinar_relatorio()
    agente.py           # ferramentas: o loop do agente
    tools/              # ferramentas: vendas, documentos, utilidades
    prompts/
      critico.md        # reflexão: os critérios do crítico
      planejador.md     # planejamento: divide a pergunta
    equipe.py           # multiagente: orquestrador e subagentes
:::

:::nota2026
Os modelos de 2026 fazem boa parte do planejamento sozinhos, no próprio raciocínio ([[raciocínio adaptativo]]). Muitos agentes de código também mantêm uma lista de tarefas que vão atualizando enquanto trabalham. As fronteiras entre os padrões ficaram menos nítidas, mas os quatro nomes continuam úteis para **desenhar** e **depurar** um sistema: quando algo dá errado, você pergunta em qual padrão foi.
:::

## Erros comuns

- **Começar pelo multiagente.** É o padrão mais caro e mais difícil de depurar. Quase sempre um agente só, com boas ferramentas, resolve.
- **Executar um plano sem conferir.** Um plano gerado pelo modelo é um dado, não uma ordem. O código deve validá-lo (formato, passos permitidos) antes de executar.
- **Reflexão sem critérios.** "Revise e melhore" gera mudanças aleatórias. O módulo 4 mostra como escrever critérios objetivos.

:::quiz
? O Atlas consulta o banco de vendas para descobrir o faturamento de março. Qual padrão é esse?
- Reflexão.
+ Uso de ferramentas.
- Multiagente.
> O modelo pede uma consulta SQL e o seu código a executa. Esse é o padrão de ferramentas, a base de todo agente.

? Segundo Andrew Ng, quais padrões são mais robustos e previsíveis hoje?
+ Reflexão e uso de ferramentas.
- Planejamento e multiagente.
- Os quatro são igualmente previsíveis.
> Reflexão e ferramentas funcionam bem com pouca surpresa. Planejamento e multiagente são mais poderosos, mas os resultados variam mais.

? No padrão de planejamento, o que o seu código deve fazer com o plano gerado pelo modelo?
- Executar cada passo exatamente como veio.
+ Validar o plano (formato e passos permitidos) antes de executar.
- Pedir ao usuário para reescrever o plano.
> O plano é um dado gerado por um modelo, que pode errar. Validar antes de executar evita passos impossíveis ou perigosos.
:::

@@ licao quando-nao-usar | Quando NÃO usar um agente | 12 min

O erro mais caro dos últimos anos foi construir agentes onde uma chamada ou um workflow bastava. Agentes são poderosos, mas cobram três preços: **custo**, **latência** e **confiabilidade**. Esta lição ensina a fazer a conta antes de decidir.

## Preço 1: custo

Lembre do módulo 1: a API não guarda memória, então a cada volta do loop o harness reenvia **tudo**: sistema, ferramentas e o histórico, que só cresce. No simulador do loop, que você vai usar na última lição deste módulo, uma pergunta simples gasta 3 chamadas e mais de 10 mil tokens de entrada somados, contra cerca de 3 mil de uma chamada única.

:::fonte
Anthropic, *How we built our multi-agent research system* (junho de 2025): nos dados da empresa, um agente gasta cerca de 4 vezes mais tokens que uma conversa comum, e um sistema multiagente, cerca de 15 vezes mais.
:::

## Preço 2: latência

Cada volta do loop é uma chamada inteira ao modelo: espera a primeira palavra, gera a resposta, executa a ferramenta, volta. As voltas acontecem **uma depois da outra**. Uma tarefa de 8 passos demora, no mínimo, 8 vezes o tempo de uma chamada. Para um atendimento em que o cliente espera a resposta na tela, isso pode ser demais.

## Preço 3: confiabilidade

Erros se acumulam. Se cada passo dá certo 95% das vezes, uma tarefa de 10 passos só dá certo do começo ao fim em 0,95¹⁰ ≈ **60%** das vezes. Essa conta é simples, e costuma surpreender.

Há também a diferença entre "funcionou na demonstração" e "funciona todo dia". Para medir isso existe o [[pass^k]]: a chance de o agente acertar a mesma tarefa em **todas** as k tentativas. O [[pass@k]] mede a chance de acertar **pelo menos uma vez**. Mexa nos controles:

::widget passk

Um agente que acerta 75% das vezes parece bom. Mas a chance de acertar 3 vezes seguidas é 0,75³ ≈ **42%**. É isso que o cliente sente quando usa o sistema todo dia.

:::fonte
A métrica pass^k foi proposta no benchmark τ-bench (Sierra, 2024) para medir a consistência de agentes. Em 2025 e 2026, ela passou a ser usada em avaliações de agentes por laboratórios e times de produto. O módulo 11 mostra como calculá-la no Atlas.
:::

## Quando o agente vale a pena

Um agente compensa quando **todas** estas condições são verdadeiras:

1. **O caminho não pode ser previsto.** O número de passos e as ferramentas certas dependem do que se descobre no meio.
2. **O valor da tarefa paga o custo.** Uma análise que economiza uma hora de trabalho justifica alguns centavos; uma saudação, não.
3. **Existem boas ferramentas.** O agente só é tão bom quanto as ações que ele pode tomar.
4. **Os erros podem ser detectados e corrigidos.** Há testes, aprovação humana, [[sandbox]] ou um jeito de desfazer.

Use esta sequência de perguntas para decidir:

:::flow
Uma chamada resolve? | use uma chamada, com bom contexto
Os passos são sempre os mesmos? | use um workflow
O caminho depende do que se descobre? | use um agente, com limites
Partes independentes e grandes? | só então, considere multiagente
:::

## Aplicando ao Café Aurora

| Pedido | Melhor solução | Por quê |
|---|---|---|
| "Bom dia, tudo bem?" | Chamada única com modelo barato | Não há o que pesquisar |
| "Classifique este comentário de cliente" | Chamada única com [[saída estruturada]] | Uma decisão, formato fixo |
| "Gere o resumo semanal de vendas" | Workflow | Mesmos passos toda semana |
| "Por que a Loja Praia vendeu menos em abril?" | Agente | Não se sabe de antemão onde está a resposta |

:::atencao A demonstração engana
Um agente que acerta uma pergunta na demonstração pode falhar na mesma pergunta amanhã. Antes de colocar um agente em produção, rode a mesma tarefa várias vezes e meça o pass^k. Se ele for baixo, um workflow talvez seja a escolha melhor.
:::

:::fonte
Os *12-Factor Agents* (HumanLayer, 2025), um guia aberto escrito a partir de conversas com times que colocaram agentes em produção, observam que muitos produtos vendidos como "agentes" são principalmente código determinístico, com chamadas ao LLM só nos pontos certos.
:::

## Erros comuns

- **Escolher agente porque está na moda.** A pergunta é sempre: qual é a solução mais simples que resolve?
- **Medir uma vez só.** Uma execução bem-sucedida não diz nada sobre a confiabilidade. Meça várias.
- **Esquecer a latência.** Um agente pode estar certo e ainda ser inútil se o usuário desistir de esperar.

:::quiz
? Um agente acerta uma tarefa em 80% das tentativas. Qual é, aproximadamente, a chance de acertar 3 vezes seguidas (pass^3)?
- 80%
- 99%
+ 51%
> 0,8 × 0,8 × 0,8 = 0,512. A confiabilidade "todas as vezes" cai rápido, mesmo com uma boa taxa de acerto individual.

? Por que cada volta do loop do agente fica mais cara que a anterior?
- Porque o modelo cobra mais caro a cada chamada.
+ Porque o histórico inteiro é reenviado e ele cresce a cada volta.
- Porque as ferramentas cobram por uso.
> A API não guarda estado. A cada volta vão o sistema, as ferramentas e o histórico, que ganha o pedido de ferramenta e o resultado. O prompt caching (módulo 3) reduz esse custo.

? Qual destes pedidos pede um agente, e não um workflow?
- Traduzir o cardápio para o inglês.
- Gerar o mesmo relatório mensal de vendas.
+ Investigar por que uma loja vendeu menos em abril.
> Na investigação, não se sabe de antemão quais dados consultar. Cada descoberta muda o próximo passo, e esse é o cenário de agente.
:::

@@ licao modelo-harness | Anatomia: modelo + harness | 25 min

Qualquer pessoa pode chamar o mesmo modelo que você. O que diferencia um agente bom de um ruim é quase sempre o código em volta do modelo. Esse código tem nome: **[[harness]]**.

## Agente = modelo + harness

:::conceito A fórmula
**Agente = modelo + harness.** O modelo é o "cérebro" que decide. O harness é todo o resto: o [[loop do agente]], as ferramentas, a montagem do contexto, a memória, os limites, as aprovações e os registros.
:::

:::analogia
"Harness" em inglês é o arreio do cavalo: as rédeas, a sela, os estribos. O cavalo tem a força; o arreio transforma essa força em trabalho útil e seguro. Outra imagem: o modelo é o motor de um carro, e o harness é o volante, o freio, o painel e o cinto de segurança. Um motor potente sem freio não é um carro melhor.
:::

:::fonte
A fórmula aparece no curso *Agent Harness Engineering* (DeepLearning.AI), no texto *The anatomy of an agent harness* (LangChain) e no relato *Harness engineering* (OpenAI), publicados entre 2025 e 2026. Esses textos mostram que, com o mesmo modelo, mudar só o harness pode mudar muito o desempenho de um agente.
:::

## Veja o loop funcionando

Avance o simulador passo a passo. Repare no que o **modelo** faz (decide) e no que o **harness** faz (executa, devolve, registra):

::widget loop-agente

Três coisas para guardar:

- O modelo **pede** ferramentas, com `stop_reason = "tool_use"`. Quem executa é o seu código.
- O histórico **inteiro** volta a cada chamada. Por isso os tokens de entrada se somam.
- O loop termina quando o modelo responde em texto sem pedir ferramenta (`end_turn`), ou quando o harness manda parar.

## As peças do harness

| Peça | O que faz | No Atlas | Módulo |
|---|---|---|---|
| Loop | Chama o modelo, executa ferramentas, repete | `agente.py` | 5 |
| Ferramentas | As ações que o agente pode tomar | `tools/` | 5 |
| Contexto | Decide o que entra na janela a cada chamada | `prompts/`, `contexto.py` | 3 e 8 |
| Memória | Guarda fatos entre conversas | `memoria.py` | 8 |
| Guardrails | Limites de passos e custo, aprovação, dados não confiáveis | `guardrails.py`, `config.py` | 9 |
| Observabilidade | Registra cada chamada: tokens, custo, tempo | `tracing.py` | 12 |
| Avaliações | Mede se o agente acerta | `evals/` | 11 |

:::tree
projeto-atlas/
  src/atlas/
    agente.py           # o loop: o coração do harness
    tools/              # o que o agente pode fazer
    prompts/            # as instruções, versionadas
    contexto.py         # sessão e compactação do histórico
    memoria.py          # memória de longo prazo
    guardrails.py       # orçamento, aprovação, dados externos
    tracing.py          # registros de cada passo
  evals/                # casos de teste do comportamento
:::

## O loop do Atlas

O arquivo do agente começa com a frase que resume o harness:

::arquivo src/atlas/agente.py:1-6

E este é o loop completo. São cerca de 40 linhas, e você vai escrever uma versão sua no módulo 5:

::arquivo src/atlas/agente.py#Agente.executar

Ignore por enquanto as linhas com `tracer`, `span` e `_emitir`: elas só registram e mostram o que acontece (tempo, tokens, custo, texto chegando). O módulo 12 explica.

Leia com calma, procurando as peças do harness:

1. **Limite de passos.** O `for passo in range(...)` usa `max_passos` (12, em `config.py`). Sem isso, um agente confuso giraria para sempre.
2. **Orçamento.** Antes de cada chamada, `orcamento.verificar()` interrompe a execução se o custo passar do limite (US$ 0,50 por execução).
3. **Histórico completo.** A resposta inteira do modelo é guardada, inclusive os pedidos de ferramenta. O modelo precisa dela na próxima volta.
4. **Decisão pelo [[stop_reason]].** O harness lê por que o modelo parou e age de acordo.

| `stop_reason` | Significado | O que o harness faz |
|---|---|---|
| `tool_use` | O modelo pediu ferramentas | Executa, devolve os resultados e volta ao loop |
| `end_turn` | O modelo terminou | Devolve a resposta |
| `max_tokens` | A resposta foi cortada | Avisa e para, sem executar nada pela metade |
| `refusal` | O modelo recusou o pedido | Devolve uma mensagem segura |
| `pause_turn` | Uma ferramenta do servidor pediu mais tempo | Continua o loop |

Além desses, o próprio harness pode encerrar a execução: por orçamento estourado ou por limite de passos. O resultado sempre diz o motivo (`motivo_parada`), o que ajuda muito a depurar.

:::conceito O Python do loop, linha a linha
- `list(historico or [])`: `historico or []` vale a lista vazia quando `historico` é `None`; o `list(...)` faz uma **cópia**, para o loop não mexer na lista de quem chamou.
- `def fim(...)` dentro de `executar`: uma função dentro de outra. Ela enxerga as variáveis de fora (`orcamento`, `trace_id`, `usadas`, `mensagens`), então cada `return fim(...)` monta o resultado com uma linha só.
- `for passo in range(1, self.settings.max_passos + 1)`: conta de 1 até 12. O `range` para **antes** do segundo número, por isso o `+ 1`.
- `try: ... except OrcamentoEstourado as e:` captura só esse erro e o transforma numa resposta educada.
- `"".join(b.text for b in resposta.content if b.type == "text")` junta os textos; `[b for b in resposta.content if b.type == "tool_use"]` monta a lista de pedidos. As duas são *comprehensions*: um `for` com `if`, numa linha.
- `continue` volta direto para o começo do `for`, para a próxima chamada ao modelo.

Mais exemplos de cada construção em [Python que aparece no curso](#ap-l05).
:::

:::funcao def executar(self, pergunta: str, historico: list[dict[str, Any]] | None = None) -> ResultadoAgente
Para que serve: Roda o loop do agente para uma pergunta, da primeira chamada ao modelo até a resposta final ou um limite.
Recebe:
- `pergunta`: o texto do usuário (`str`).
- `historico` (opcional): as mensagens das perguntas anteriores da mesma conversa. Sem ele, a conversa começa do zero.
Devolve: um `ResultadoAgente` (ficha abaixo).
Usa:
- `Orcamento(self.settings.orcamento_usd)` e `orcamento.verificar()`, que levanta `OrcamentoEstourado` quando o gasto chega ao limite (módulo 9).
- `self._chamar_modelo(...)`: a chamada ao modelo, com streaming, ferramentas, cache e registro.
- `self._executar_ferramentas(chamadas)`: executa os pedidos e devolve a lista de `tool_result` (módulo 5).
Levanta: orçamento e limite de passos **não** viram exceção: o motivo volta em `motivo_parada`. Um erro da API que persiste depois das novas tentativas do SDK sobe normalmente.
Efeitos: com uma conversa nova, tira uma "foto" da memória de longo prazo para o prompt de sistema; emite eventos para a tela e grava um registro de cada passo.
:::

:::funcao class ResultadoAgente(resposta: str, motivo_parada: str, passos: int, custo_usd: float, trace_id: str, ferramentas_usadas: list[str], mensagens: list[dict[str, Any]])
Para que serve: Tudo o que uma execução do agente produziu, num objeto só. É uma *dataclass* (biblioteca `dataclasses`, detalhada no módulo 5 e em [Bibliotecas do curso](#ap-l04)), definida no topo de `agente.py`.
Campos:
- `resposta` (`str`): o texto final para o usuário.
- `motivo_parada` (`str`): `"fim"`, `"max_passos"`, `"orcamento"`, `"recusa"` ou `"max_tokens"`.
- `passos` (`int`): quantas chamadas ao modelo foram feitas.
- `custo_usd` (`float`): o gasto da execução, arredondado em 6 casas.
- `trace_id` (`str`): o id do registro, para investigar depois (módulo 12).
- `ferramentas_usadas` (`list[str]`): os nomes das ferramentas pedidas, na ordem.
- `mensagens` (`list[dict[str, Any]]`): o histórico completo, para continuar a conversa.
Exemplo: `r = agente.executar("Faturamento de março?")` e depois `print(r.resposta, r.motivo_parada, r.custo_usd)`.
:::

:::exercicio O loop em 20 linhas
Sem olhar o `agente.py`, escreva `loop(cliente, mensagens, ferramentas, executar, max_passos=5) -> str`:

- **Recebe** o cliente do modelo (com `cliente.messages.create`), a lista `mensagens` com a pergunta, a lista `ferramentas` com os esquemas que vão para o modelo, uma função `executar(nome, entrada)` que devolve um par `(texto, erro)` e o limite de voltas (`int`).
- **Devolve** a resposta final (`str`). A lista `mensagens` cresce durante o loop.
- Em cada volta: chama o modelo com `model="claude-opus-5-5"`, `max_tokens=2000`, `tools=ferramentas` e `messages=mensagens`; guarda a resposta **inteira** no histórico; e decide pelo `stop_reason`:
  - `"tool_use"`: executa cada bloco `tool_use`, junta **todos** os `tool_result` numa única mensagem de usuário e volta ao começo;
  - `"max_tokens"`: não executa nada e devolve o texto seguido de `" [resposta cortada]"`;
  - qualquer outro: devolve o texto.
- Se as voltas acabarem, devolve `"[limite de passos atingido]"`.

Para conferir sem gastar nada, use um cliente de mentira, que devolve respostas montadas à mão:

```python
from anthropic.types import Message, TextBlock, ToolUseBlock, Usage

def resposta(*blocos, stop):            # *blocos junta os blocos numa tupla; stop só por nome
    return Message(id="msg", type="message", role="assistant", model="claude-opus-5-5",
                   content=list(blocos), stop_reason=stop, stop_sequence=None,
                   usage=Usage(input_tokens=100, output_tokens=20))

class ClienteDeMentira:
    def __init__(self, roteiro):
        self.roteiro = list(roteiro)
        self.messages = self            # assim, cliente.messages.create(...) chama o create abaixo
    def create(self, **pedido):
        return self.roteiro.pop(0)      # devolve a próxima resposta do roteiro

roteiro = [
    resposta(ToolUseBlock(type="tool_use", id="toolu_1", name="multiplicar", input={"a": 3, "b": 12.5}), stop="tool_use"),
    resposta(TextBlock(type="text", text="3 cappuccinos custam R$ 37,50."), stop="end_turn"),
]
def executar(nome, entrada):
    return str(entrada["a"] * entrada["b"]), False

mensagens = [{"role": "user", "content": "Quanto custam 3 cappuccinos?"}]
print(loop(ClienteDeMentira(roteiro), mensagens, [], executar))   # 3 cappuccinos custam R$ 37,50.
print([m["role"] for m in mensagens])                             # ['user', 'assistant', 'user', 'assistant']
```
??? Dica 1: a estrutura
Um `for passo in range(1, max_passos + 1):` com a chamada, o `append` da resposta e os `if` dentro. O `return` do limite fica **depois** do `for`, fora dele.
??? Dica 2: o resultado de cada pedido
Para cada bloco com `bloco.type == "tool_use"`: `conteudo, erro = executar(bloco.name, bloco.input)` e depois `{"type": "tool_result", "tool_use_id": bloco.id, "content": conteudo, "is_error": erro}`.
??? Solução
```python
from typing import Callable

def loop(cliente, mensagens: list[dict], ferramentas: list[dict],
         executar: Callable[[str, dict], tuple[str, bool]], max_passos: int = 5) -> str:
    """Chama o modelo, executa o que ele pedir e repete até ele terminar."""
    for passo in range(1, max_passos + 1):
        resposta = cliente.messages.create(model="claude-opus-5-5", max_tokens=2000,
                                           tools=ferramentas, messages=mensagens)
        mensagens.append({"role": "assistant", "content": resposta.content})   # a resposta inteira
        texto = "".join(b.text for b in resposta.content if b.type == "text")
        if resposta.stop_reason == "tool_use":
            resultados = []
            for bloco in resposta.content:
                if bloco.type == "tool_use":
                    conteudo, erro = executar(bloco.name, bloco.input)
                    resultados.append({"type": "tool_result", "tool_use_id": bloco.id,
                                       "content": conteudo, "is_error": erro})
            mensagens.append({"role": "user", "content": resultados})          # todos juntos
            continue
        if resposta.stop_reason == "max_tokens":
            return texto + " [resposta cortada]"                               # não executa nada
        return texto
    return "[limite de passos atingido]"
```
Com a chave configurada, troque o cliente de mentira por `anthropic.Anthropic()` e use a lista `FERRAMENTAS` e a função `executar` do exemplo 05 (módulo 5).
:::

:::pratica
O [Caderno 2 do laboratório](#lab-l03) constrói este loop em partes, com testes: primeiro separar os pedidos de ferramenta, depois montar o `tool_result`, depois o loop inteiro, vendo o histórico crescer a cada chamada. No fim, ele roda o `Agente.executar` do Atlas com respostas roteirizadas e a ferramenta de SQL de verdade, sem chave.
:::

:::nota2026
Em 2026, "harness engineering" virou uma disciplina com nome próprio. Os times tratam o harness como o produto: é nele que ficam as decisões de contexto, segurança e custo. Também surgiram os agentes gerenciados, em que o provedor hospeda o loop e a sandbox para você. Eles reduzem o código que você mantém, mas as peças continuam as mesmas, e entendê-las é o que permite configurá-las bem.
:::

## Erros comuns

- **Deixar o modelo executar direto.** Toda ação passa pelo seu código, que valida a entrada, aplica limites e pede aprovação quando preciso.
- **Loop sem limite.** Sempre defina passos máximos e orçamento. "O modelo vai parar sozinho" não é uma garantia.
- **Não registrar nada.** Sem registros de cada passo, você não descobre por que o agente errou. O módulo 12 trata disso.

:::quiz
? Na fórmula "agente = modelo + harness", o que é o harness?
- O modelo de linguagem em si.
+ Todo o código em volta do modelo: loop, ferramentas, contexto, limites e registros.
- A interface gráfica do produto.
> O modelo decide; o harness executa, limita, registra e protege. É no harness que você tem controle.

? O modelo devolve `stop_reason = "tool_use"`. O que o harness do Atlas faz?
- Encerra e mostra a resposta ao usuário.
+ Executa as ferramentas pedidas, devolve os resultados e chama o modelo de novo.
- Pede ao modelo para executar a ferramenta.
> O modelo só pede. O harness executa, anexa os resultados ao histórico e continua o loop.

? Por que o loop do Atlas tem `max_passos` e um orçamento?
- Porque a API exige esses parâmetros.
+ Para o agente não girar para sempre nem gastar além do limite, mesmo quando se confunde.
- Para deixar as respostas mais curtas.
> São limites de segurança do harness. Um agente confuso pode repetir passos indefinidamente; os limites garantem que ele pare e diga o motivo.
:::
