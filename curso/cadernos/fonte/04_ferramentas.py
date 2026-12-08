# %% [markdown]
# # Caderno 4 · Ferramentas
#
# Neste caderno você escreve uma classe Pydantic e vê o JSON Schema que o modelo recebe, monta um registro de
# ferramentas que nunca deixa uma exceção escapar e escreve uma calculadora segura com `ast`. No fim, roda as
# ferramentas de verdade do Atlas, com chamadas certas e erradas, para ver o erro voltar como texto.
# Nada aqui chama a API: tudo roda sem chave e sem custo.
#
# **Como usar**
#
# - Rode uma célula com **Shift + Enter**. Rode na ordem, de cima para baixo.
# - Nos exercícios, escreva o seu código na célula do exercício, rode-a e rode a célula de teste logo abaixo.
#   O teste dá erro enquanto o exercício não estiver pronto: é de propósito.
# - Travou? A solução está na célula escondida logo depois do teste. Rodar a solução substitui o seu código.
#
# Corresponde ao **módulo 5** do curso.

# %% [markdown]
# ## 1. Da classe Pydantic ao JSON Schema
#
# O modelo só conhece uma ferramenta pelo nome, pela descrição e pelo **JSON Schema** da entrada. Você não
# escreve esse esquema à mão: escreve uma classe Pydantic e a biblioteca gera o esquema. A mesma classe depois
# confere os argumentos que o modelo mandou.
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `class Entrada(BaseModel)` | campos com tipo: `nome: tipo = padrão` | uma classe que valida dados |
# | `Field(default=..., ge=..., le=..., description=...)` | o padrão, os limites (`ge` é "maior ou igual", `le` é "menor ou igual") e a descrição | as regras do campo |
# | `Literal["a", "b"]` (de `typing`) | os valores aceitos | um tipo que só aceita esses valores |
# | `Entrada.model_json_schema()` | nada | o JSON Schema, como `dict` |
# | `Entrada.model_validate(dados)` | um `dict` | um objeto `Entrada` com os valores conferidos; se algo estiver errado, levanta `ValidationError` |
# | `objeto.model_dump()` | nada | os valores de volta como `dict` |
# | `erro.errors(include_url=False)` | nada | a lista de problemas; cada um é um `dict` com `loc` (o campo), `msg` (a mensagem) e `input` (o valor recebido) |
# | `json.dumps(dados, indent=2, ensure_ascii=False)` | um `dict` | o texto em JSON, com recuo e com os acentos legíveis |

# %%
import json
from typing import Literal

from pydantic import BaseModel, Field, ValidationError


class EntradaBusca(BaseModel):
    consulta: str = Field(description="Palavras-chave em português, ex.: 'política de reembolso'")
    limite: int = Field(default=3, ge=1, le=8, description="Quantos trechos devolver")
    ordem: Literal["relevancia", "data"] = "relevancia"


print(json.dumps(EntradaBusca.model_json_schema(), indent=2, ensure_ascii=False))

# %% [markdown]
# Compare a classe com o esquema:
#
# - `description` vem do `Field(description=...)`. É o que o modelo lê para entender o campo.
# - `ge=1, le=8` viraram `minimum` e `maximum`.
# - O `Literal` virou um `enum`: a lista de opções que o modelo vê antes de pedir.
# - Só `consulta` está em `required`. Quem tem valor padrão é opcional.
# - O Pydantic acrescenta um `title` em cada parte. O Atlas apaga o `title` de fora, porque o nome da ferramenta
#   já vai em `name`.
#
# Agora a validação. O Pydantic converte o que dá para converter sem dúvida (o texto `"5"` vira o número `5`)
# e recusa o resto, com **um erro para cada campo**.

# %%
certo = EntradaBusca.model_validate({"consulta": "reembolso", "limite": "5"})
print(repr(certo))           # repr mostra o objeto com todos os campos
print(certo.model_dump())    # de volta a um dict

try:
    EntradaBusca.model_validate({"limite": 50, "ordem": "aleatoria"})
except ValidationError as e:  # "as e" guarda a exceção na variável e
    for problema in e.errors(include_url=False):
        print(problema["loc"], "→", problema["msg"])

# %% [markdown]
# ### Exercício 1 · Um esquema à prova de erros
#
# Escreva a classe `EntradaPreco`, a entrada de uma ferramenta que diz o preço de um produto do cardápio:
#
# - `produto`: só pode ser `"espresso"`, `"cappuccino"`, `"pão de queijo"` ou `"cold brew"`, com uma descrição.
# - `quantidade`: um inteiro de 1 a 20, opcional, com padrão 1 e uma descrição.
#
# Dica: copie a forma de `EntradaBusca`. Um campo pode ter `Literal[...]` como tipo e `Field(...)` como valor
# ao mesmo tempo.

# %% tags=["exercicio"]
class EntradaPreco(BaseModel):
    ...  # escreva aqui

# %%
# Teste: rode depois de escrever a sua classe
esquema = EntradaPreco.model_json_schema()
props = esquema.get("properties", {})
assert "produto" in props and "quantidade" in props, f"Faltam campos. Vieram: {list(props)}"
assert props["produto"].get("enum") == ["espresso", "cappuccino", "pão de queijo", "cold brew"], props["produto"]
assert "description" in props["produto"] and "description" in props["quantidade"], "Falta a descrição de algum campo"
assert (props["quantidade"].get("minimum"), props["quantidade"].get("maximum")) == (1, 20), props["quantidade"]
assert esquema.get("required") == ["produto"], f"required veio {esquema.get('required')}"
assert EntradaPreco.model_validate({"produto": "cold brew"}).quantidade == 1, "O padrão da quantidade é 1"
try:
    EntradaPreco.model_validate({"produto": "chocolate quente", "quantidade": 50})
except ValidationError as e:
    erros = e.errors(include_url=False)
    assert len(erros) == 2, f"Deviam ser 2 erros, vieram {len(erros)}"
    for problema in erros:
        print(problema["loc"], "→", problema["msg"])
else:
    raise AssertionError("chocolate quente e quantidade 50 deviam ser recusados")
print("Tudo certo!")

# %% tags=["solucao"]
class EntradaPreco(BaseModel):
    produto: Literal["espresso", "cappuccino", "pão de queijo", "cold brew"] = Field(
        description="Produto do cardápio do Café Aurora")
    quantidade: int = Field(default=1, ge=1, le=20, description="Quantas unidades, de 1 a 20")

# %% [markdown]
# ## 2. Um registro de ferramentas
#
# O registro guarda as ferramentas pelo nome e executa o pedido do modelo. A regra de ouro: **nenhuma exceção
# escapa**. Todo problema vira texto, marcado como erro, e volta para o modelo se corrigir. São três casos:
#
# 1. o modelo pediu uma ferramenta que não existe;
# 2. os argumentos não passam na validação;
# 3. a função levanta uma exceção enquanto roda.
#
# Três construções de Python aparecem aqui:
#
# | Construção | O que faz |
# |---|---|
# | `lambda n: str(n * 2)` | uma função pequena, sem nome: recebe `n` e devolve `str(n * 2)` |
# | `Entrada, funcao = ferramentas[nome]` | separa uma tupla de dois itens em duas variáveis |
# | `funcao(**{"n": 3})` | os dois asteriscos abrem o `dict` em argumentos com nome: é o mesmo que `funcao(n=3)` |
# | `type(e).__name__` | o nome da classe da exceção, como `"ZeroDivisionError"` |
#
# Para testar, use duas ferramentas de brinquedo. Cada uma é uma tupla `(ClasseDeEntrada, funcao)`:

# %%
class EntradaDobro(BaseModel):
    n: int


class EntradaDivisao(BaseModel):
    a: float
    b: float


ferramentas = {
    "dobro": (EntradaDobro, lambda n: str(n * 2)),
    "dividir": (EntradaDivisao, lambda a, b: str(a / b)),   # b = 0 levanta ZeroDivisionError
}
print(sorted(ferramentas))

# %% [markdown]
# ### Exercício 2 · O executor
#
# Escreva `executar(ferramentas, nome, argumentos)`:
#
# - **Recebe** `ferramentas` (o `dict` acima), `nome` (`str`) e `argumentos` (`dict`).
# - **Devolve** uma tupla `(texto, erro)`: o texto da função e `False`, ou uma mensagem e `True`.
# - Nome desconhecido: `"Ferramenta 'triplo' não existe. Disponíveis: dividir, dobro"` (os nomes em ordem alfabética).
#   `sorted(ferramentas)` devolve as chaves do `dict` em ordem, e `", ".join(...)` junta tudo com vírgulas.
# - Argumentos inválidos: um texto que começa com `"Argumentos inválidos"` e traz os erros do Pydantic.
# - Exceção na função: `"Erro: ZeroDivisionError: ..."`, com o nome da exceção e a mensagem (o texto exato da mensagem muda com a versão do Python).
#
# Dica: três blocos, um para cada caso. Um `if nome not in ferramentas`, um `try/except ValidationError` em volta
# do `model_validate` e um `try/except Exception` em volta de `funcao(**args.model_dump())`.

# %% tags=["exercicio"]
def executar(ferramentas, nome, argumentos):
    ...  # escreva aqui

# %%
# Teste: rode depois de escrever a sua função
r = executar(ferramentas, "dobro", {"n": 3})
assert r is not None, "A função ainda não devolve nada (falta o return?)"
assert r == ("6", False), f"Veio {r!r}"
assert executar(ferramentas, "dobro", {"n": "4"}) == ("8", False), "O Pydantic converte '4' em 4"

texto, erro = executar(ferramentas, "triplo", {})
assert erro is True and texto == "Ferramenta 'triplo' não existe. Disponíveis: dividir, dobro", f"Veio {texto!r}"

texto, erro = executar(ferramentas, "dobro", {"n": "abc"})
assert erro is True and texto.startswith("Argumentos inválidos"), f"Veio {texto!r}"
print(texto)

texto, erro = executar(ferramentas, "dividir", {"a": 1, "b": 0})
assert erro is True and "ZeroDivisionError" in texto, f"Veio {texto!r}"
print(texto)
print("Tudo certo!")

# %% tags=["solucao"]
def executar(ferramentas: dict, nome: str, argumentos: dict) -> tuple[str, bool]:
    if nome not in ferramentas:
        return f"Ferramenta '{nome}' não existe. Disponíveis: {', '.join(sorted(ferramentas))}", True
    Entrada, funcao = ferramentas[nome]
    try:
        args = Entrada.model_validate(argumentos)
    except ValidationError as e:
        return f"Argumentos inválidos: {e.errors(include_url=False)}", True
    try:
        return funcao(**args.model_dump()), False
    except Exception as e:
        return f"Erro: {type(e).__name__}: {e}", True

# %% [markdown]
# Compare com o `executar` do Atlas, em `tools/base.py`. São os mesmos três blocos. As diferenças: as ferramentas
# moram num objeto `RegistroDeFerramentas`, cada uma é uma `Ferramenta` (com nome, descrição, classe de entrada e
# função), e a resposta é um `Resultado(conteudo, erro)` em vez de uma tupla.
#
# `inspect.getsource(funcao)` recebe uma função ou classe e devolve o código dela como texto:

# %%
import inspect

from atlas.tools import RegistroDeFerramentas

print(inspect.getsource(RegistroDeFerramentas.executar))

# %% [markdown]
# ## 3. Uma calculadora segura com `ast`
#
# Modelos erram contas de cabeça, então o Atlas dá a eles uma calculadora. A tentação é usar `eval(texto)`, que
# roda qualquer código Python, inclusive `__import__("os").remove(...)`. A saída segura: transformar o texto
# numa **árvore** e só aceitar os nós de que você precisa.
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `ast.parse(texto, mode="eval")` | uma expressão como texto | um `ast.Expression`; a raiz da árvore fica em `.body`. Texto que não é Python levanta `SyntaxError` |
# | `ast.dump(no, indent=2)` | um nó | um texto que descreve a árvore |
# | `isinstance(objeto, Classe)` | um objeto e uma classe (ou uma tupla de classes) | `True` se o objeto é daquela classe |
# | `type(no.op)` | um objeto | a classe dele, como `ast.Add`; serve de chave num `dict` |
# | `operator.add(a, b)`, `sub`, `mul`, `truediv` | dois números | `a + b`, `a - b`, `a * b`, `a / b` |
# | `operator.neg(a)` | um número | `-a` |
#
# Os nós que interessam: `Constant` (um valor, em `.value`), `BinOp` (uma conta com `.left`, `.op` e `.right`) e
# `UnaryOp` (um sinal na frente, com `.op` e `.operand`). Veja a árvore de uma conta e a de um ataque:

# %%
import ast
import operator

print(ast.dump(ast.parse("2 + 3 * 4", mode="eval").body, indent=2))
print()
print(ast.dump(ast.parse('__import__("os").getcwd()', mode="eval").body, indent=2))
print()
print(ast.dump(ast.parse("-5 + 2", mode="eval").body))

OPERADORES = {ast.Add: operator.add, ast.Mult: operator.mul}
no = ast.parse("2 + 3", mode="eval").body
print("\nfunção do +:", OPERADORES[type(no.op)].__name__, "→", OPERADORES[type(no.op)](2, 3))

# %% [markdown]
# A multiplicação ficou **dentro** da soma: a árvore já respeita a ordem das operações. O ataque virou `Call`,
# `Attribute` e `Name`, nós que a calculadora simplesmente não aceita.
#
# ### Exercício 3 · A calculadora
#
# Escreva `calcular_seguro(expressao)`:
#
# - **Recebe** uma expressão como texto (`str`).
# - **Devolve** o resultado (`int` ou `float`).
# - Aceita só números, `+ - * /`, parênteses e o sinal de menos na frente de um número (`-5`).
#   Qualquer outra coisa levanta `ValueError`.
#
# Dica: escreva uma função auxiliar `avaliar(no)` que chama a si mesma. Número: devolva `no.value` (confira com
# `isinstance(no.value, (int, float))`, porque `'ab'` também é um `Constant`). `BinOp`: calcule `avaliar(no.left)` e
# `avaliar(no.right)` e junte com a função do `operator`. `UnaryOp` com `ast.USub`: `operator.neg(avaliar(no.operand))`.
# Qualquer outro nó: `raise ValueError(...)`.

# %% tags=["exercicio"]
def calcular_seguro(expressao):
    ...  # escreva aqui

# %%
# Teste: rode depois de escrever a sua função
resultado = calcular_seguro("2 + 3 * 4")
assert resultado is not None, "A função ainda não devolve nada (falta o return?)"
assert resultado == 14, f"Veio {resultado!r}"
assert calcular_seguro("10 / 4") == 2.5
assert calcular_seguro("-5 + 2") == -3, "Falta tratar o sinal de menos (ast.UnaryOp com ast.USub)"
variacao = calcular_seguro("(72952.5 - 63598) / 63598 * 100")
assert abs(variacao - 14.708796) < 1e-6, f"Veio {variacao!r}"
print(f"Jardins, março contra Centro: {variacao:.2f}%")   # :.2f mostra duas casas decimais

for perigosa in ['__import__("os").getcwd()', "2 ** 1000", "abs(-3)", "x + 1", "'ab' * 3"]:
    try:
        calcular_seguro(perigosa)
    except ValueError:
        print("recusada:", perigosa)
    else:
        raise AssertionError(f"Devia levantar ValueError: {perigosa}")
print("Tudo certo!")

# %% tags=["solucao"]
import ast
import operator

OPERADORES = {
    ast.Add: operator.add, ast.Sub: operator.sub,
    ast.Mult: operator.mul, ast.Div: operator.truediv,
    ast.USub: operator.neg,
}


def avaliar(no: ast.AST) -> float:
    if isinstance(no, ast.Constant) and isinstance(no.value, (int, float)):
        return no.value
    if isinstance(no, ast.BinOp) and type(no.op) in OPERADORES:
        return OPERADORES[type(no.op)](avaliar(no.left), avaliar(no.right))
    if isinstance(no, ast.UnaryOp) and type(no.op) in OPERADORES:
        return OPERADORES[type(no.op)](avaliar(no.operand))
    raise ValueError("Só números e + - * / são permitidos")


def calcular_seguro(expressao: str) -> float:
    return avaliar(ast.parse(expressao, mode="eval").body)

# %% [markdown]
# ## 4. As ferramentas do Atlas, sem chave
#
# O `_avaliar` do Atlas, em `tools/utilidades.py`, é a sua função com dois operadores a mais: `%` e `**`. A
# potência passa por `_potencia`, que recusa expoentes acima de 100, porque `9 ** 9 ** 9` travaria o computador.
#
# Agora as ferramentas de verdade. Elas não chamam o modelo, então rodam aqui:
#
# | Chamada | Recebe | Devolve |
# |---|---|---|
# | `criar_registro(settings)` | a configuração (`Settings()` usa os valores padrão e não lê o `.env`) | um `RegistroDeFerramentas` com as 6 ferramentas |
# | `registro.nomes()` | nada | os nomes, em ordem alfabética |
# | `registro.obter(nome)` | um nome | a `Ferramenta`, ou `None` se não existir |
# | `ferramenta.schema()` | nada | o `dict` que vai em `tools=[...]`: `name`, `description` e `input_schema` |
# | `registro.executar(nome, argumentos)` | um nome e um `dict` | um `Resultado`, com `.conteudo` (`str`) e `.erro` (`bool`) |
#
# Cada ferramenta tem três marcas: `somente_leitura` (pode rodar em paralelo), `precisa_aprovacao` (pede o OK de
# uma pessoa) e `externo` (o texto vem de fora e é tratado como dado não confiável, no módulo 9).

# %%
from atlas.config import Settings
from atlas.tools import criar_registro

registro = criar_registro(Settings())
for nome in registro.nomes():
    f = registro.obter(nome)
    # {nome:18} ocupa 18 colunas; {valor!s:5} converte em texto e ocupa 5 colunas. Assim a tabela fica alinhada.
    print(f"{nome:18} leitura={f.somente_leitura!s:5}  aprovação={f.precisa_aprovacao!s:5}  externo={f.externo}")

print()
print(json.dumps(registro.obter("calcular").schema(), indent=2, ensure_ascii=False))

# %%
# Três chamadas certas. data_de_hoje e salvar_relatorio ficam de fora: a primeira muda a cada dia
# e a segunda grava um arquivo.
chamadas = [
    ("buscar_documentos", {"consulta": "prazo de reembolso", "limite": 1}),
    ("consultar_vendas", {"sql": "SELECT loja, ROUND(SUM(total), 2) AS faturamento FROM vendas "
                                 "WHERE data LIKE '2026-03%' GROUP BY loja ORDER BY faturamento DESC"}),
    ("calcular", {"expressao": "(72952.5 - 63598) / 63598 * 100"}),
]
for nome, argumentos in chamadas:
    r = registro.executar(nome, argumentos)
    print(f"== {nome} (erro={r.erro})")
    print(r.conteudo, end="\n\n")

# %%
# Agora pedidos errados, do jeito que o modelo às vezes faz. Nenhum derruba o programa: cada um volta como texto.
erradas = [
    ("buscar_documentos", {"consulta": "reembolso", "limite": 50}),   # passa do máximo (8)
    ("buscar_documentos", {}),                                       # falta a consulta
    ("consultar_vendas", {"sql": "SELECT valor FROM vendas"}),        # coluna que não existe
    ("calcular", {"expressao": '__import__("os").getcwd()'}),         # código no lugar de conta
    ("consultar_vendas", {"sql": "DELETE FROM vendas"}),              # tentativa de apagar
    ("voar", {"destino": "Lisboa"}),                                  # ferramenta que não existe
]
for nome, argumentos in erradas:
    r = registro.executar(nome, argumentos)
    print(f"== {nome} (erro={r.erro})")
    print(r.conteudo, end="\n\n")

# %% [markdown]
# Repare no `DELETE`: a ferramenta recusa levantando `ValueError("Recusado: ...")`, e o `except` do registro
# transforma isso num `Resultado` com `erro=True`. Uma recusa é um erro: assim o `is_error` avisa o modelo, e o
# trace conta a recusa junto com os outros erros.
#
# No loop do agente, cada `Resultado` vira um `tool_result`: o `conteudo` vai em `content` e o `erro` vai em
# `is_error`. Veja o erro de validação do jeito que o modelo o recebe:

# %%
r = registro.executar("buscar_documentos", {"consulta": "reembolso", "limite": 50})
tool_result = {"type": "tool_result", "tool_use_id": "toolu_01", "content": r.conteudo, "is_error": r.erro}
print(json.dumps(tool_result, indent=2, ensure_ascii=False))

# %% [markdown]
# Com esse texto, o modelo sabe qual campo errou (`limite`), qual era o máximo (8) e o que mandou (50). Na volta
# seguinte, ele pede de novo com um valor válido.
#
# ## Resumo
#
# - Uma classe Pydantic vira o JSON Schema da ferramenta: `Field` dá a descrição e os limites, `Literal` vira `enum`,
#   e campo sem padrão entra em `required`.
# - A mesma classe valida os argumentos com `model_validate`, e `e.errors()` diz o campo, a mensagem e o valor recebido.
# - O registro trata três casos (nome, argumentos, exceção) e devolve sempre texto. Nenhuma exceção escapa.
# - Nunca use `eval` com texto do modelo: com `ast`, você só aceita os nós que conhece.
# - As ferramentas do Atlas rodam sem chave. O erro volta como `tool_result` com `is_error`, para o modelo se corrigir.
#
# **Próximo caderno:** Caderno 5 · Workflows e multiagentes.
