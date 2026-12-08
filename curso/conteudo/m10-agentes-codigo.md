---
id: m10
titulo: Agentes de código
curto: Agentes de código
linha: engenharia
resumo: Agentes que escrevem e executam código. O módulo mostra por que código é a ferramenta mais versátil, como isolar a execução em sandboxes, um mini agente de código passo a passo e como trabalham o Claude Code e o Codex.
objetivos:
- Explicar por que agentes que escrevem código resolvem tarefas que ferramentas fixas não resolvem
- Comparar o CodeAgent e o ToolCallingAgent do smolagents
- Escolher o isolamento certo: checagem de caminhos, container ou microVM
- Construir e rodar um mini agente de código com aprovação e testes
- Usar agentes de código profissionais com permissões, contexto e revisão
---

@@ licao codigo-ferramenta-universal | Código como ferramenta universal | 13 min

Até aqui, cada capacidade nova do Atlas exigiu uma ferramenta nova: `calcular`, `consultar_vendas`, `buscar_documentos`. Funciona, mas cada pedido diferente exige que você preveja e escreva mais uma ferramenta.

E se o agente pudesse **escrever código** para resolver o problema? Código tem variáveis, laços, condições e milhares de bibliotecas prontas. É a ferramenta mais versátil que existe. Agentes que trabalham assim são chamados de [[agente de código|agentes de código]].

## JSON × código

Imagine a pergunta: "qual loja mais cresceu de fevereiro para março?". O Café Aurora tem três lojas.

:::cols
**Ação em JSON**

O agente pede [[ferramenta|ferramentas]] num formato fixo:

```json title="um passo do loop"
{"name": "vendas_da_loja", "input": {"loja": "Centro", "mes": "2026-02"}}
```

São seis chamadas (3 lojas × 2 meses). Mesmo que o modelo peça as seis de uma vez (as chamadas em paralelo do módulo 5), os seis resultados passam pela janela, e a comparação fica para a volta seguinte, com a conta feita pelo modelo ou por mais uma ferramenta.
|||
**Ação em código**

O agente escreve um programa que usa as mesmas ferramentas:

```python title="um passo só"
variacao = {}
for loja in ["Centro", "Jardins", "Praia"]:
    fev = vendas_da_loja(loja, "2026-02")
    mar = vendas_da_loja(loja, "2026-03")
    variacao[loja] = (mar - fev) / fev * 100
print(max(variacao, key=variacao.get))
```

Uma volta no loop, com laço, variáveis e conta exata.
:::

Essa ideia se chama [[CodeAct]]: as **ações** do agente são trechos de código executável, em vez de chamadas em JSON.

## Por que funciona tão bem

- **Os modelos sabem muito código.** Eles viram enormes quantidades de código no treinamento. Escrever Python é natural para eles.
- **Código compõe.** Um passo pode chamar várias ferramentas, guardar resultados em variáveis e decidir com `if`.
- **Os erros ensinam.** Quando o código falha, o [[traceback]] diz a linha e o motivo, e o modelo corrige no passo seguinte.
- **Menos voltas no loop.** Menos chamadas ao modelo significam menos custo e menos latência.

:::fonte
O artigo *Executable Code Actions Elicit Better LLM Agents* (CodeAct, 2024) comparou ações em código com ações em JSON e em texto, e as ações em código tiveram mais sucesso e precisaram de menos voltas nos testes dos autores. O curso gratuito *Building Code Agents with Hugging Face smolagents* (DeepLearning.AI, 2025) ensina a mesma ideia na prática.
:::

## Os dois agentes do smolagents

A biblioteca aberta [[smolagents]], da Hugging Face, oferece os dois estilos lado a lado. Você não precisa rodar este código: ele serve para comparar.

```python title="smolagents: os dois estilos (ilustrativo)"
from smolagents import CodeAgent, LiteLLMModel, ToolCallingAgent, tool

@tool
def vendas_da_loja(loja: str, mes: str) -> float:
    """Devolve o total vendido por uma loja em um mês.

    Args:
        loja: nome da loja, por exemplo "Centro".
        mes: mês no formato AAAA-MM.
    """
    return consultar_banco(loja, mes)   # sua função de verdade

modelo = LiteLLMModel(model_id="anthropic/claude-opus-5-5")

agente_json = ToolCallingAgent(tools=[vendas_da_loja], model=modelo)
agente_codigo = CodeAgent(tools=[vendas_da_loja], model=modelo,
                          additional_authorized_imports=["statistics"])

agente_codigo.run("Qual loja mais cresceu de fevereiro para março de 2026?")
```

- O `ToolCallingAgent` funciona como o loop do Atlas: o modelo pede ferramentas em JSON e o harness executa cada pedido.
- O `CodeAgent` escreve Python que chama `vendas_da_loja` como uma função comum. O parâmetro `additional_authorized_imports` libera bibliotecas extras. Por padrão, só um conjunto pequeno e seguro é permitido.

O `@tool` em cima da função é um *decorator*: ele recebe a função logo abaixo e devolve uma versão embrulhada dela. Aqui, o smolagents transforma a função numa ferramenta, usando o nome, os tipos e a [[docstring]] (o texto entre aspas triplas). Mais sobre decorators em [Python que aparece no curso](#ap-l05).

No código da coluna "Ação em código", `max(variacao, key=variacao.get)` percorre as chaves do dicionário e devolve a que tem o **maior valor**. O `key=` diz o que comparar: `variacao.get(loja)` devolve a variação daquela loja.

:::exercicio Escreva a ação em código
Faça você o papel do agente que escreve código. Escreva `loja_que_mais_cresceu(vendas: dict[str, tuple[float, float]]) -> str`:

- **Recebe** um dicionário de loja para uma tupla `(total de fevereiro, total de março)`.
- **Devolve** o nome da loja com a maior variação percentual de fevereiro para março.

Para conferir (números inventados):
```python
vendas = {"Centro": (60_000, 63_600), "Jardins": (70_000, 72_800), "Praia": (40_000, 46_000)}
print(loja_que_mais_cresceu(vendas))   # Praia (15%, contra 6% e 4%)
```
??? Dica
`for loja, (fev, mar) in vendas.items():` desempacota a chave e a tupla de uma vez. A variação é `(mar - fev) / fev * 100`. Guarde num dicionário e use o `max(..., key=...)` explicado acima.
??? Solução
```python
def loja_que_mais_cresceu(vendas: dict[str, tuple[float, float]]) -> str:
    variacao = {}
    for loja, (fev, mar) in vendas.items():        # cada valor é uma tupla (fevereiro, março)
        variacao[loja] = (mar - fev) / fev * 100
    return max(variacao, key=variacao.get)
```
O `_` em `60_000` é só um separador visual: para o Python, é o número 60000.
:::

## Quando NÃO usar código como ação

- **Ações com efeito colateral.** Enviar e-mail ou pagar exige controle fino e aprovação por ação. Uma ferramenta tipada é mais fácil de vigiar do que um programa que pode fazer qualquer coisa.
- **Sem um lugar seguro para rodar.** Código gerado por modelo **nunca** deve rodar solto na sua máquina ou no seu servidor. A próxima lição trata disso.
- **Tarefas simples.** Para "busque a política de reembolso", uma chamada em JSON é mais previsível e mais fácil de auditar.

:::nota2026
Os provedores trouxeram a ideia do CodeAct para dentro das APIs. Em novembro de 2025, a Anthropic lançou a chamada programática de ferramentas: o modelo escreve código que chama as suas ferramentas dentro de um container gerenciado, e os resultados intermediários nem passam pela janela de contexto. No mesmo mês, publicou o artigo *Code execution with MCP*, que aplica a mesma ideia aos servidores MCP. O padrão de 2026 é misto: ferramentas tipadas para ações sensíveis e código para análise e transformação de dados.
:::

:::quiz
? Qual é a principal vantagem de uma ação em código sobre uma ação em JSON?
- O código é sempre mais seguro.
+ Um único passo pode combinar várias ferramentas com laços, variáveis e condições.
- O código dispensa o uso de ferramentas.
> Em JSON, cada resultado volta para a janela e as contas ficam para a volta seguinte. Em código, o modelo compõe várias chamadas e contas num passo só.

? Para qual tarefa uma ferramenta tipada em JSON é melhor escolha do que código?
+ Enviar um e-mail para um cliente.
- Calcular a variação de vendas de todas as lojas.
- Transformar uma planilha em outro formato.
> Ações com efeito colateral pedem controle e aprovação por ação. Uma ferramenta específica é mais fácil de limitar e auditar.
:::

@@ licao sandboxes | Sandboxes: onde o código roda | 15 min

Um código escrito por um modelo pode fazer **tudo** o que o seu usuário do sistema pode: apagar arquivos, ler o `.env` com as suas chaves, instalar programas, enviar dados pela internet. Pode ser por erro, por uma alucinação ou por uma [[injeção de prompt]] escondida num arquivo.

A resposta é rodar esse código numa [[sandbox]]: um ambiente isolado, onde o estrago fica preso.

:::analogia
Pense numa caixa de luvas de laboratório: o pesquisador mexe em material perigoso através de luvas presas a uma caixa de vidro. Se algo derramar, derrama dentro da caixa. A sandbox é essa caixa para o código do agente.
:::

## Os níveis de isolamento

| Nível | Exemplo | Protege contra | Não protege contra |
|---|---|---|---|
| Checar caminhos no código | `caminho_seguro` do exemplo 08 | Argumentos de ferramenta como `../../.env` | O código que o agente manda rodar |
| Interpretador restrito | `LocalPythonExecutor` do smolagents | Imports perigosos óbvios | Truques para escapar; não é uma sandbox de segurança |
| Container | [[Docker]] sem rede, sem root | A maioria dos acidentes | Falhas no kernel (o núcleo do sistema operacional, que controla arquivos, memória e rede), que é compartilhado com a máquina |
| [[MicroVM]] | E2B (usa Firecracker) | Quase tudo: cada execução tem o próprio kernel | Erros de configuração, como liberar a rede toda |
| Sandbox do sistema operacional | Claude Code e Codex no seu computador | Escrever fora da pasta e acessar a rede sem permissão | Depende das regras que você configurar |

Uma regra prática: **quanto menos você confia no código, mais forte deve ser o isolamento**. Código que um modelo escreveu depois de ler conteúdo da internet merece o nível mais forte.

## O que limitar

:::cols
**Arquivos**

Só a pasta de trabalho. Nada de `.env`, `~/.ssh` ou pastas de outros projetos. De preferência, o sistema de arquivos todo como somente leitura, exceto a pasta de trabalho.
|||
**Rede**

Bloqueada por padrão. Se precisar instalar pacotes, use uma [[allowlist]] com poucos domínios. O [[egresso de rede]] é o caminho da [[exfiltração]], a terceira perna da tríade letal.
|||
**Recursos**

Limite de CPU, memória, número de processos e tempo. Um laço infinito não pode travar a sua máquina.
:::

E mais três hábitos: nunca coloque chaves de API dentro da sandbox, rode como um usuário sem privilégios e **descarte** a sandbox no fim de cada tarefa.

## Um container descartável

Este comando roda um script num container isolado:

```bash title="rodar código não confiável num container descartável"
docker run --rm \
  --network none \
  --read-only --tmpfs /tmp \
  --memory 512m --cpus 1 --pids-limit 128 \
  --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges \
  -v "$PWD/sandbox:/trabalho" -w /trabalho \
  python:3.12-slim python troco.py
```

Linha por linha:

- `--rm`: apaga o container quando termina.
- `--network none`: nenhuma rede. Nada sai e nada entra.
- `--read-only --tmpfs /tmp`: o sistema de arquivos do container fica somente leitura. Só aceitam escrita o `/tmp`, que some no fim, e a pasta montada em `/trabalho`.
- `--memory`, `--cpus`, `--pids-limit`: tetos de memória, CPU e processos.
- `--user`, `--cap-drop ALL`, `no-new-privileges`: sem root (o usuário administrador, que pode tudo) e sem poderes especiais.
- `-v ...:/trabalho`: a única pasta da sua máquina que o container enxerga, e ele pode alterá-la. Para só leitura, termine com `:ro`.

## Sandboxes na nuvem

Serviços como E2B, Modal e Daytona criam sandboxes sob demanda, por API. O E2B usa microVMs Firecracker, a mesma tecnologia do AWS Lambda.

```python title="executar código numa microVM do E2B (ilustrativo)"
from e2b_code_interpreter import Sandbox   # precisa da variável E2B_API_KEY

sandbox = Sandbox.create()                  # uma máquina nova e descartável
try:
    sandbox.files.write("troco.py", codigo_escrito_pelo_agente)
    execucao = sandbox.run_code("import troco; print(troco.troco(50, 37.5))")
    print(execucao.logs.stdout, execucao.error)
finally:
    sandbox.kill()                          # descarta tudo
```

No smolagents, basta um parâmetro: `CodeAgent(..., executor_type="e2b")`. Os nomes exatos das funções mudam entre versões dos SDKs, então confira a documentação da versão que você instalar.

:::fonte
O curso gratuito *Building Coding Agents with Tool Execution* (DeepLearning.AI com a E2B, dezembro de 2025) ensina a executar código de agentes em sandboxes na nuvem. A documentação do smolagents avisa que o `LocalPythonExecutor` não é uma barreira de segurança e recomenda executores remotos, como E2B, Docker e Modal.
:::

## A checagem de caminhos e seus limites

O mini agente da próxima lição tem esta função:

::arquivo exemplos/08_mini_agente_codigo.py#caminho_seguro

Ela resolve o caminho completo e confere se ele continua dentro da pasta `sandbox`. Isso bloqueia o [[path traversal]]: um pedido como `../../.env` tenta "subir" pastas até chegar a um arquivo proibido.

`Path` vem da biblioteca `pathlib`, explicada no módulo 0 e em [Bibliotecas do curso](#ap-l04). Duas chamadas dela fazem todo o trabalho aqui, e estão na ficha:

:::funcao def caminho_seguro(relativo: str) -> Path
Para que serve: Transforma o caminho pedido pelo modelo num caminho de verdade, mas só se ele continuar dentro da pasta `SANDBOX`.
Recebe: `relativo`, o caminho que veio nos argumentos da ferramenta, como `"troco.py"` ou `"testes/test_troco.py"` (`str`).
Devolve: o caminho completo e resolvido (`Path`), pronto para ler ou escrever.
Levanta: `ValueError("Caminho fora da sandbox")` se o caminho escapa da pasta.
Usa:
- `SANDBOX / relativo`: o operador `/` do `pathlib` junta pedaços de caminho.
- `.resolve()`: devolve o caminho absoluto (desde a raiz do disco), já sem os `..` e seguindo atalhos (links simbólicos).
- `.is_relative_to(SANDBOX)`: devolve `True` se o caminho fica dentro de `SANDBOX`.
Cuidado: se `relativo` for absoluto, como `"/etc/passwd"`, o `/` descarta a `SANDBOX` e o resultado é o próprio `/etc/passwd`. A checagem com `is_relative_to` pega esse caso também.
Exemplo:
```python
caminho_seguro("troco.py")      # .../exemplos/sandbox/troco.py
caminho_seguro("../../.env")    # ValueError: Caminho fora da sandbox
```
:::

:::exercicio A checagem de caminho, do seu jeito
Escreva `caminho_seguro(base: Path, pedido: str) -> bool`, uma versão que não levanta erro:

- **Recebe** a pasta permitida (`Path`) e o caminho pedido (`str`).
- **Devolve** `True` se o pedido, resolvido, fica dentro da pasta; `False` se escapa.

Para conferir, use uma pasta temporária chamada `sandbox`:
```python
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp) / "sandbox"
    base.mkdir()
    for pedido in ["troco.py", "testes/../troco.py", "../../.env", "/etc/passwd", "../sandbox-vizinha/segredo.txt"]:
        print(f"{pedido:32} {caminho_seguro(base, pedido)}")
# troco.py                         True
# testes/../troco.py               True
# ../../.env                       False
# /etc/passwd                      False
# ../sandbox-vizinha/segredo.txt   False
```
??? Dica 1: resolva os dois lados
Resolva o pedido **e** a base. Em alguns sistemas, como o macOS, a pasta temporária é um atalho, e só um lado resolvido não bate com o outro.
??? Dica 2: por que não comparar textos
`str(destino).startswith(str(base))` parece funcionar, mas aceita `../sandbox-vizinha/segredo.txt`: o texto `.../sandbox-vizinha` começa com `.../sandbox`. O `is_relative_to` compara pasta por pasta.
??? Solução
```python
from pathlib import Path

def caminho_seguro(base: Path, pedido: str) -> bool:
    destino = (base / pedido).resolve()
    return destino.is_relative_to(base.resolve())
```
O [Caderno 7 do laboratório](#lab-l08) tem este exercício com testes prontos.
:::

Só que essa proteção vale para os **argumentos das ferramentas** `ler_arquivo` e `escrever_arquivo`. A ferramenta `rodar_python` executa um programa, e o programa pode abrir qualquer arquivo que o seu usuário consegue abrir, inclusive o `.env` com a chave da API. Por isso o exemplo pede aprovação antes de rodar, roda o programa sem a chave nas [[variável de ambiente|variáveis de ambiente]] (próxima lição) e avisa no topo do arquivo que checar caminhos **não é** isolamento de verdade.

:::quiz
? O exemplo 08 confere caminhos com `caminho_seguro`. Por que isso não basta para rodar código com segurança?
- Porque `resolve()` não funciona no Windows.
+ Porque o código executado por `rodar_python` pode abrir qualquer arquivo que o usuário do sistema pode.
- Porque o modelo não consegue usar caminhos relativos.
> A checagem protege os argumentos das ferramentas de arquivo, não o que o programa faz depois de começar a rodar. Para isso é preciso um container ou microVM.

? Qual configuração de rede é a mais segura para uma sandbox de código?
+ Rede bloqueada por padrão, com uma allowlist pequena se for realmente necessário.
- Rede liberada, para o agente instalar o que precisar.
- Rede liberada só para HTTPS.
> A rede é o caminho para vazar dados. Bloquear por padrão corta a terceira perna da tríade letal.

? Qual é a diferença principal entre um container e uma microVM?
- O container é mais seguro porque é menor.
+ O container compartilha o kernel com a máquina; a microVM tem um kernel próprio.
- A microVM não consegue rodar Python.
> Com o kernel compartilhado, uma falha nele pode permitir escapar do container. A microVM cria uma fronteira mais forte.
:::

@@ licao mini-agente-codigo | Mão na massa: mini agente de código | 18 min

Hora de construir. Você vai rodar um agente que **escreve código, escreve testes, roda os testes e corrige até passarem**, tudo em cerca de 120 linhas de Python. É o mesmo princípio do Claude Code e do Codex, só que pequeno o bastante para ler inteiro.

## Onde fica

:::tree
projeto-atlas/
  exemplos/
    08_mini_agente_codigo.py   # o agente inteiro
    sandbox/                   # criada na primeira execução; o agente só mexe aqui
      troco.py                 # gerado pelo agente
      test_troco.py            # gerado pelo agente
:::

## Passo a passo pelo código

:::steps
--- A pasta de trabalho e as travas
O agente só trabalha dentro de `exemplos/sandbox`. A função `caminho_seguro` bloqueia caminhos que escapam da pasta, e `aprovar` pergunta a você no terminal.

::arquivo exemplos/08_mini_agente_codigo.py:22-34

`Path(__file__).parent` é a pasta do próprio script: `__file__` guarda o caminho do arquivo que está rodando. E `mkdir(exist_ok=True)` cria a pasta sem reclamar se ela já existe.

:::funcao def aprovar(acao: str) -> bool
Para que serve: Pergunta no terminal se uma ação pode acontecer.
Recebe: `acao`, a descrição do que vai acontecer, como `"rodar: python -m pytest -q"` (`str`).
Devolve: `True` só se você digitar `s` (com espaços em volta ou maiúsculo também vale); `False` para qualquer outra resposta.
Cuidado: é a versão mínima do `AprovadorTerminal` do módulo 9. O padrão é **não**.
:::
--- Ferramentas de arquivo
Listar e ler não pedem aprovação. Escrever pede, e mostra quantos caracteres serão gravados. Repare que `escrever_arquivo` grava o conteúdo **completo**, e não um pedaço: é mais simples e evita edições pela metade.

::arquivo exemplos/08_mini_agente_codigo.py#escrever_arquivo

:::funcao def escrever_arquivo(e: dict) -> str
Para que serve: Cria ou sobrescreve um arquivo dentro da sandbox, depois da sua aprovação.
Recebe: `e`, o dicionário de argumentos que o modelo mandou, com `e["caminho"]` (relativo à sandbox) e `e["conteudo"]` (o texto completo do arquivo).
Devolve: uma mensagem para o modelo, como `"Arquivo troco.py salvo."`, ou o aviso de que você não aprovou.
Levanta: `ValueError`, vindo de `caminho_seguro`, se o caminho escapa da sandbox. O loop transforma esse erro num resultado com `is_error`.
Efeitos: grava o arquivo e cria as pastas do meio com `p.parent.mkdir(parents=True, exist_ok=True)`.
Cuidado: aqui toda ferramenta recebe o dicionário inteiro (`e`). No Atlas, o registro valida com Pydantic e passa cada argumento pelo nome; neste exemplo curto não há validação, e um argumento que falta vira um `KeyError`.
:::
--- A ferramenta que roda código
`rodar_python` chama o próprio Python com os argumentos que o modelo escolher, por exemplo `-m pytest -q`. Quatro cuidados: pede aprovação, roda sem a chave da API no ambiente, tem [[timeout]] de 60 segundos e devolve só o **final** da saída, onde costuma estar o erro, junto com o [[código de saída]].

Primeiro, o ambiente limpo. Um programa que você roda herda todas as [[variável de ambiente|variáveis de ambiente]] de quem o chamou. E o `load_dotenv()` do agente pôs a `ANTHROPIC_API_KEY` ali. Sem cuidado, o código que o modelo escreveu poderia ler a chave com uma linha. Por isso o exemplo monta um ambiente só com o que o Python precisa:

::arquivo exemplos/08_mini_agente_codigo.py:55-60

:::funcao def ambiente_limpo() -> dict[str, str]
Para que serve: Monta as variáveis de ambiente do programa que o agente vai rodar, sem segredos.
Recebe: nada.
Devolve: um `dict` com nome → valor, só das variáveis que estão em `VARIAVEIS_PERMITIDAS` (o caminho dos programas, a pasta do usuário, o idioma e as pastas temporárias). A chave da API e qualquer outra variável ficam de fora.
Usa:
- `os.environ`: as variáveis de ambiente do processo atual, que funciona como um dicionário. `.items()` devolve os pares (nome, valor).
- uma *dict comprehension* com `if`: `{nome: valor for nome, valor in ... if nome in VARIAVEIS_PERMITIDAS}` copia só os pares que passam no teste. Veja [Python que aparece no curso](#ap-l05).
Cuidado: é uma **lista do que pode**, não do que não pode. Uma lista do que não pode (tirar só a `ANTHROPIC_API_KEY`) deixaria passar o próximo segredo que alguém colocar no `.env`.
:::

Agora a ferramenta inteira:

::arquivo exemplos/08_mini_agente_codigo.py#rodar_python

:::biblioteca subprocess (vem com o Python)
Roda outro programa a partir do seu, como se você digitasse o comando no terminal, e espera ele terminar. Esse outro programa é um [[subprocesso]].

| Chamada | Recebe | Devolve |
|---|---|---|
| `subprocess.run(comando, cwd=pasta, env=variaveis, capture_output=True, text=True, timeout=60)` | o comando como **lista** (`["python", "-m", "pytest"]`), a pasta onde ele começa, as variáveis de ambiente que ele recebe (um `dict`; sem `env=`, recebe todas as suas), se deve guardar a saída, se a saída é texto e o limite em segundos | um `CompletedProcess`, depois que o programa termina |
| `r.returncode` | — | o código de saída (`int`): `0` deu certo, outro número deu erro |
| `r.stdout` e `r.stderr` | — | o que o programa escreveu na [[saída padrão]] e na saída de erro (`str` com `text=True`; sem ele, `bytes`) |
| `subprocess.TimeoutExpired` | — | o erro levantado quando o `timeout` estoura; o programa é encerrado antes do erro chegar a você |

Passar o comando como lista é mais seguro do que um texto só: nada passa pelo shell, então um `;` ou `&&` no meio vira um argumento comum, e não um segundo comando.
:::

:::biblioteca sys (vem com o Python)
Informações sobre o Python que está rodando agora.

| Chamada | Recebe | Devolve |
|---|---|---|
| `sys.executable` | — | o caminho do programa Python atual (`str`). Usar ele garante o mesmo Python e as mesmas bibliotecas do `uv run` |
| `sys.argv` | — | a lista de argumentos da linha de comando: `sys.argv[0]` é o nome do script e `sys.argv[1]`, o primeiro argumento depois dele |
:::

:::funcao def rodar_python(e: dict) -> str
Para que serve: Roda `python <argumentos>` dentro da sandbox, depois da sua aprovação, e devolve o resultado para o modelo ler.
Recebe: `e`, com `e["argumentos"]`: a lista de argumentos para o Python, como `["-m", "pytest", "-q"]`.
Devolve: um texto com `código de saída N` na primeira linha e, depois, os últimos 6.000 caracteres da saída (a normal e a de erro, juntas).
Levanta: `subprocess.TimeoutExpired` se o comando passar de 60 segundos. O loop transforma esse erro num resultado com `is_error`.
Usa:
- `[sys.executable, *args]`: o `*` espalha os itens de `args` dentro da lista nova, que fica `[python, "-m", "pytest", "-q"]`.
- `(r.stdout + r.stderr)[-6000:]`: um índice negativo conta do fim, então `[-6000:]` pega os últimos 6.000 caracteres.
- `env=ambiente_limpo()`: o programa recebe só as variáveis permitidas, sem a chave da API.
Cuidado: `cwd=SANDBOX` só muda a pasta onde o comando começa. O programa ainda pode abrir arquivos fora dela, inclusive o próprio `.env` pelo disco. O ambiente limpo fecha o caminho mais fácil para a chave, não todos. Isolamento de verdade é o container da lição anterior.
:::
--- Os esquemas das ferramentas
Um dicionário liga cada nome à função, à descrição e aos parâmetros. Os esquemas que a API espera são gerados a partir dele, sem repetir nada.

::arquivo exemplos/08_mini_agente_codigo.py:73-85

Cada valor do dicionário é uma tupla `(função, descrição, propriedades)`. A *list comprehension* de `SCHEMAS` desmonta tudo numa linha: `for n, (_, d, props) in FERRAMENTAS.items()` pega o nome `n`, ignora a função (`_` é o nome costumeiro para "não vou usar") e guarda a descrição `d` e as propriedades `props`. Já `list(props)` devolve as chaves do dicionário, então todos os parâmetros viram obrigatórios. Veja [Python que aparece no curso](#ap-l05).
--- O prompt de sistema
O prompt dá um método de trabalho: entender a pasta, escrever o código, escrever testes, **rodar** os testes e corrigir. A regra "só termine com os testes passando" transforma os testes em [[avaliação]] automática do próprio trabalho.

::arquivo exemplos/08_mini_agente_codigo.py:87-90
--- O loop
É o loop do módulo 5, escrito por extenso. Duas diferenças: no máximo 25 passos, e qualquer exceção numa ferramenta vira um resultado com `is_error`, para o modelo ler o erro e corrigir.

::arquivo exemplos/08_mini_agente_codigo.py:93-124

O loop fica dentro da função `main()`. As duas linhas do fim, `if __name__ == "__main__": main()`, só chamam `main()` quando você roda o arquivo. Quando um teste **importa** o arquivo para testar `rodar_python`, nada chama a API. Veja [Python que aparece no curso](#ap-l05).

`load_dotenv()` lê o `.env` e `anthropic.Anthropic()` cria o cliente, como no módulo 1. `FERRAMENTAS[b.name][0]` pega o primeiro item da tupla: a função. No `except`, `type(ex).__name__` é o nome do erro, como `ValueError`, e `{ex}` é a mensagem dele. A última linha junta os blocos de texto da resposta final, como no módulo 1.
:::

## Rodando

Na pasta `projeto-atlas`, com a chave de API no `.env`:

```bash title="terminal"
uv run python exemplos/08_mini_agente_codigo.py "crie troco.py com uma função que calcula o troco e um teste com pytest"
```

:::atencao Este exemplo chama a API de verdade
Cada execução gasta tokens. O limite de 25 passos e as aprovações protegem o seu bolso. Leia cada pedido de aprovação antes de responder `s`.
:::

Você vai ver algo parecido com isto (o texto exato muda a cada execução):

```texto title="exemplo de saída"
[0] listar_arquivos {}
[1] escrever_arquivo {'caminho': 'troco.py', 'conteudo': 'def troco(valor_pago: float, total: fl
  [aprovação] escrever troco.py (612 caracteres)
  Permitir? (s/N) s
[2] escrever_arquivo {'caminho': 'test_troco.py', 'conteudo': 'import pytest\nfrom troco import
  [aprovação] escrever test_troco.py (845 caracteres)
  Permitir? (s/N) s
[3] rodar_python {'argumentos': ['-m', 'pytest', '-q']}
  [aprovação] rodar: python -m pytest -q
  Permitir? (s/N) s
[4] escrever_arquivo {'caminho': 'troco.py', ...}     # um teste falhou; o agente corrigiu
[5] rodar_python {'argumentos': ['-m', 'pytest', '-q']}

Criei troco.py com a função troco() e 5 testes em test_troco.py. Todos passam.
```

O passo 4 é o momento mais importante: o teste falhou, o agente leu o erro e corrigiu sozinho. Esse ciclo de **escrever, testar, ler o erro e corrigir** é o coração de todo agente de código.

## Uma pasta que some no fim

O exemplo usa sempre a mesma pasta `sandbox`, e o que um agente deixa lá fica para o próximo. A lição anterior recomendou o contrário: descartar o ambiente no fim de cada tarefa. Em Python, isso é uma [[pasta temporária]].

:::biblioteca tempfile (vem com o Python)
Cria arquivos e pastas temporários, num lugar do sistema feito para isso, com nomes que não se repetem.

| Chamada | Recebe | Devolve |
|---|---|---|
| `tempfile.TemporaryDirectory()` | nada (opcional: `prefix="atlas-"` para o começo do nome) | um objeto para usar com `with` |
| `with tempfile.TemporaryDirectory() as pasta:` | — | dentro do bloco, `pasta` é o caminho da pasta nova (`str`); no fim do bloco, a pasta e tudo o que tem dentro são apagados |

Como `pasta` é um `str`, use `Path(pasta)` para juntar caminhos com `/`. O executor de avaliações do módulo 11 usa a mesma ideia: cada tentativa roda numa pasta temporária, com memória nova.
:::

:::exercicio Um executor de código descartável
Escreva `rodar_isolado(codigo: str, segundos: float = 5) -> tuple[int, str]`:

- **Recebe** um programa Python (`str`) e o tempo máximo em segundos.
- Grava o código em `programa.py` numa pasta temporária e roda `python programa.py` **dentro dela**, com `timeout`.
- **Devolve** `(código de saída, final da saída)`, com no máximo 2.000 caracteres de saída. Se o tempo estourar, devolve `(-1, "tempo esgotado (5 s)")`, com o número de segundos usado.

Para conferir:
```python
print(rodar_isolado("print(2 + 2)"))                     # (0, '4\n')
codigo, saida = rodar_isolado("print('oi')\n1 / 0")
print(codigo, saida.splitlines()[-1])                   # 1 ZeroDivisionError: division by zero
print(rodar_isolado("while True: pass", segundos=1))    # (-1, 'tempo esgotado (1 s)')
```
??? Dica 1: as peças
`with tempfile.TemporaryDirectory() as pasta:` cria a pasta. `(Path(pasta) / "programa.py").write_text(codigo, encoding="utf-8")` grava o arquivo. `subprocess.run([sys.executable, "programa.py"], cwd=pasta, capture_output=True, text=True, timeout=segundos)` roda.
??? Dica 2: o tempo esgotado
Coloque o `subprocess.run` dentro de um `try` e pegue `except subprocess.TimeoutExpired:`. O programa já foi encerrado quando o erro chega.
??? Solução
```python
import subprocess
import sys
import tempfile
from pathlib import Path

def rodar_isolado(codigo: str, segundos: float = 5) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as pasta:
        (Path(pasta) / "programa.py").write_text(codigo, encoding="utf-8")
        try:
            r = subprocess.run([sys.executable, "programa.py"], cwd=pasta,
                               capture_output=True, text=True, timeout=segundos)
        except subprocess.TimeoutExpired:
            return -1, f"tempo esgotado ({segundos} s)"
    return r.returncode, (r.stdout + r.stderr)[-2000:]   # aqui a pasta já foi apagada
```
Isso ainda **não** é uma sandbox: o programa tem as permissões do seu usuário e pode ler qualquer arquivo seu. A pasta temporária só garante um começo limpo e nenhum resto no fim. Dois cuidados que o caderno 7 aplica:

- O programa herda as suas variáveis de ambiente, inclusive a chave da API, se ela estiver carregada. Passe só o mínimo com `env={"PATH": os.environ["PATH"]}` (no Windows, inclua também `SYSTEMROOT`, que o Python exige lá), como faz o `ambiente_limpo` do mini agente.
- O traceback mostra o caminho completo da pasta temporária, um detalhe da sua máquina (no Windows, ele inclui o nome do seu usuário). Antes de mandar a saída para um modelo ou um log, troque esse caminho por algo neutro.
:::

:::pratica
O [Caderno 7 do laboratório](#lab-l08) monta este executor passo a passo, limpa o caminho da pasta da saída e mostra os três casos: tudo certo, erro com traceback e laço infinito cortado pelo timeout.
:::

## O que falta para produção

O exemplo é didático. Compare com o que você aprendeu nos módulos anteriores:

| Falta | Por que importa | Onde aprender |
|---|---|---|
| Container ou microVM | O código roda com as permissões do seu usuário | Lição anterior |
| Orçamento em dólares | 25 passos com um modelo caro ainda custam dinheiro | Módulo 9 |
| Aviso ao bater o limite de passos | Hoje o loop só termina, sem dizer por quê | Módulo 9 |
| Tratamento de `max_tokens` | Um arquivo longo pode ser cortado no meio | Módulo 5 |
| Traces | Sem eles, é difícil entender por que o agente errou | Módulo 12 |

:::pratica Exercícios
1. Faça o agente avisar quando parar por limite de passos, como o Atlas faz com `max_passos`.
2. Restrinja `rodar_python` para aceitar só `-m pytest`, recusando qualquer outro comando.
3. Troque `subprocess.run` pelo `docker run` da lição anterior, para os testes rodarem num container sem rede. Atenção: a imagem `python:3.12-slim` não traz o pytest, e sem rede não dá para instalá-lo na hora. Antes, crie uma imagem com ele: um `Dockerfile` com `FROM python:3.12-slim` e `RUN pip install pytest`, depois `docker build -t sandbox-pytest .`. Use `sandbox-pytest` no lugar de `python:3.12-slim`. Você precisa do Docker instalado (módulo 14).
:::

:::quiz
? Por que `rodar_python` devolve só o final da saída do comando?
+ Porque o erro costuma aparecer no final, e a saída inteira poderia encher a janela de contexto.
- Porque a API não aceita textos com mais de 6.000 caracteres.
- Porque o começo da saída é sempre vazio.
> Tracebacks e resumos de testes ficam no fim. Cortar o começo economiza tokens sem perder o que o modelo precisa para corrigir.

? Qual regra do prompt transforma os testes numa forma de autoavaliação?
- "Resuma o que fez em até 5 linhas."
+ "Só termine com os testes passando."
- "Entenda a pasta antes de começar."
> Com essa regra, o agente só considera a tarefa pronta quando um critério objetivo (os testes) confirma. Isso é feedback externo, como no módulo 4.
:::

@@ licao agentes-profissionais | Como funcionam os agentes de código profissionais | 16 min

Claude Code, Codex, Cursor e GitHub Copilot são agentes de código muito usados no dia a dia de quem programa. Por dentro, eles fazem o mesmo que o seu mini agente: leem, editam, rodam e corrigem em loop. A diferença está no harness, muito mais completo.

Saber como eles funcionam ajuda de duas formas: você os usa melhor para construir o seu projeto, e aprende padrões de harness que valem para qualquer agente.

## O loop é o mesmo

:::flow loop repete até os testes passarem e a tarefa estar pronta
Ler | AGENTS.md, estrutura de pastas, busca com grep, leitura dos arquivos relevantes
Planejar | dividir a tarefa em passos; em tarefas grandes, pedir aprovação do plano
Editar | mudanças pequenas e localizadas, mostradas como diff
Rodar | testes, linters, o próprio programa
Corrigir | ler os erros e voltar a editar
:::

No fim, o agente entrega um resumo, um commit ou um [[pull request]].

## Como eles conhecem o seu projeto

- **Arquivos de instruções:** o `AGENTS.md` ou o `CLAUDE.md`, lidos no início de toda sessão (módulo 9).
- **Busca agêntica:** em vez de um índice vetorial, procuram com `grep` e leem arquivos sob demanda, em várias rodadas.
- **Skills e servidores MCP:** conhecimento sob demanda e acesso a outros sistemas, como o gerenciador de tarefas ou a documentação interna.
- **Subagentes:** um subagente explora uma parte do código com a própria janela de contexto e devolve só o resumo. A janela principal fica limpa (módulo 7).

## Permissões

Esses agentes trabalham no seu computador, com acesso aos seus arquivos e ao seu terminal. Por isso todos têm um sistema de [[permissões]]. Os nomes mudam de ferramenta para ferramenta, mas a escada é parecida:

| Nível | O agente faz sozinho | Quando usar |
|---|---|---|
| Só planejar | Lê e propõe, sem editar nada | Explorar um código desconhecido, discutir a abordagem |
| Pedir antes de tudo | Mostra cada edição e cada comando antes | Primeiras tarefas, projetos sensíveis |
| Editar livre, comandos com aprovação | Edita na pasta do projeto; comandos pedem OK | O dia a dia |
| Tudo liberado | Edita e roda qualquer coisa | Só dentro de um container ou VM descartável |

Duas peças completam o sistema:

- **Regras de permitir e negar.** Por exemplo: permitir `uv run pytest` sem perguntar e negar sempre a leitura de `.env`. Juntas, essas regras formam uma [[política de permissão]].
- **[[Hook|Hooks]].** Scripts que o harness roda antes ou depois de cada ferramenta. Um hook pode bloquear `rm -rf`, rodar o formatador depois de cada edição ou registrar tudo num log.

:::exercicio Permitir, perguntar ou negar
Escreva `decidir(comando: str, politica: dict[str, list[str]]) -> str`, o coração de uma política de permissão:

- **Recebe** o comando que o agente quer rodar e a política: um dicionário com as listas `"negar"` e `"permitir"`, cada uma com começos de comando.
- **Devolve** `"negar"` se o comando começa com algum item de `"negar"`; senão, `"permitir"` se começa com algum item de `"permitir"`; senão, `"perguntar"`.
- Negar é conferido **primeiro**: quando um comando cai nas duas listas, o seguro é negar.

Para conferir:
```python
politica = {"permitir": ["uv run pytest", "git"], "negar": ["rm -rf", "cat .env", "git push"]}
for c in ["uv run pytest -q", "git push --force", "cat .env", "pip install requests", "cat ./.env"]:
    print(f"{c:22} -> {decidir(c, politica)}")
# uv run pytest -q       -> permitir
# git push --force       -> negar      (cai nas duas listas: negar vence)
# cat .env               -> negar
# pip install requests   -> perguntar
# cat ./.env             -> perguntar  (o mesmo arquivo, escrito de outro jeito!)
```
??? Dica
`comando.startswith(prefixo)` devolve `True` se o texto começa com o prefixo. `any(comando.startswith(p) for p in politica.get("negar", []))` confere a lista inteira. O `.get(chave, [])` evita erro se a política não tiver uma das listas.
??? Solução
```python
def decidir(comando: str, politica: dict[str, list[str]]) -> str:
    if any(comando.startswith(p) for p in politica.get("negar", [])):
        return "negar"
    if any(comando.startswith(p) for p in politica.get("permitir", [])):
        return "permitir"
    return "perguntar"
```
O último exemplo mostra o limite das regras por texto: `cat ./.env` lê o mesmo arquivo e escapa da regra. Por isso o padrão, quando nada combina, é **perguntar**, e não permitir. E por isso a sandbox continua necessária: as regras reduzem as perguntas, o isolamento segura o que escapar.
:::

:::nota2026
Desde 2025, o Claude Code e o Codex também oferecem sandbox no próprio computador, com recursos do sistema operacional: o agente só escreve na pasta do projeto e só acessa a rede com permissão. Com a sandbox ligada, dá para pedir menos aprovações sem perder a segurança.
:::

## Trabalho em paralelo: worktrees

Para rodar vários agentes ao mesmo tempo no mesmo repositório, cada um precisa da própria cópia dos arquivos. Senão, um sobrescreve o trabalho do outro. A solução do [[git]] se chama [[worktree]]:

```bash title="uma pasta e um branch para cada agente"
git worktree add ../atlas-ferramenta-clima -b ferramenta-clima
git worktree add ../atlas-relatorio-pdf -b relatorio-pdf
```

Cada pasta é uma cópia de trabalho ligada ao mesmo repositório, num *branch* próprio (uma linha separada de mudanças). Os agentes trabalham isolados, e você junta o resultado com um *merge* (a operação que une dois branches) ou um pull request. Os agentes na nuvem, como o Codex na nuvem e o Claude Code na web, fazem algo parecido: cada tarefa roda num container próprio e termina num pull request.

## Revisando o trabalho do agente

O agente diz "pronto, todos os testes passam". Isso é o começo da revisão, não o fim.

:::steps
--- Leia o diff inteiro
Cada linha mudada, não só o resumo. O [[diff]] mostra o que mudou de verdade.
--- Confira se os testes não foram enfraquecidos
Agentes às vezes "resolvem" um teste que falha mudando o teste, apagando uma verificação ou criando um caso especial só para ele passar. Desconfie de mudanças em `tests/` que você não pediu.
--- Rode tudo você mesmo, ou deixe o CI rodar
Testes, linters e avaliações. O módulo 14 mostra como automatizar isso com [[CI/CD]].
--- Procure o que não foi pedido
Dependências novas (risco de cadeia de suprimentos), arquivos fora do escopo, chaves no código, permissões alargadas.
--- Peça explicações
"Por que você mudou esta função?" é uma pergunta barata e costuma revelar mal-entendidos.
:::

## Quando não há API: agentes que usam o computador

Agentes de código trabalham com arquivos e terminal. Outra família trabalha com a **tela**: é o [[uso do computador]]. O modelo recebe uma captura de tela e decide uma ação, como clicar num ponto, digitar um texto ou rolar a página. O harness executa a ação e manda uma nova captura. É o mesmo loop de sempre, com o mouse e o teclado no papel de ferramentas. Na API da Anthropic, isso é um conjunto de ferramentas (`computer_toolset_20260801`). Agentes de navegador fazem o mesmo dentro de um navegador.

Serve para sistemas que não têm API, como um sistema antigo da empresa ou um site sem integração. Mas tem custos claros:

- **Lento e caro.** Cada passo envia uma imagem, e uma tarefa simples pode levar dezenas de passos.
- **Frágil.** Um botão que muda de lugar quebra o caminho.
- **Arriscado.** Qualquer página pode ter uma [[injeção de prompt]] escrita na tela, e o agente está com as mãos no mouse.

Regras práticas: se existe uma API ou um servidor MCP, use-o. Rode o agente numa máquina virtual ou num contêiner sem acesso aos seus dados pessoais. E peça [[humano no circuito|aprovação]] antes de comprar, enviar ou apagar.

## Usando com o Atlas

O `AGENTS.md` do Atlas foi escrito para isso. Um bom pedido para um agente de código:

```prompt title="pedido para um agente de código"
<tarefa>
Adicione ao Atlas uma ferramenta `ticket_medio` que calcula o ticket médio
de uma loja num mês, a partir de data/vendas.csv.
</tarefa>

<criterios_de_pronto>
- Segue o padrão de src/atlas/tools/ (modelo Pydantic + função + descrição).
- Tem teste em tests/test_ferramentas.py chamando a ferramenta pelo registro, sem modelo.
- `uv run pytest -q` passa.
- Não altera nenhum teste existente.
</criterios_de_pronto>
```

Repare na estrutura: a tarefa e os **critérios de pronto**, que o agente pode conferir sozinho. É o mesmo princípio do "só termine com os testes passando" do mini agente.

:::fonte
Documentação pública do Claude Code e do Codex (permissões, sandbox, hooks, subagentes e worktrees). Anthropic, *Effective harnesses for long-running agents* (novembro de 2025). OpenAI, *Harness engineering* (fevereiro de 2026).
:::

:::quiz
? Por que usar um worktree para cada agente quando vários trabalham em paralelo?
+ Para cada agente ter a própria cópia dos arquivos num branch próprio, sem sobrescrever o trabalho do outro.
- Para os agentes compartilharem a mesma janela de contexto.
- Porque o git não permite dois commits no mesmo dia.
> Agentes na mesma pasta editam os mesmos arquivos e se atrapalham. Worktrees dão uma pasta e um branch a cada um, e você junta tudo no fim.

? O agente diz que todos os testes passam. Qual é o próximo passo mais importante?
- Fazer o merge imediatamente.
+ Ler o diff e conferir se os testes não foram alterados para passar.
- Pedir ao agente para rodar os testes de novo.
> Testes passando só provam algo se os testes continuam testando o que deviam. Agentes às vezes enfraquecem testes para fazê-los passar.

? Em qual situação faz sentido liberar todas as permissões de um agente de código?
- Sempre que a tarefa for urgente.
- Quando o projeto tiver poucos arquivos.
+ Quando ele roda dentro de um container ou VM descartável, sem acesso aos seus dados.
> Sem aprovações, a proteção precisa vir do isolamento. Num ambiente descartável e sem segredos, o pior caso fica contido.
:::
