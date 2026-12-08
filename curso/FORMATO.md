# Formato do conteúdo (para quem escreve lições)

Cada módulo é um arquivo `conteudo/mNN-slug.md`. Para gerar o curso, rode `node build.mjs`. O build falha com uma mensagem clara quando encontra um termo de glossário, widget ou arquivo desconhecido.

## Cabeçalho do módulo

```
---
id: m05
titulo: Ferramentas (tool use)
curto: Ferramentas          # aparece no mapa (até ~18 caracteres)
linha: padroes              # fundamentos | padroes | engenharia | producao | operacoes
resumo: Uma ou duas frases sobre o que o módulo ensina.
objetivos:
- Explicar ...
- Construir ...
---
```

## Lições

Uma lição começa com uma linha:

```
@@ licao slug-da-licao | Título da lição | 12 min
```

Todo o texto até a próxima linha `@@ licao` pertence a essa lição.

## Markdown suportado

- Títulos `##` e `###`. Não use `#`, que é reservado ao título da lição.
- Parágrafos, **negrito**, *itálico*, `código` e [links](https://...).
- Listas com `-` ou `1.` (um nível de aninhamento com 2 espaços), tabelas `| a | b |` e citações `>`.
- Blocos de código com linguagem e título opcional:

    ```python title="src/atlas/agente.py"
    ...
    ```

  Linguagens com cores: `python`, `bash`, `json`, `toml`, `yaml`, `dockerfile`, `prompt` (destaca `<tags>`), `texto`.

## Glossário

`[[token]]` ou `[[tokens|texto exibido]]` vira um termo clicável com a definição. O termo precisa existir em `conteudo/glossario.md`, seja pelo nome ou por um sinônimo. Use na **primeira** vez que o termo aparece em cada lição. Para criar um termo novo, acrescente uma entrada no glossário:

```
## Termo
sinonimos: plural, sigla, outro nome
Definição em 1 a 3 frases simples, sem jargão não explicado.
```

## Blocos especiais

```
:::conceito Título opcional      (também: dica, atencao, analogia, pratica, fonte, nota2026, biblioteca)
Markdown normal aqui dentro (pode ter código).
:::

:::quiz
? Pergunta?
- alternativa errada
+ alternativa certa (exatamente uma por pergunta)
- alternativa errada
> Explicação mostrada depois da resposta.

? Segunda pergunta...
:::

:::flow loop Legenda opcional       (sem "loop" = linha reta; com "loop" = arco de volta e a legenda, ou a padrão)
Pergunta | o usuário escreve
Modelo | decide o próximo passo
Ferramenta | o seu código executa
:::

(Para dar uma cor a cada estação, ponha `{cor}` depois do nome: `Linha Azul {azul} | ...`.
Cores: azul, verm, amar, verde, laranja, cinza, roxo. Sem `{cor}`, o trilho todo usa a cor do módulo.)

:::tree
projeto-atlas/
  src/atlas/
    agente.py          # o loop do agente
  tests/
:::

:::steps
--- Crie a pasta
Texto e código do passo 1.
--- Instale as dependências
Texto e código do passo 2.
:::

:::cols
Coluna da esquerda (markdown)
|||
Coluna da direita (markdown)
:::
```

## Explicar o código para quem vai escrever à mão

A meta é que a pessoa consiga **escrever o código sem copiar**. Para isso, toda lição com código mostra
o que cada peça recebe e devolve, de onde ela vem e treina a escrita com um exercício.

### Biblioteca (no primeiro uso, em cada módulo)

```
:::biblioteca sqlite3 (vem com o Python)
Banco de dados SQL guardado num único arquivo. Não precisa instalar nem rodar servidor.

| Chamada | Recebe | Devolve |
|---|---|---|
| `sqlite3.connect(caminho)` | caminho do arquivo (`str` ou `Path`) | uma conexão |
| `conexao.execute(sql, valores)` | o SQL com `?` e uma tupla de valores | um cursor |
:::
```

Diga sempre **de onde vem**: "vem com o Python" (biblioteca padrão) ou "instalada pelo `uv sync`" (pacote externo, listado no `pyproject.toml`).

### Ficha de função ou classe

```
:::funcao def executar(self, nome: str, entrada: dict) -> ResultadoFerramenta
Para que serve: Roda uma ferramenta pelo nome e nunca deixa uma exceção escapar.
Recebe:
- `nome`: o nome que o modelo pediu (`str`).
- `entrada`: os argumentos que o modelo mandou (`dict`).
Devolve: um `ResultadoFerramenta` com `conteudo` (texto para o modelo) e `erro` (`True`/`False`).
Usa: `model_validate` do Pydantic para conferir a entrada.
Cuidado: um erro vira texto para o modelo ler; não derruba o loop.
:::
```

- A assinatura é a primeira linha, em Python. Se começar com `class `, a ficha vira "Ficha da classe".
- Campos aceitos, cada um no começo da linha: `Para que serve`, `Recebe`, `Devolve`, `Campos`,
  `Métodos`, `Usa`, `Levanta`, `Efeitos`, `Cuidado`, `Exemplo`, `Onde aparece`.
  O texto de um campo vai até o próximo campo e aceita markdown (listas, código).
- Use fichas para as funções e classes **principais** de cada lição (2 a 4 por lição), perto do `::arquivo` que as mostra.

### Exercício "faça na mão"

````
:::exercicio Junte o texto da resposta
Escreva `texto_da_resposta(resposta) -> str`, que junta os blocos de texto e ignora os outros tipos.
??? Dica
Percorra `resposta.content` e olhe `bloco.type`.
??? Solução
```python
def texto_da_resposta(resposta) -> str:
    return "".join(b.text for b in resposta.content if b.type == "text")
```
:::
````

- O enunciado fica visível. Cada linha `??? Rótulo` abre uma parte escondida (clique para ver).
- Precisa de pelo menos uma parte escondida (normalmente `??? Solução`). Dicas vêm antes da solução.
- O enunciado diz o nome da função, o que ela **recebe** e o que **devolve**, e como conferir.

### Caderno do laboratório

```
::caderno notebooks/01_primeira_chamada.ipynb
```

Mostra um caderno Jupyter do projeto, com as saídas gravadas. Os cadernos são escritos em `cadernos/fonte/`
e gerados com `python cadernos/gerar.py` (veja `cadernos/COMO-ESCREVER.md`).

## Código do projeto e widgets

```
::arquivo src/atlas/config.py                   arquivo inteiro
::arquivo src/atlas/agente.py#Agente.executar   uma classe, função ou método Python
::arquivo src/atlas/tools/base.py:10-40         intervalo de linhas
::caderno notebooks/01_primeira_chamada.ipynb   um caderno Jupyter, com as saídas
::widget loop-agente
```

Widgets disponíveis:
- `loop-agente`
- `tokenizador`
- `custo`
- `autonomia`
- `padroes`
- `janela-contexto`
- `prefill-decode`
- `latencia`
- `eval-lab`
- `passk`
- `trifecta`
- `projeto`

## Estilo de escrita

- Português do Brasil, frases curtas, você fala direto com a pessoa ("você").
- Todo termo técnico é explicado na primeira aparição, com glossário e analogia quando ajudar.
- Cada lição segue esta ordem:
  1. Por que isso importa: 1 ou 2 parágrafos.
  2. O conceito, com um diagrama (`flow`) ou widget.
  3. O código real do Atlas, com `::arquivo`, ou um exemplo curto.
  4. Erros comuns ou "quando não usar".
  5. Um quiz de 2 ou 3 perguntas.
- Números e fatos de 2025–2026 vêm com a fonte (`:::fonte`). Não invente estatísticas.
