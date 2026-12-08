---
id: m18
titulo: AgentOps: operar agentes em produção
curto: AgentOps
linha: operacoes
resumo: Um agente em produção atende muita gente ao mesmo tempo, erra de formas novas e muda toda semana. Este módulo dá ao Atlas o que falta para ser operado. Estado que sobrevive a reinícios, depuração com viagem no tempo, isolamento entre usuários, um painel feito dos próprios logs, aprovação humana que espera horas e um jeito de saber exatamente o que está rodando.
objetivos:
- Guardar o estado de cada conversa em checkpoints e retomá-la depois de um reinício
- Depurar uma execução que falhou voltando ao estado anterior e rodando de novo
- Isolar o estado de usuários simultâneos com travas e controle otimista
- Montar um painel de monitoramento, com metas e alertas, a partir de logs estruturados
- Implementar aprovação humana assíncrona, com pausa e retomada
- Versionar o sistema agêntico inteiro com git e uv e publicá-lo em contêiner
---

@@ licao estado-e-checkpoints | Estado persistente: a conversa que sobrevive ao reinício | 15 min

Abra o `api.py` do Atlas e procure a linha `sessoes: dict[str, Sessao] = {}`. O comentário em cima dela é honesto: "este dicionário some quando o processo reinicia". O [módulo 14](#m14-l02) avisou do problema, e o [módulo 15](#m15-l05) deixou "sessões persistentes" como ideia para depois. Agora é depois.

[[AgentOps]] é o nome das práticas para operar agentes em produção. Quase todas dependem de uma só: **o estado do agente precisa morar fora do processo**. Sem isso, um deploy apaga as conversas, duas cópias do servidor não se entendem, uma aprovação não pode esperar uma hora, e uma falha não pode ser investigada depois.

## O que é o estado de um agente

No Atlas, o estado de uma conversa é a lista `mensagens`: tudo o que o usuário disse, tudo o que o modelo respondeu, cada pedido de ferramenta e cada resultado. É essa lista que o loop reenvia a cada passo. Quem tem a lista consegue continuar a conversa de onde ela parou.

:::flow
Processo | o programa rodando; some no reinício
Estado | a lista de mensagens de cada conversa
Banco | onde o estado fica guardado: sobrevive ao processo
:::

A ideia do [[checkpoint]] é tirar uma foto do estado em pontos seguros e guardá-la num banco. O Atlas tira uma foto **ao fim de cada turno**, quando a pergunta foi respondida e nenhuma ferramenta ficou pela metade. Uma resposta cortada pelo limite de tokens (`max_tokens`) não vira checkpoint, porque pode terminar num pedido de ferramenta sem resultado.

:::analogia
É o prontuário de um hospital. O médico de plantão muda a cada turno, e nenhum deles guarda de cabeça o histórico de todos os pacientes. Quem chega lê o prontuário e continua o tratamento. O processo do servidor é o médico; o banco de checkpoints é o prontuário.
:::

## O banco de checkpoints

:::biblioteca sqlite3 (vem com o Python)
Banco de dados SQL guardado num único arquivo, sem servidor. Apareceu no módulo 3; aqui, guarda os checkpoints.

| Chamada | Recebe | Devolve |
|---|---|---|
| `sqlite3.connect(arquivo, timeout=10)` | o caminho do banco e quantos segundos esperar se outro processo estiver gravando | uma conexão |
| `con.execute(sql, valores)` | o SQL com `?` e uma tupla de valores | um cursor; `.fetchone()` e `.fetchall()` leem o resultado |
| `with con:` | — | confirma a gravação no fim do bloco, ou desfaz tudo se der erro |
| `contextlib.closing(con)` | uma conexão | um bloco `with` que fecha a conexão ao sair |
| `sqlite3.IntegrityError` | — | o erro que o banco levanta quando uma gravação viola uma regra, como uma chave primária repetida |
:::


::arquivo src/atlas/checkpoints.py#Checkpoints

:::funcao class Checkpoints(arquivo: Path)
Para que serve: Guarda, num banco [[SQLite]], uma foto do histórico de cada conversa a cada turno. Só acrescenta: nenhum método edita ou apaga uma foto.
Campos:
- `arquivo` (`Path`): o arquivo do banco. É criado, com a tabela, se não existir.
Métodos:
- `salvar(conversa_id, numero, mensagens, *, pergunta, motivo_parada, custo_usd, trace_id) -> Checkpoint`: grava a foto de número `numero`. Levanta `ConflitoDeEstado` se esse número já existir.
- `carregar(conversa_id, numero=None) -> Checkpoint | None`: a foto pedida ou, sem número, a mais recente.
- `listar(conversa_id) -> list[Checkpoint]`: todas as fotos, da mais antiga à mais nova.
- `bifurcar(conversa_id, numero, nova_conversa_id) -> int`: copia as fotos de 1 até `numero` para uma conversa nova.
- `trava(conversa_id) -> threading.Lock`: uma trava por conversa (lição 3).
Exemplo:
```python
from pathlib import Path
from atlas.checkpoints import Checkpoints

cps = Checkpoints(Path("saidas/estado.db"))
cps.salvar("ana/1", 1, [{"role": "user", "content": "oi"}], pergunta="oi")
cps.carregar("ana/1").mensagens   # [{'role': 'user', 'content': 'oi'}]
```
:::

A tabela tem uma linha por (conversa, número do turno). Além das mensagens, cada linha guarda a pergunta daquele turno, o motivo de parada, o custo e o `trace_id`, que liga a foto ao [[trace]] do módulo 12.

Três decisões desse arquivo merecem atenção:

- **Só acrescenta.** Não existe método para alterar uma foto. O histórico de checkpoints é a memória do que aconteceu de verdade, e é o que torna a depuração da próxima lição confiável.
- **Uma conexão por operação.** `_conectar()` abre uma conexão nova a cada chamada, e o `with closing(...) as con, con:` garante duas coisas: o `con` de dentro confirma a gravação (ou desfaz tudo, se der erro), e o `closing` fecha a conexão no fim. Conexões do `sqlite3` não devem ser divididas entre linhas de execução.
- **A chave primária é (conversa, número).** O banco recusa duas fotos com o mesmo número na mesma conversa. Parece um detalhe; na lição 3, é o que impede dois servidores de sobrescreverem o trabalho um do outro.

### De objetos do SDK para JSON

Há um obstáculo prático. A lista de mensagens mistura dois tipos de coisa: dicionários, que o Atlas monta, e objetos do SDK, que a API devolve. Um banco só guarda texto.

::arquivo src/atlas/checkpoints.py#serializar

Os objetos do SDK são modelos do [[Pydantic]], e `model_dump(mode="json")` transforma cada um num dicionário comum. Na volta, não é preciso reconstruir os objetos: a API aceita os dois formatos, e a função `_campo`, do módulo 8, já lê os dois. Um histórico carregado do banco funciona em `Agente.executar` como o original.

## A sessão durável

A `Sessao` do módulo 8 guarda o histórico em memória. A `SessaoDuravel` tem a mesma forma de uso, com o histórico no banco:

::arquivo src/atlas/checkpoints.py#SessaoDuravel

:::funcao def perguntar(self, pergunta: str) -> ResultadoAgente
Para que serve: Faz uma pergunta numa conversa cujo histórico mora no banco.
Recebe: `pergunta` (`str`).
Devolve: o mesmo `ResultadoAgente` de `Agente.executar`.
Usa:
- `self.checkpoints.carregar(self.conversa_id)` para ler a última foto.
- `Sessao(...)`, do módulo 8, que cuida da compactação quando o histórico cresce.
- `self.checkpoints.salvar(...)`, com o número seguinte.
Efeitos: grava um checkpoint novo se o turno terminar.
Cuidado: a ordem é carregar, rodar, salvar. Se o agente quebrar no meio (a rede caiu, o processo morreu), **nada é gravado**, e a conversa continua no estado de antes da pergunta. Ninguém vê meia resposta guardada como se fosse inteira.
:::

Repare que a `SessaoDuravel` não guarda as mensagens em nenhum atributo. Cada pergunta lê o banco, roda e grava. Um objeto assim pode ser criado e jogado fora a cada pedido, em qualquer cópia do servidor. O nome técnico é servidor **sem estado**: o estado existe, só não mora nele.

O teste abaixo simula um reinício: o segundo trecho usa outro agente e outro objeto `Checkpoints`, e só o arquivo é o mesmo.

::arquivo tests/test_checkpoints.py#test_conversa_sobrevive_a_um_reinicio

## Um checkpoint por turno, ou por passo?

O Atlas salva ao fim de cada **turno**. Isso cobre o caso mais comum: a conversa continua amanhã, ou em outro servidor. Não cobre a queda **no meio** de um turno longo. Se o processo morre no passo 30 de 40, a foto mais recente é a de antes da pergunta, e os 30 passos são refeitos.

| Granularidade | O que sobrevive a uma queda | Custo |
|---|---|---|
| Por turno (o Atlas) | todas as perguntas já respondidas | uma gravação por pergunta |
| Por passo do loop | também o trabalho feito dentro da pergunta atual | uma gravação por chamada ao modelo, e cuidado com ações repetidas |

Para tarefas de segundos, por turno basta. Para agentes que trabalham por minutos ou horas, o checkpoint precisa ser por passo. É a [[execução durável]] do módulo 14, e é o que os frameworks entregam pronto.

:::conceito O mesmo desenho no LangGraph
O LangGraph, o framework de agentes mais usado para esse fim, organiza o agente como um grafo de nós e salva um checkpoint **depois de cada nó**. As peças têm os mesmos papéis das do Atlas:

| No Atlas | No LangGraph |
|---|---|
| `Checkpoints(arquivo)` | um *checkpointer*, como o `SqliteSaver` ou o `PostgresSaver` |
| `conversa_id` | `thread_id`, passado em `{"configurable": {"thread_id": "..."}}` |
| `carregar(conversa_id)` | `app.get_state(config)` |
| `listar(conversa_id)` | `app.get_state_history(config)` |

```python title="checkpoints no LangGraph (exemplo)"
from langgraph.checkpoint.sqlite import SqliteSaver

with SqliteSaver.from_conn_string("estado.db") as salvador:
    app = grafo.compile(checkpointer=salvador)             # `grafo` é o StateGraph do seu agente
    ana = {"configurable": {"thread_id": "ana-1"}}
    app.invoke({"passos": [], "total": 0}, ana)            # roda e salva um checkpoint por nó
    print(app.get_state(ana).values)                       # o estado mais recente dessa conversa
```

O exemplo foi rodado com o LangGraph 1.2. Em produção, troque o SQLite por [[Postgres]]. O conceito é o que importa: com um identificador de conversa e um lugar para guardar as fotos, o processo pode morrer à vontade.
:::

## Erros comuns

- **Guardar segredos no estado.** O histórico vai para um banco, e bancos têm cópias de segurança. Tokens e senhas nunca devem entrar nas mensagens. Dados pessoais no estado seguem a política de retenção do módulo 14.
- **Checkpoint no meio de um par.** Uma foto tirada entre o `tool_use` e o `tool_result` não serve para continuar: a API recusa um pedido de ferramenta sem resposta. Salve em pontos consistentes.
- **Estado que cresce sem limite.** Cada foto tem o histórico inteiro. Para conversas longas, a compactação do módulo 8 limita o tamanho, e uma política de retenção apaga conversas antigas.
- **Ação repetida na retomada.** Se o turno enviou um e-mail e caiu antes de salvar, a retomada envia de novo. Ações com efeito colateral precisam ser [[idempotência|idempotentes]] ou registradas antes de executar.

:::exercicio Quanto custou a conversa?
Cada checkpoint guarda o custo do seu turno. Escreva `custo_da_conversa(checkpoints, conversa_id)`:

- **Recebe** um objeto `Checkpoints` e o id de uma conversa.
- **Devolve** um `dict` com `turnos` (quantos checkpoints há) e `custo_usd` (a soma dos custos, arredondada a 6 casas). Uma conversa que não existe devolve `{"turnos": 0, "custo_usd": 0.0}`.

Para conferir, salve dois checkpoints à mão, com `custo_usd=0.02` e `custo_usd=0.035`: o resultado é `{'turnos': 2, 'custo_usd': 0.055}`.
??? Dica
`checkpoints.listar(conversa_id)` devolve a lista de fotos, e cada uma tem o atributo `custo_usd`. `sum(... for cp in lista)` soma. Uma lista vazia soma o inteiro `0`; passe o resultado por `float(...)` para devolver sempre `0.0`.
??? Solução
```python
import tempfile
from pathlib import Path

from atlas.checkpoints import Checkpoints


def custo_da_conversa(checkpoints: Checkpoints, conversa_id: str) -> dict:
    fotos = checkpoints.listar(conversa_id)
    return {"turnos": len(fotos), "custo_usd": round(float(sum(cp.custo_usd for cp in fotos)), 6)}


cps = Checkpoints(Path(tempfile.mkdtemp()) / "estado.db")     # um banco numa pasta temporária
cps.salvar("ana/1", 1, [{"role": "user", "content": "oi"}], custo_usd=0.02)
cps.salvar("ana/1", 2, [{"role": "user", "content": "oi"}], custo_usd=0.035)
print(custo_da_conversa(cps, "ana/1"))     # {'turnos': 2, 'custo_usd': 0.055}
print(custo_da_conversa(cps, "bia/1"))     # {'turnos': 0, 'custo_usd': 0.0}
```
É a base de uma cobrança por conversa, ou de um alerta para conversas que ficaram caras demais.
:::

:::quiz
? Por que a `SessaoDuravel` lê o histórico do banco a cada pergunta, em vez de guardá-lo num atributo?
- Porque ler do banco é mais rápido que ler da memória.
+ Para o servidor não depender da própria memória: qualquer cópia, a qualquer momento, consegue continuar a conversa.
- Porque o SQLite não permite guardar listas.
> O estado existe, só não mora no processo. É o que permite reiniciar o servidor e rodar várias cópias sem perder conversas.

? O agente quebrou no meio de um turno. O que há no banco de checkpoints depois disso?
- Uma foto pela metade, com as mensagens até o ponto da falha.
+ O mesmo que havia antes da pergunta: o checkpoint só é gravado quando o turno termina.
- Nada: uma falha apaga a conversa inteira.
> Carregar, rodar, salvar. Uma falha no meio não deixa estado inconsistente; deixa o estado anterior.

? Quando vale salvar um checkpoint a cada passo do loop, e não só a cada turno?
- Sempre: mais checkpoints é sempre melhor.
+ Quando um turno pode levar minutos ou horas, e refazer tudo depois de uma queda sairia caro.
- Nunca: checkpoints por passo não funcionam com ferramentas.
> Para respostas de segundos, refazer o turno é mais simples. Para tarefas longas, perder o trabalho de dezenas de passos justifica o custo e o cuidado extra.
:::

@@ licao viagem-no-tempo | Depurando uma falha com viagem no tempo | 14 min

Um usuário reclama: "ontem o Atlas me deu uma resposta sem sentido". Com um programa comum, você pega a mesma entrada, roda de novo e vê o erro. Com um agente, isso não funciona por dois motivos. A resposta dependia de **toda a conversa até ali**, que você não tem. E o agente não é [[determinístico]]: mesmo com tudo igual, ele pode seguir outro caminho.

O trace do módulo 12 mostra **o que** aconteceu. Falta poder **voltar** àquele ponto e experimentar. É para isso que servem os checkpoints da lição anterior: cada foto é um lugar para onde se pode voltar. A técnica se chama [[viagem no tempo]].

## Os três movimentos

:::flow
Olhar | ler o histórico salvo, passo a passo
Voltar | carregar o estado de antes da falha
Rodar de novo | a mesma pergunta, com a peça consertada
:::

### 1. Olhar: a linha do tempo

::arquivo src/atlas/checkpoints.py#linha_do_tempo

A função transforma o histórico de um checkpoint numa lista de linhas curtas, uma por acontecimento. Para uma conversa em que o agente tentou dividir por zero, sai algo assim:

```texto
usuário: Vamos falar da loja Centro.
agente: Anotado: loja Centro.
usuário: Divida 10 por 0.
  -> calcular({"expressao": "10/0"})
  <- [ERRO] Erro ao executar calcular: ZeroDivisionError: division by zero
agente: Não consegui calcular.
```

É o primeiro lugar em que se olha. Em uma tela, dá para ver em que passo a ferramenta devolveu erro, com que argumentos, e o que o modelo fez em seguida.

### 2. Voltar e rodar de novo

::arquivo src/atlas/checkpoints.py#reexecutar

:::funcao def reexecutar(agente: Agente, checkpoints: Checkpoints, conversa_id: str, numero: int) -> ResultadoAgente
Para que serve: Roda de novo o turno `numero` de uma conversa, partindo exatamente do estado que existia antes dele.
Recebe:
- `agente`: o agente que vai rodar. Pode ser o mesmo, ou um com uma peça trocada: outra versão do prompt, uma ferramenta consertada, outro modelo.
- `checkpoints` e `conversa_id`: onde está a conversa.
- `numero`: o turno a refazer (1 é o primeiro).
Devolve: um `ResultadoAgente` novo.
Levanta: `LookupError` se o checkpoint não existir.
Efeitos: **nenhum no banco**. A conversa original fica como estava.
Usa: `agente.executar(pergunta, historico=...)`, com a pergunta guardada no checkpoint do turno e o histórico do checkpoint anterior.
:::

O truque está em qual estado carregar. Para refazer o turno 2, a função usa as mensagens do checkpoint **1** (o estado logo antes) e a pergunta guardada no checkpoint **2**. O agente recebe o histórico que tinha na hora (a foto da memória de longo prazo não fica no checkpoint: o agente lê a memória atual), e você decide o que muda.

O teste do projeto monta a história inteira: uma conversa de dois turnos em que o segundo falha, e uma reexecução com outro agente.

::arquivo tests/test_checkpoints.py#test_viagem_no_tempo_reexecuta_com_o_estado_antigo

### 3. Bifurcar: seguir por outro caminho

Às vezes você não quer só refazer um turno, e sim continuar a conversa a partir dali, de outro jeito. `bifurcar` copia as fotos de 1 até o ponto escolhido para uma conversa **nova**:

```python title="bifurcando uma conversa (de dentro de projeto-atlas/)"
cps.bifurcar("ana/1", 1, "ana/1-investigacao")      # copia só o turno 1
investigacao = SessaoDuravel(agente, cps, "ana/1-investigacao")
investigacao.perguntar("Divida 10 por 2.")          # segue por outro caminho; "ana/1" não muda
```

A conversa original nunca é alterada. É a mesma ideia de um *branch* no [[git]]: o histórico é imutável, e experimentar cria uma linha nova.

## Um roteiro de depuração

Com as três peças, a investigação de uma falha vira um procedimento:

:::steps
--- Ache a conversa e o turno
A reclamação traz um horário ou um `trace_id`. O checkpoint guarda o `trace_id` de cada turno; o painel da lição 4 lista as cinco execuções mais lentas, com o `trace_id`.
--- Leia a linha do tempo
`linha_do_tempo(cps.carregar(conversa_id, numero).mensagens)`. Procure o primeiro passo estranho: um `[ERRO]`, um argumento inventado, uma busca que não trouxe o que devia.
--- Classifique a causa
| O que você vê | Onde está o problema |
|---|---|
| a ferramenta devolveu erro ou dado errado | na ferramenta ou no dado |
| a ferramenta devolveu certo e o modelo concluiu errado | no prompt ou no modelo |
| o modelo nem chamou a ferramenta certa | na descrição das ferramentas |
| o histórico já chegou confuso | num turno anterior, ou na compactação |
--- Reexecute sem mudar nada
Rode `reexecutar` com o agente atual, três ou quatro vezes. Se a falha não se repete, era uma variação do modelo; meça a frequência com o [[pass^k]] do módulo 11. Se repete sempre, você tem um caso reproduzível.
--- Conserte e reexecute
Troque a peça suspeita e rode de novo, do mesmo estado. Agora a comparação é justa: mesmo ponto de partida, uma mudança.
--- Transforme em caso de avaliação
A pergunta e o comportamento esperado viram uma linha em `evals/casos.jsonl`. A falha não volta sem que o portão de avaliações avise.
:::

O último passo é o que fecha o ciclo do módulo 14: o que a produção ensina vira proteção para as próximas mudanças.

:::atencao Reexecutar repete os efeitos colaterais
Rodar de novo o turno roda de novo as **ferramentas**. Uma consulta ao banco de vendas é inofensiva. "Enviar e-mail" não é. Antes de reexecutar um turno com ações, use um agente com o aprovador `NegarSempre` (o padrão do Atlas) ou com versões de mentira das ferramentas perigosas. Depurar não pode ser um jeito novo de causar o incidente.
:::

## O mesmo no LangGraph

No LangGraph, cada checkpoint tem um identificador, e você pode retomar de qualquer um. O `update_state` cria uma bifurcação com o estado alterado:

```python title="viagem no tempo no LangGraph (exemplo)"
historico = list(app.get_state_history(ana))                  # do mais novo ao mais antigo
antes = next(h for h in historico if h.next == ("aprovar",))  # o ponto logo antes do nó "aprovar" (o grafo da lição 5)

novo = app.update_state(antes.config, {"total": 999})         # bifurca, com o estado alterado
resultado = app.invoke(None, novo)                            # `None`: não há entrada nova, só continue
```

`invoke(None, config)` quer dizer "não tenho entrada nova: continue do checkpoint que esta configuração aponta". Como no Atlas, o histórico original fica preservado, e a alteração vira um caminho novo.

:::fonte
LangGraph, guias de persistência e de *time travel*: [docs.langchain.com/oss/python/langgraph/persistence](https://docs.langchain.com/oss/python/langgraph/persistence). O curso *Long-Term Agentic Memory with LangGraph* (DeepLearning.AI) usa os mesmos checkpoints para memória.
:::

## Erros comuns

- **Depurar só pela resposta final.** A resposta errada é o sintoma. A causa costuma estar dois ou três passos antes, num resultado de ferramenta.
- **Reexecutar uma vez e concluir.** Um agente que acerta na segunda tentativa não foi consertado. Ele acerta às vezes.
- **Consertar e não registrar.** Sem o caso de avaliação, a mesma falha volta na próxima mudança de prompt.
- **Mudar duas coisas na reexecução.** Prompt novo e ferramenta nova ao mesmo tempo: se melhorou, você não sabe por quê.

:::exercicio Ache o primeiro erro
Escreva `primeiro_erro(mensagens)`, que aponta onde uma execução começou a dar errado:

- **Recebe** o histórico de um checkpoint (`list[dict]`, já com os blocos como dicionários).
- **Devolve** uma tupla `(ferramenta, argumentos, erro)` do **primeiro** resultado de ferramenta com `is_error` verdadeiro: o nome da ferramenta chamada, os argumentos dela e o texto do erro. Se não houver erro, devolve `None`.

O `tool_result` não diz o nome da ferramenta: ele só tem o `tool_use_id`. Você precisa achar o `tool_use` com esse `id`.

Para conferir, use este histórico:

```python
mensagens = [
    {"role": "user", "content": "Divida 10 por 0."},
    {"role": "assistant", "content": [{"type": "tool_use", "id": "t1", "name": "calcular", "input": {"expressao": "10/0"}}]},
    {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": "ZeroDivisionError", "is_error": True}]},
]
```

O resultado é `('calcular', {'expressao': '10/0'}, 'ZeroDivisionError')`.
??? Dica 1: duas passadas
Na primeira, monte um dicionário `{id: bloco}` com todos os blocos `tool_use`. Na segunda, procure o primeiro `tool_result` com erro e use o `tool_use_id` dele para consultar o dicionário.
??? Dica 2: cuidado com o conteúdo
`m["content"]` pode ser um texto (`str`) ou uma lista de blocos. Pule os textos com `isinstance(m["content"], str)`.
??? Solução
```python
def primeiro_erro(mensagens: list[dict]):
    pedidos = {}
    for m in mensagens:
        if isinstance(m["content"], str):
            continue                                   # mensagem só de texto: não tem blocos
        for bloco in m["content"]:
            if bloco["type"] == "tool_use":
                pedidos[bloco["id"]] = bloco           # guarda o pedido pelo id
            elif bloco["type"] == "tool_result" and bloco.get("is_error"):
                pedido = pedidos[bloco["tool_use_id"]]
                return pedido["name"], pedido["input"], bloco["content"]
    return None


print(primeiro_erro(mensagens))   # ('calcular', {'expressao': '10/0'}, 'ZeroDivisionError')
```
Como o pedido sempre vem antes do resultado, uma passada só resolve: quando o `tool_result` aparece, o `tool_use` dele já está no dicionário.
:::

:::quiz
? Para refazer o turno 2 de uma conversa, que estado a função `reexecutar` carrega?
- O do checkpoint 2, que já tem a resposta errada.
+ O do checkpoint 1, o estado logo antes do turno 2, junto com a pergunta guardada no checkpoint 2.
- Nenhum: ela começa uma conversa vazia.
> O objetivo é dar ao agente exatamente o que ele tinha na hora. O estado de depois já contém a falha.

? Você reexecutou o turno com o mesmo agente, e desta vez a resposta saiu certa. O que isso indica?
- Que o problema foi resolvido.
+ Que a falha é intermitente: vale medir a frequência com várias execuções antes de concluir.
- Que o checkpoint estava corrompido.
> Agentes não são determinísticos. Uma execução certa é uma amostra; a taxa de acerto em várias tentativas é a medida.

? Por que reexecutar um turno pode ser perigoso?
- Porque gasta tokens.
+ Porque as ferramentas rodam de novo, e uma ação com efeito colateral, como enviar um e-mail, acontece outra vez.
- Porque apaga o checkpoint original.
> A reexecução não toca no banco de checkpoints, mas roda o agente de verdade. Ações perigosas precisam estar negadas ou substituídas.
:::

@@ licao varios-usuarios | Vários usuários ao mesmo tempo | 13 min

No seu computador, o Atlas tem um usuário: você. Em produção, a Ana e a Bia perguntam ao mesmo tempo, a Ana abre duas abas, e o serviço roda em três cópias atrás de um [[load balancer]]. Tudo o que era "a conversa" vira "muitas conversas, ao mesmo tempo, em vários processos". Dois tipos de erro aparecem, e os dois são silenciosos:

- **Mistura.** A resposta da Ana usa o histórico da Bia. É um vazamento de dados.
- **Perda.** Dois pedidos da mesma conversa gravam um por cima do outro, e um turno some.

## Isolamento: cada conversa tem a sua chave

Todo método de `Checkpoints` recebe um `conversa_id`, e toda consulta SQL filtra por ele. Não existe uma forma de pedir "o estado" sem dizer de quem. O isolamento nasce do desenho, e não de alguém lembrar de filtrar.

A pergunta que sobra é **quem escolhe** o `conversa_id`. Nunca o cliente, sozinho:

```python title="de onde vem o conversa_id (exemplo)"
def conversa_do(usuario_autenticado: str, conversa: str) -> str:
    # O usuário vem do login (verificado pelo servidor). O cliente só escolhe o nome da conversa.
    return f"{usuario_autenticado}/{conversa}"
```

Se o `conversa_id` viesse inteiro do pedido, a Bia poderia mandar `ana/1` e ler a conversa da Ana. Com o usuário vindo da autenticação, ela só alcança o que começa com `bia/`. A API do módulo 14 resolveu o mesmo problema de outro jeito: só o servidor cria os ids, e eles são aleatórios.

O teste abaixo põe duas conversas rodando em paralelo, cada uma numa linha de execução, e confere que nenhuma viu a outra:

::arquivo tests/test_checkpoints.py#test_cada_usuario_tem_o_proprio_estado

:::atencao O que mais é compartilhado
O histórico está isolado. Confira as outras peças:

- **A memória de longo prazo** do Atlas é um arquivo só, `memoria.json`, comum a todos. O [módulo 14](#m14-l05) avisou: com vários usuários, ela precisa de um arquivo (ou uma tabela) por usuário.
- **O cache semântico** precisa do usuário no escopo quando a resposta depende de quem pergunta ([módulo 17](#m17-l03)).
- **O objeto `Agente`** guarda a função `ao_evento` e a foto da memória. Um agente dividido entre dois pedidos simultâneos mandaria os eventos de um para o outro. Crie um agente por pedido, ou reserve o agente enquanto ele trabalha, como a API do módulo 14 faz.
:::

## Concorrência dentro de uma conversa

A Ana clica duas vezes em "enviar". Dois pedidos chegam para `ana/1` quase juntos. Sem proteção, os dois leem o checkpoint 3, os dois rodam o agente, e os dois tentam gravar o checkpoint 4. É a [[condição de corrida]] do módulo 8, agora com conversas.

O Atlas tem duas camadas de defesa.

### Camada 1: uma trava por conversa

::arquivo src/atlas/checkpoints.py#Checkpoints.trava

`SessaoDuravel.perguntar` roda inteiro dentro de `with self.checkpoints.trava(self.conversa_id):`. O segundo pedido da Ana espera o primeiro terminar, lê o checkpoint 4 e grava o 5. Nenhum turno se perde.

A [[trava]] é **por conversa**, e isso é essencial. Uma trava única para o banco inteiro faria a Bia esperar a resposta da Ana, e um agente leva segundos para responder. Com uma trava por conversa, usuários diferentes nunca esperam uns pelos outros.

O `setdefault(conversa_id, threading.Lock())` devolve a trava que já existe para aquela conversa, ou cria uma. A `_trava_mestra` em volta protege o próprio dicionário de travas, por um instante. As travas moram no objeto `Checkpoints`: a proteção vale desde que todos os pedidos do processo usem o mesmo objeto. É o mesmo desenho da trava por arquivo da memória, no módulo 8.

### Camada 2: o banco como juiz

A trava vive na memória de **um** processo. Com três cópias do servidor, cada uma tem as suas travas, e dois pedidos da Ana podem cair em cópias diferentes. A segunda camada não depende do processo:

```python title="trecho de src/atlas/checkpoints.py"
try:
    with closing(self._conectar()) as con, con:
        con.execute("INSERT INTO checkpoints VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (...))
except sqlite3.IntegrityError:
    raise ConflitoDeEstado(f"O checkpoint {numero} da conversa {conversa_id} já existe.") from None
```

A chave primária `(conversa_id, numero)` faz o banco recusar o segundo checkpoint 4. Quem perdeu a corrida recebe `ConflitoDeEstado` e pode recarregar e tentar de novo, ou responder 409, como a API do módulo 14.

Esse padrão se chama **controle otimista de concorrência**: em vez de travar tudo antes, cada um trabalha supondo que está sozinho e, na hora de gravar, o banco confere se alguém passou na frente. Funciona bem quando os conflitos são raros, que é o caso de conversas.

::arquivo tests/test_checkpoints.py#test_dois_processos_nao_gravam_o_mesmo_checkpoint

| | Trava por conversa | Controle otimista |
|---|---|---|
| Onde vive | na memória de um processo (no objeto `Checkpoints`) | no banco, visível a todos |
| O que faz com o segundo pedido | faz esperar | recusa na hora de gravar |
| Protege entre cópias do servidor? | não | sim |
| Custo | quase zero | o trabalho do perdedor é jogado fora |

As duas se completam. A trava evita o desperdício no caso comum (dois pedidos na mesma cópia). O banco garante a correção no caso raro (cópias diferentes).

:::nota2026
O SQLite serve para um servidor e para estudar. Com várias cópias em máquinas diferentes, o estado vai para um banco em rede, como o [[Postgres]] ou o [[Redis]], e a mesma chave primária faz o mesmo papel. No LangGraph, basta trocar o `SqliteSaver` pelo `PostgresSaver`; o `thread_id` continua sendo o que separa uma conversa da outra.
:::

## Limites por usuário

Vários usuários dividem os mesmos recursos: a cota do provedor, o dinheiro, o processador. Sem limites por usuário, um só (ou um laço com defeito) derruba o serviço para todos. As três proteções mais comuns já apareceram no curso, e aqui se juntam:

| Limite | O que protege | Onde foi visto |
|---|---|---|
| Pedidos por minuto, por usuário | o serviço, de rajadas | o exercício do gateway, no [módulo 17](#m17-l04) |
| Cota de custo por dia, por time | o dinheiro | o gateway, no módulo 17 |
| Orçamento por pergunta | o dinheiro, de um laço numa única execução | o [módulo 9](#m09-l04) |

## Erros comuns

- **Uma variável global com "a sessão atual".** Funciona com um usuário e mistura as conversas com dois.
- **Uma trava para o banco inteiro.** Correto e inutilizável: todo mundo espera todo mundo.
- **Confiar no id que o cliente manda.** O dono da conversa vem da autenticação, e nunca do corpo do pedido.
- **Testar a concorrência com um usuário só.** Esses erros só aparecem com pedidos simultâneos. Escreva testes com linhas de execução, como os deste módulo.

:::quiz
? A Bia manda um pedido com o `conversa_id` da Ana. O que impede a leitura da conversa alheia?
- O modelo percebe e recusa.
+ O servidor monta o `conversa_id` com o usuário que veio da autenticação, e não com o que o cliente enviou.
- O SQLite criptografa cada conversa com uma senha.
> O isolamento depende de a identidade vir de uma fonte que o cliente não controla. Um id livre no pedido seria uma porta aberta.

? Por que a trava do Atlas é uma por conversa, e não uma para o banco todo?
- Porque o SQLite só aceita uma trava por tabela.
+ Para que usuários diferentes não esperem uns pelos outros; só pedidos da mesma conversa precisam de fila.
- Porque travas globais gastam mais memória.
> Um agente leva segundos para responder. Com uma trava global, cada usuário esperaria a resposta de todos os outros.

? O serviço roda em três cópias. Dois pedidos da mesma conversa caem em cópias diferentes e tentam gravar o mesmo checkpoint. O que acontece no Atlas?
- Os dois gravam, e o segundo sobrescreve o primeiro.
+ O banco recusa o segundo por causa da chave primária, e ele recebe `ConflitoDeEstado`.
- A trava em memória de uma cópia bloqueia a outra.
> A trava em memória não atravessa processos. A chave primária do banco é a proteção que vale entre cópias.
:::

@@ licao painel-de-monitoramento | Um painel feito dos próprios logs | 15 min

O [módulo 12](#m12-l03) definiu as métricas que importam e escreveu um script que as imprime. Falta o que um time usa no dia a dia: uma página que se abre de manhã e responde, em dez segundos, "está tudo bem?". Esta lição constrói esse [[painel de monitoramento]] sem instalar nada. Ele lê os arquivos que o Atlas já grava e gera um HTML.

## Por que os logs do Atlas servem

Um log comum é uma frase: `"Consulta levou 95ms e deu certo"`. Para tirar um número dela, um programa precisa adivinhar o formato. Um [[log estruturado]] é um dado com campos fixos:

```json
{"quando": "2026-12-08T14:30:02", "trace_id": "3f9a1c2b7d4e", "tipo": "ferramenta", "nome": "consultar_vendas", "duracao_ms": 95.0, "erro": false}
```

Os traces do Atlas são exatamente isso: um [[JSONL]], com uma linha por [[span]]. Somar custos, contar erros e calcular percentis vira ler linhas e fazer contas. O painel não precisa de nenhuma instrumentação nova, porque o agente já escreve o que importa.

## Quatro funções

O módulo `painel.py` tem quatro partes, que rodam em sequência:

:::flow
Ler | `ler_registros`: todas as linhas de todos os `.jsonl`
Agregar | `metricas`: agrupa por execução, dia, versão e ferramenta
Julgar | `alertas`: compara com as metas
Mostrar | `gerar_html`: uma página, num arquivo só
:::

### Ler, com tolerância

::arquivo src/atlas/painel.py#ler_registros

O `try/except` em volta do `json.loads` não é excesso de zelo. Um processo que morre no meio de uma escrita deixa uma linha pela metade, e um painel que quebra por causa de uma linha ruim fica fora do ar justamente no dia em que algo deu errado.

### Agregar

::arquivo src/atlas/painel.py#metricas

:::funcao def metricas(registros: list[dict[str, Any]]) -> dict[str, Any]
Para que serve: Transforma milhares de spans em poucos números, organizados do jeito que as perguntas de operação pedem.
Recebe: `registros`, as linhas dos traces como dicionários.
Devolve: um `dict` com cinco partes:
- `geral`: execuções, custo total e médio, latência p50 e p95, passos por tarefa, taxa de erro de ferramentas e uso do cache.
- `por_dia`: os mesmos números, um bloco por dia. Mostra **quando** algo mudou.
- `por_versao_prompt`: um bloco por versão do prompt. Mostra **o que** mudou.
- `por_ferramenta`: chamadas, erros e p95 de cada ferramenta. Mostra **onde**.
- `mais_lentas`: as cinco execuções mais demoradas, com a pergunta e o `trace_id`. É por onde a investigação começa.
Usa: `defaultdict`, para agrupar sem testar se a chave existe, e `percentil`, a mesma função do módulo 12.
Cuidado: só conta como execução um trace com o span `execucao` e pelo menos um span `llm`. E os passos contam só os spans `llm` com o atributo `passo`: o roteador e o crítico também chamam o modelo, mas não são voltas do loop.
:::

As quatro visões respondem a perguntas diferentes, e é a combinação que faz o painel servir para alguma coisa. O número geral diz que há um problema. O corte por dia diz quando começou. O corte por versão e por ferramenta diz onde procurar. E a lista das mais lentas entrega o primeiro trace a abrir.

### Julgar: metas e alertas

::arquivo src/atlas/painel.py#alertas

As metas vêm do dicionário `METAS`, no começo do arquivo, e são as mesmas da tabela de [[SLO|SLOs]] do módulo 12: p95 de até 20 segundos, custo médio de até US$ 0,10 por tarefa, erros de ferramenta abaixo de 2%. São escolhas da equipe. O que importa é que estejam escritas, e que um programa confira.

O `main` termina com [[código de saída]] 1 quando alguma meta é quebrada. Um agendamento que rode o painel de hora em hora consegue, com isso, mandar uma mensagem ao time sem que ninguém precise olhar a página.

## Experimente, sem gastar

Quem ainda não conversou com o modelo de verdade não tem traces. O exemplo 12 simula uma semana de uso e grava no formato do `Tracer`:

```bash
uv run python exemplos/12_traces_de_demonstracao.py
uv run python -m atlas.painel --pasta saidas/traces-demo
```

```texto
280 execuções. Painel em .../projeto-atlas/saidas/painel.html
ALERTA: Latência p95 em 21.9 s (meta: até 20 s)
ALERTA: Erros de ferramenta em 14.7% (meta: até 2%)
```

Abra `saidas/painel.html` no navegador. Os dados são inventados e escondem uma história. Tente descobrir o que aconteceu **antes** de ler a resposta abaixo.

:::exercicio O que aconteceu na semana?
Olhando só o painel de demonstração, responda a três perguntas:

1. Em que dia o comportamento do agente mudou?
2. O que mudou nesse dia?
3. Que ferramenta está com problema, e desde quando?

Anote as suas respostas e a parte do painel que usou para chegar a cada uma.
??? Dica
Comece pelo gráfico de custo por dia. Depois olhe a tabela "Por versão do prompt" e, por último, a tabela "Ferramentas".
??? Solução
1. **No dia 5 de dezembro.** O gráfico e a tabela "Por dia" mostram um degrau: o custo do dia vai de cerca de US$ 1,60 para US$ 3,40, e o p95 sobe de uns 12 para 24 segundos.
2. **Entrou no ar a versão 1.4 do prompt.** A tabela "Por versão do prompt" mostra a 1.3 com custo médio de US$ 0,041 e p95 de 12,9 s, e a 1.4 com US$ 0,085 e 25,4 s. A versão nova dobrou o custo e a latência. A tabela "Por dia" confirma: os passos por tarefa subiram de cerca de 2,7 para 3,7.
3. **`ler_documento`.** A tabela "Ferramentas" mostra 84 erros em 150 chamadas e um p95 de 8,5 segundos, enquanto as outras ferramentas têm um ou dois erros e respondem em cerca de 0,1 segundo. As execuções mais lentas da lista são todas dos últimos dias.

Repare que o número geral, sozinho, não diria nada disso: "custo médio de US$ 0,06" parece dentro da meta. Foi o corte por dia que mostrou o degrau, e os cortes por versão e por ferramenta que apontaram as duas causas. O próximo passo, num caso real, seria abrir um dos traces mais lentos com a `linha_do_tempo` da lição 2.
:::

## Quando a página não basta

O painel do Atlas é um arquivo gerado sob demanda. Serve para um time pequeno e para aprender o que um painel precisa mostrar. Ele tem três limites:

- **Lê todos os arquivos a cada execução.** Com milhões de spans, fica lento. Sistemas de produção guardam as métricas já agregadas num banco de séries temporais.
- **Não avisa sozinho.** Depende de alguém, ou de um agendamento, rodar.
- **Não mede qualidade.** Custo e latência saem dos logs. Se a resposta estava **certa**, não: isso pede a avaliação online do módulo 12.

O caminho de crescimento é trocar as peças mantendo a lógica:

| No Atlas | Em produção |
|---|---|
| arquivos `.jsonl` numa pasta | spans enviados por [[OpenTelemetry]] a um coletor |
| `metricas()` lendo tudo | consultas a um banco de métricas |
| `gerar_html()` | um painel como o Grafana, ou a tela da ferramenta de observabilidade |
| o código de saída 1 | regras de alerta com aviso no chat do time |

O que **não** muda é o que você acabou de praticar: poucas métricas, cortadas por tempo, versão e componente, com metas escritas e um caminho curto do alerta até o trace.

:::dica Um painel por pergunta
Antes de acrescentar um gráfico, escreva a pergunta que ele responde e a decisão que muda com a resposta. "Custo por versão do prompt" responde "a última mudança ficou mais cara?", e a decisão é reverter ou não. Um gráfico sem pergunta só ocupa espaço na tela, e na atenção de quem olha.
:::

## Erros comuns

- **Painel que só mostra médias.** A média esconde o degrau e a cauda. Use p95 e o corte por dia.
- **Logs em texto livre.** "Deu erro na consulta" não se soma. Campos fixos, desde o primeiro dia.
- **Alerta sem dono.** Um alerta que cai num canal que ninguém lê é igual a nenhum alerta.
- **Texto de fora direto no HTML.** A pergunta do usuário aparece no painel. Sem escapar os caracteres especiais, uma pergunta com `<script>` executaria código no navegador de quem abre a página. O `gerar_html` passa todo texto por `html.escape`, e o teste do projeto confere o escape do texto de alerta.

::arquivo tests/test_painel.py#test_painel_le_os_traces_de_verdade

:::quiz
? O que torna os traces do Atlas adequados para alimentar um painel?
- Eles são gravados em letras maiúsculas.
+ Cada linha é um dado com campos fixos, que um programa consegue filtrar, somar e agrupar sem adivinhar o formato.
- Eles ficam guardados na nuvem.
> É a diferença entre um log estruturado e uma frase solta. Com campos fixos, agregar é ler e fazer contas.

? O custo médio geral está dentro da meta, mas o corte por dia mostra que ele dobrou há três dias. O que isso ensina?
- Que a meta está errada.
+ Que um número geral pode esconder uma mudança recente; o corte por tempo é o que mostra quando algo começou.
- Que o painel está contando os dias errado.
> Os dias bons do começo da semana diluem os ruins. Cortar por dia, por versão e por componente é o que transforma um número em diagnóstico.

? Por que o `ler_registros` ignora uma linha que não é um JSON válido, em vez de parar?
- Para o painel ficar mais rápido.
+ Porque um processo que morre no meio de uma escrita deixa uma linha quebrada, e o painel precisa funcionar justamente nesses dias.
- Porque linhas quebradas não têm importância nenhuma.
> Uma ferramenta de diagnóstico que quebra quando o sistema está com problema falha na hora em que é mais necessária.
:::

@@ licao aprovacao-assincrona | Humano no circuito, mesmo quando o humano demora | 14 min

No terminal, o Atlas pergunta "Permitir? [s/N]" e espera. Funciona porque há uma pessoa olhando para a tela naquele instante. Num servidor, não há. Por isso a API usa `NegarSempre`, e toda ação com efeito colateral é recusada. O [módulo 9](#m09-l03) desenhou a saída e deixou a implementação para depois: pausar, avisar alguém, e retomar quando a decisão chegar, minutos ou horas mais tarde, talvez em outro servidor.

Com os checkpoints deste módulo, as peças existem.

## O fluxo

:::flow
Pedido | o agente quer executar uma ação que exige aprovação
Pausa | o pedido é gravado no banco; a conversa fica no último checkpoint
Aviso | a pessoa responsável é avisada
Decisão | ela lê o que será feito e aprova ou nega
Retomada | a mesma pergunta roda de novo, e agora a decisão existe
:::

Repare que nada fica "esperando" na memória. Entre a pausa e a retomada, não existe processo, linha de execução nem conexão aberta. Existe uma linha num banco. É isso que permite que a decisão demore.

## As peças

### Uma chave para cada ação

::arquivo src/atlas/aprovacoes.py#chave_da_acao

Aprovar "salvar um relatório" não pode valer para **qualquer** relatório. A chave é a [[impressão digital]] da ferramenta mais os argumentos: mudou uma letra do título, mudou a chave. A decisão vale para aquela ação exata, e para nenhuma outra. O `sort_keys=True` faz dois dicionários com as mesmas chaves em ordens diferentes darem a mesma impressão.

### A fila de pedidos

::arquivo src/atlas/aprovacoes.py#FilaDeAprovacoes

:::funcao class FilaDeAprovacoes(arquivo: Path)
Para que serve: Guarda os pedidos de aprovação e as decisões num banco, para que quem pede e quem decide não precisem estar no mesmo processo nem no mesmo momento.
Métodos:
- `registrar(conversa_id, pendente, pergunta) -> None`: grava um pedido. Registrar o mesmo pedido duas vezes não duplica (`INSERT OR IGNORE`).
- `pendentes(conversa_id=None) -> list[Pedido]`: os pedidos sem decisão, de uma conversa ou de todas. Cada `Pedido` traz a ferramenta, os argumentos e a pergunta do usuário que levou a ele.
- `decidir(conversa_id, chave, aprovado, por) -> None`: grava a decisão e quem decidiu. Levanta `LookupError` se não houver pedido pendente com essa chave.
- `decisao(conversa_id, chave) -> bool | None`: `True` ou `False` se já decidiram; `None` se está pendente ou não existe.
Cuidado: uma decisão tomada **não muda**. O `UPDATE` só vale `WHERE aprovado IS NULL`. Quem tentar aprovar o que já foi negado recebe `LookupError`.
:::

A coluna `aprovado` tem três estados, e os três importam: vazia (pendente), 1 (aprovado) e 0 (negado). "Ninguém decidiu ainda" é diferente de "disseram não", e o agente reage de formas diferentes a cada um.

### Um aprovador que não pergunta

::arquivo src/atlas/aprovacoes.py#AprovadorComFila

Esta classe respeita o mesmo contrato `Aprovador` do módulo 9: tem um método `aprovar(ferramenta, argumentos)`. Por isso o loop do agente não muda em nada. A diferença está no que ela faz quando não há decisão: **levanta uma exceção**. A `AprovacaoPendente` atravessa o loop do agente e chega a quem o chamou.

Usar uma exceção para pausar parece estranho, mas é a forma mais simples de sair do meio de um laço sem mexer nele. E é segura por causa de uma regra da lição 1: o checkpoint só é gravado quando o turno termina. A exceção interrompe o turno, nada é salvo, e a conversa fica exatamente no estado de antes da pergunta.

### Pausar e retomar

::arquivo src/atlas/aprovacoes.py#perguntar_com_aprovacao

:::funcao def perguntar_com_aprovacao(sessao: SessaoDuravel, fila: FilaDeAprovacoes, pergunta: str) -> ResultadoAgente
Para que serve: Faz uma pergunta ao agente e, se ele precisar de uma aprovação que ainda não existe, pausa em vez de negar.
Recebe: a sessão durável, a fila de aprovações e a pergunta.
Devolve: o `ResultadoAgente` normal ou, na pausa, um resultado com `motivo_parada="aguardando_aprovacao"` e a chave do pedido na resposta.
Efeitos: troca o aprovador do agente por um `AprovadorComFila`. Na pausa, registra o pedido na fila e **não** grava checkpoint.
Cuidado: para retomar, chame a função de novo com a mesma pergunta. Ela está guardada no pedido (`pedido.pergunta`).
:::

O teste conta a história completa, com dois "servidores" e uma pessoa no meio:

::arquivo tests/test_checkpoints.py#test_aprovacao_pausa_e_retoma

Leia o teste devagar, porque cada linha de `assert` é uma garantia de operação:

- Depois da pausa, **nenhum checkpoint** foi gravado e **nenhum arquivo** foi criado. A ação não aconteceu.
- O pedido pendente traz os **argumentos**. Quem aprova vê o título e o conteúdo do relatório, e não um "posso continuar?".
- A retomada usa **outro agente**. Poderia ser outro servidor, uma hora depois.
- No fim, o relatório existe, a fila está vazia e a conversa tem exatamente um checkpoint.

E quando a pessoa diz não:

::arquivo tests/test_checkpoints.py#test_aprovacao_negada_volta_para_o_modelo

A negação chega ao modelo como um resultado de ferramenta com erro, com a mesma mensagem do módulo 9 ("O usuário NÃO aprovou esta ação..."). O modelo explica o que faria, e o turno termina normalmente.

## O preço deste desenho

A retomada **refaz o turno desde o começo**. Se o agente consultou três tabelas antes de pedir para salvar o relatório, as três consultas rodam de novo, e você paga os tokens duas vezes. Há uma consequência mais sutil: o modelo não é determinístico. Na segunda vez ele pode escrever o relatório com outras palavras, e a chave da ação muda. O resultado é um pedido de aprovação novo, para um relatório ligeiramente diferente. É a segurança funcionando (ninguém aprovou **aquele** texto), mas a pessoa é incomodada duas vezes.

Há um efeito pior. Se o turno pede duas ações, a primeira, já aprovada e executada, roda de novo quando a segunda é aprovada e o turno é refeito. E a aprovação continua valendo: a mesma ação, na mesma conversa, não pede aprovação outra vez. Por isso, ações aprovadas precisam ser [[idempotência|idempotentes]], ou a aprovação deve ser marcada como usada depois de executada.

A solução é a da lição 1: checkpoint por passo. Com o estado salvo logo antes da ferramenta, a retomada continua dali, sem refazer nada e com os mesmos argumentos.

:::conceito O mesmo no LangGraph
No LangGraph, a pausa é uma função: `interrupt(...)`. Ela salva o estado, devolve o controle a quem chamou e, na retomada, entrega a decisão no mesmo ponto do código:

```python title="pausa e retomada no LangGraph (exemplo)"
from langgraph.types import Command, interrupt

def aprovar(estado: Estado) -> dict:
    decisao = interrupt({"pergunta": "Salvar o relatório?", "total": estado["total"]})   # pausa aqui
    return {"passos": [f"aprovado={decisao}"]}

app.invoke({"passos": [], "total": 0}, ana)      # roda até a pausa
app.get_state(ana).next                          # ('aprovar',): onde parou
app.invoke(Command(resume=True), ana)            # horas depois: continua, com a decisão
```

Um detalhe que surpreende: na retomada, o LangGraph **roda o nó de novo desde o começo**, e o `interrupt` devolve a decisão em vez de pausar. Por isso o código de um nó antes do `interrupt` não deve ter efeitos colaterais. É a mesma regra que você acabou de ver no Atlas, numa escala menor: um nó, em vez de um turno.

O LangChain empacota o padrão como um *middleware* pronto, o `HumanInTheLoopMiddleware(interrupt_on={"salvar_relatorio": True})`, ao lado de outros que você já conhece por outros nomes: `PIIMiddleware` (a máscara de dados pessoais), `ModelCallLimitMiddleware` e `ToolCallLimitMiddleware` (os limites do módulo 9) e `ModelFallbackMiddleware` (o fallback). Os nomes foram conferidos no LangChain 1.5.
:::

## Aprovações que alguém consegue dar

O módulo 9 listou os princípios. Com a fila implementada, eles viram decisões de produto:

- **Mostre a ação inteira.** A fila guarda os argumentos justamente para isso. Para um relatório, mostre o texto. Para uma mudança num arquivo, mostre o [[diff]].
- **Dê prazo.** Um pedido pendente há três dias provavelmente não interessa mais. Expire e avise o usuário.
- **Diga quem pode aprovar.** O campo `decidido_por` registra quem decidiu. Falta a regra de quem **pode**: reembolsos acima de R$ 100,00 pedem o gerente regional, diz a política do Café Aurora. Essa regra é código, e não instrução no prompt.
- **Registre tudo.** Pedido, decisão, autor e horário já estão na tabela. Junto com o trace, formam o [[log de auditoria]] do módulo 14.
- **Meça.** Quanto tempo as pessoas levam para decidir? Quantos pedidos são negados? Uma taxa de aprovação de 100% sugere que ninguém está lendo, ou que a aprovação não era necessária.

## Erros comuns

- **Aprovar por ferramenta, e não por ação.** "Pode salvar relatórios" vira uma permissão permanente. A chave por ação reduz o problema, mas, no Atlas, a aprovação de uma ação também vale para sempre naquela conversa.
- **Guardar a pausa na memória.** Uma linha de execução dormindo à espera da decisão some no primeiro deploy.
- **Tratar pendente como negado.** O usuário recebe "não posso" quando a resposta certa era "pedi autorização, aguarde".
- **Deixar o agente aprovar por si.** A decisão entra por uma rota que só uma pessoa autenticada alcança. Nenhuma ferramenta do agente pode escrever na fila.

:::exercicio Expire os pedidos velhos
Escreva `expirados(pedidos, agora, prazo_s=86_400)`:

- **Recebe** uma lista de tuplas `(chave, pedido_em)`, em que `pedido_em` é a hora do pedido em segundos (como `time.time()` devolve); a hora atual, `agora`; e o prazo em segundos (o padrão é um dia).
- **Devolve** a lista das chaves cujo pedido tem mais tempo que o prazo, na ordem em que vieram.

Para conferir: com `agora = 200_000`, os pedidos `[("a", 100_000), ("b", 150_000), ("c", 199_000)]` e o prazo padrão, o resultado é `['a']`. Com `prazo_s=3_600`, é `['a', 'b']`.
??? Dica
Um pedido expirou quando `agora - pedido_em > prazo_s`. Uma *list comprehension* com esse `if` resolve.
??? Solução
```python
def expirados(pedidos: list[tuple[str, float]], agora: float, prazo_s: float = 86_400) -> list[str]:
    return [chave for chave, pedido_em in pedidos if agora - pedido_em > prazo_s]


pedidos = [("a", 100_000), ("b", 150_000), ("c", 199_000)]
print(expirados(pedidos, agora=200_000))                 # ['a']
print(expirados(pedidos, agora=200_000, prazo_s=3_600))  # ['a', 'b']
```
Num sistema real, cada chave expirada viraria uma negação gravada na fila, com `por="expirou"`, e um aviso ao usuário de que o pedido não foi atendido.
:::

:::quiz
? Por que o `AprovadorComFila` levanta uma exceção quando não há decisão, em vez de devolver `False`?
- Porque exceções são mais rápidas que valores de retorno.
+ Porque `False` quer dizer "negado"; a exceção interrompe o turno sem gravar nada, e a conversa fica pronta para ser retomada.
- Porque o protocolo `Aprovador` exige uma exceção.
> "Ainda não decidiram" e "disseram não" são situações diferentes. A primeira pausa; a segunda segue o fluxo normal de recusa.

? O que fica "esperando" entre a pausa e a retomada?
- Uma linha de execução dormindo no servidor.
+ Nada além de uma linha no banco: o pedido pendente, com a pergunta e os argumentos.
- Uma conexão aberta com o modelo.
> É por isso que a decisão pode demorar horas e chegar a outro servidor. Não há nada vivo para se perder num reinício.

? Na retomada, o modelo escreveu o relatório com outras palavras. O que acontece?
- A aprovação antiga vale, e o relatório novo é salvo.
+ A chave da ação muda, a aprovação antiga não serve, e um novo pedido é registrado.
- O agente quebra com um erro.
> A aprovação vale para uma ação exata. É mais seguro e mais incômodo; o checkpoint por passo resolve, retomando do ponto em que a ação já estava definida.
:::

@@ licao versionar-e-implantar | Versionar e implantar o sistema inteiro | 15 min

"O que mudou?" é a primeira pergunta de todo incidente. Num programa comum, a resposta é um commit. Num sistema agêntico, o comportamento depende de seis coisas que mudam em ritmos diferentes, e várias delas não aparecem no código:

| O que muda | Exemplo de mudança silenciosa | Onde fica a versão |
|---|---|---|
| Código do harness | um limite de passos alterado | o commit do [[git]] |
| Dependências | o SDK atualizou e mudou um padrão | o arquivo `uv.lock` |
| Prompts | uma frase reescrita | a versão no cabeçalho de cada `.md` |
| Modelos | o identificador trocado no `.env` | `Settings` |
| Ferramentas | uma descrição editada | o esquema de cada ferramenta |
| Configuração | o orçamento por pergunta | variáveis de ambiente |

O [módulo 14](#m14-l04) versionou os prompts e fixou o modelo. Esta lição fecha as outras portas e junta tudo num só identificador.

## As dependências: o arquivo de trava

O `pyproject.toml` do Atlas diz `anthropic>=2.18`. Isso é um **intervalo**: hoje instala a 2.18, daqui a um mês pode instalar a 2.25. Dois deploys do mesmo commit, em datas diferentes, rodam bibliotecas diferentes. O módulo 16 mostrou o que acontece: uma biblioteca atualiza, outra não acompanha, e o que funcionava para.

O [[uv]] resolve isso com o `uv.lock`, um arquivo que registra a versão **exata** de cada pacote instalado, incluindo as dependências das dependências, com a impressão digital de cada arquivo:

| Comando | O que faz | Quando usar |
|---|---|---|
| `uv lock` | calcula as versões e grava o `uv.lock` | ao mudar o `pyproject.toml` |
| `uv sync` | instala o que o `uv.lock` diz (e o atualiza se o `pyproject.toml` mudou) | no dia a dia |
| `uv sync --locked` | instala e **falha** se o `uv.lock` estiver desatualizado | no CI e no deploy |
| `uv lock --upgrade-package anthropic` | atualiza só um pacote | para atualizar com intenção |

As duas regras:

- **O `uv.lock` vai para o git.** Ele é parte da versão do sistema, tanto quanto o código.
- **Atualizar uma dependência é um pull request.** Com o `--upgrade-package`, o diff mostra exatamente o que mudou, e o portão de testes e avaliações roda antes de a mudança chegar a alguém.

## O código: git, com etiquetas

Cada versão publicada ganha uma etiqueta (*tag*) no git:

```bash
git tag -a v0.2.0 -m "Prompt do sistema 1.4; checkpoints por turno"
git push origin v0.2.0
```

A etiqueta é um nome fixo para um commit. Voltar à versão anterior é publicar a etiqueta anterior, sem investigação. Um registro de mudanças curto, por etiqueta, responde "o que entrou nesta versão?" para quem não lê commits.

## O manifesto: tudo num identificador

Faltam os prompts, os modelos, as ferramentas e a configuração. O Atlas junta as seis partes num dicionário:

::arquivo src/atlas/versao.py#manifesto

```bash
uv run python -m atlas.versao
```

```json
{
  "identificador": "3796bdf23518",
  "atlas": "0.1.0",
  "codigo": null,
  "dependencias": "b58cf9502fdb",
  "prompts": {"sistema": "1.3", "roteador": "1.0", "planejador": "1.0", "critico": "1.2"},
  "modelos": {"principal": "claude-opus-5-5", "rapido": "claude-haiku-5-5", "juiz": "claude-sonnet-5-5", "aberto": null},
  "ferramentas": "b75ef71a67f8",
  "limites": {"esforco": "medium", "max_passos": 12, "orcamento_usd": 0.5, "fallback_recusa": true}
}
```

Os seus valores de `identificador`, `dependencias` e `ferramentas` serão outros: eles são impressões digitais do que está na sua máquina. O `codigo` aparece como `null` quando a pasta não é um repositório git.

:::funcao def manifesto(settings: Settings | None = None, raiz: Path = RAIZ) -> dict[str, Any]
Para que serve: Descreve, num dicionário, tudo o que define o comportamento do agente que está rodando.
Recebe: `settings` (lido do ambiente, se não vier) e `raiz`, a pasta do projeto, onde procurar o git e o `uv.lock`.
Devolve: um `dict` com `atlas` (a versão do pacote), `codigo` (o commit), `dependencias` (a impressão digital do `uv.lock`), `prompts`, `modelos`, `ferramentas` (a impressão digital dos esquemas) e `limites`.
Usa:
- `subprocess.run(["git", "rev-parse", "--short", "HEAD"], ...)`, que pergunta ao git qual é o commit atual. A biblioteca `subprocess` é a do módulo 10.
- `hashlib.sha256(texto.encode()).hexdigest()[:12]`, os 12 primeiros caracteres da impressão digital.
- `criar_registro(settings).schemas()`, os esquemas das ferramentas, na ordem alfabética do módulo 5.
Cuidado: `codigo` e `dependencias` voltam `None` quando o git ou o `uv.lock` não existem, como dentro de um contêiner sem a pasta `.git`. Para esses casos, grave o commit numa variável de ambiente na hora de construir a imagem.
:::

A impressão digital das **ferramentas** pega uma mudança que nenhuma outra versão registraria. Editar a descrição de uma ferramenta não muda a versão de nenhum prompt, e muda o comportamento do modelo tanto quanto. Como a impressão é calculada do esquema inteiro, uma vírgula na descrição já muda o identificador.

Duas funções completam o módulo:

::arquivo src/atlas/versao.py#identificador

::arquivo src/atlas/versao.py#diferencas

O `identificador` resume o manifesto em 12 letras: dois sistemas com o mesmo identificador se comportam da mesma forma (até onde a configuração decide). E `diferencas` responde à primeira pergunta do incidente:

::arquivo tests/test_versao.py#test_identificador_muda_quando_qualquer_parte_muda

```texto
limites.max_passos: 12 -> 8
modelos.principal: claude-opus-5-5 -> claude-sonnet-5-5
```

Onde usar o identificador:

- **Em cada trace**, ao lado da versão do prompt. A coluna "por versão" do painel passa a mostrar qualquer mudança, e não só as de prompt.
- **Em cada deploy**, gravando o manifesto inteiro. Comparar o de hoje com o de ontem leva um segundo.
- **Em cada rodada de avaliações.** Um resultado de avaliação sem o manifesto do sistema avaliado não diz a que se refere.

## Implantar: o agente em contêiner

O [módulo 14](#m14-l03) construiu a imagem do Atlas para servir a API. A mesma imagem tem o comando `atlas`, porque o `pip install .` do Dockerfile cria o programa de terminal declarado no `pyproject.toml`. Para usar o agente pela linha de comando, dentro do contêiner:

```bash
docker build -t atlas .
```

```bash
docker run --rm -it -e ANTHROPIC_API_KEY atlas atlas "Qual é a política de reembolso?"
```

O último `atlas` troca o comando padrão da imagem (subir a API) pelo comando de terminal. As opções, uma a uma:

| Opção | O que faz |
|---|---|
| `--rm` | apaga o contêiner quando o programa termina |
| `-it` | liga o teclado e a tela ao contêiner; é o que deixa o `AprovadorTerminal` perguntar "Permitir? [s/N]" |
| `-e ANTHROPIC_API_KEY` | repassa a variável do seu terminal, sem escrever a chave no comando |
| `atlas` (o primeiro) | o nome da imagem |
| `atlas "..."` (o segundo) | o comando a rodar dentro dela, com a pergunta |

Por que rodar um programa de terminal num contêiner? Por três razões de operação:

- **É a mesma versão em todo lugar.** A imagem carrega código, dependências e prompts. O agente que roda de madrugada, agendado, é byte a byte o que você testou.
- **É como tarefas agendadas rodam.** Um relatório diário é um contêiner que liga, executa `atlas "escreva o relatório de ontem"` e desliga. Não precisa de API no ar.
- **Isola o agente da máquina.** O contêiner roda como um usuário sem privilégios e só enxerga o que você montar. É uma camada das defesas do módulo 10.

:::atencao A imagem e o uv.lock
O Dockerfile do módulo 14 instala as dependências pelos intervalos do `pyproject.toml`, e não pelo `uv.lock`. Para a imagem respeitar o lock, gere a lista com `uv export --locked --no-dev --no-emit-project --no-hashes -o requirements.txt` e instale esse arquivo no Dockerfile.
:::

:::atencao O contêiner esquece tudo
Tudo o que o Atlas grava (`traces/`, `saidas/`, a memória, o banco de checkpoints) fica **dentro** do contêiner, e some com o `--rm`. Para guardar, monte uma pasta ou um volume do lado de fora:

```bash
docker run --rm -it -e ANTHROPIC_API_KEY -v atlas-traces:/app/traces -v atlas-saidas:/app/saidas -v atlas-dados:/app/data atlas atlas "..."
```

Em produção, o estado vai para um banco em rede, e os traces, para um coletor. O contêiner deve poder ser destruído a qualquer momento, o que só é verdade se nada de valor morar nele. É o motivo de todo o trabalho das lições 1 a 3.
:::

### Publicar aos poucos

Com versão identificada e imagem imutável, as práticas do módulo 14 passam a ser mecânicas:

| Prática | Com o que você construiu |
|---|---|
| [[Implantação canário]] | a imagem nova recebe 5% do tráfego; com o identificador gravado nos traces (como sugerido acima), o painel pode comparar as duas versões |
| [[Rollback]] | publicar a etiqueta anterior; os checkpoints continuam valendo, porque o estado está fora do contêiner |
| Mudança só de prompt | uma [[feature flag]] ([módulo 17](#m17-l05)), sem imagem nova |

Um cuidado com o estado: uma conversa começada na versão antiga continua na nova. Se a versão nova espera outro formato de histórico, ela precisa saber ler o antigo. Mudou o formato do estado, escreva o teste que carrega um checkpoint velho.

## O mapa de AgentOps no curso

Este módulo fechou as lacunas. Várias práticas de operação já estavam em módulos anteriores, com outros nomes:

| Prática | O que é | Onde está |
|---|---|---|
| Papéis do MCP | o *host* é a aplicação, o *cliente* fala o protocolo e o *servidor* expõe ferramentas, recursos e prompts | [módulo 5](#m05-l06) |
| Guardrails e governança | o modelo propõe, o harness decide; aprovação, orçamento, conteúdo não confiável | [módulo 9](#m09-l02) e [módulo 14](#m14-l05) |
| Execução de código em sandbox | o código gerado roda isolado, sem rede e com limites | [módulo 10](#m10-l02) |
| Avaliação de agentes | resposta, trajetória, pass@k e pass^k, portão no CI | [módulo 11](#m11-l05) |
| Observabilidade | traces, spans e convenções do OpenTelemetry | [módulo 12](#m12-l01) |
| Estado, depuração e concorrência | checkpoints, viagem no tempo, isolamento | lições 1 a 3 deste módulo |
| Monitoramento | painel, metas e alertas | lição 4 |
| Aprovação assíncrona | pausa, decisão e retomada | lição 5 |
| Versão e implantação | manifesto, trava de dependências, contêiner | esta lição |

O [mapa de competências](#ap-l06), nos apêndices, cruza todas as lições do curso com as competências de MLOps, LLMOps e AgentOps.

:::fonte
Documentação do uv sobre o arquivo de trava: [docs.astral.sh/uv/concepts/projects/sync](https://docs.astral.sh/uv/concepts/projects/sync/). *12-Factor Agents*, de Dex Horthy, sobre agentes sem estado e controle do próprio fluxo: [github.com/humanlayer/12-factor-agents](https://github.com/humanlayer/12-factor-agents). O curso *Governing AI Agents* (DeepLearning.AI) trata de inventário, auditoria e políticas para agentes em produção.
:::

## Erros comuns

- **Deixar o `uv.lock` fora do git.** Cada instalação vira um sorteio de versões.
- **Versionar só o prompt de sistema.** A descrição de uma ferramenta muda o comportamento tanto quanto, e ninguém lembra de registrar.
- **Imagem com a etiqueta `latest`.** "A mais recente" não é uma versão. Publique sempre com um nome fixo, como `atlas:v0.2.0`.
- **Estado dentro do contêiner.** O primeiro deploy apaga as conversas, e o rollback também.

:::exercicio O que mudou entre dois deploys?
Você recebeu os manifestos de ontem e de hoje. Sem olhar a função `diferencas`, escreva `mudou(antes, depois)`:

- **Recebe** dois dicionários de um nível só (sem dicionários dentro).
- **Devolve** um `dict` do tipo `{chave: (valor antigo, valor novo)}`, só com as chaves cujo valor mudou. Uma chave que existe em um só dos dois aparece com `None` no lado em que falta.

Para conferir: `mudou({"modelo": "opus", "passos": 12}, {"modelo": "sonnet", "passos": 12, "esforco": "low"})` devolve `{'esforco': (None, 'low'), 'modelo': ('opus', 'sonnet')}`.
??? Dica
`antes.keys() | depois.keys()` é a união das chaves. `dicionario.get(chave)` devolve `None` quando a chave não existe. Percorra as chaves em ordem com `sorted(...)`.
??? Solução
```python
def mudou(antes: dict, depois: dict) -> dict:
    return {
        chave: (antes.get(chave), depois.get(chave))
        for chave in sorted(antes.keys() | depois.keys())
        if antes.get(chave) != depois.get(chave)
    }


print(mudou({"modelo": "opus", "passos": 12}, {"modelo": "sonnet", "passos": 12, "esforco": "low"}))
# {'esforco': (None, 'low'), 'modelo': ('opus', 'sonnet')}
```
A função `diferencas` do Atlas faz o mesmo e ainda desce nos dicionários de dentro, chamando a si mesma para cada um. Uma função que chama a si mesma se chama recursiva.
:::

:::quiz
? Por que o `uv.lock` deve ir para o git?
- Para o repositório ficar maior e mais completo.
+ Porque ele registra a versão exata de cada dependência; sem ele, o mesmo commit instala bibliotecas diferentes em datas diferentes.
- Porque o uv não funciona sem ele.
> O `pyproject.toml` diz intervalos. O arquivo de trava diz exatamente o que foi instalado, e é isso que torna um deploy repetível.

? Alguém editou a descrição da ferramenta `consultar_vendas`. Nenhum prompt mudou. O identificador do manifesto muda?
- Não: descrições de ferramentas não fazem parte da versão.
+ Sim: a impressão digital dos esquemas das ferramentas entra no manifesto.
- Só se o nome da ferramenta também mudar.
> A descrição é lida pelo modelo a cada chamada. Mudá-la muda o comportamento, e por isso ela entra na versão do sistema.

? Você rodou `docker run --rm -it -e ANTHROPIC_API_KEY atlas atlas "..."`, aprovou, e o agente salvou um relatório. Onde está o arquivo depois que o comando termina?
- Na pasta `saidas/` do seu computador.
+ Em lugar nenhum: ele foi gravado dentro do contêiner, que o `--rm` apagou.
- No banco de checkpoints.
> Sem um volume montado, tudo o que o contêiner grava some com ele. Estado e arquivos de valor ficam do lado de fora.
:::
