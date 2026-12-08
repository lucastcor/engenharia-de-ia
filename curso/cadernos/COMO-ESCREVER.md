# Como escrever um caderno do laboratório

Os cadernos Jupyter ficam em `projeto-atlas/notebooks/`, mas **não são editados lá**. Cada um é gerado
a partir de um arquivo Python em `curso/cadernos/fonte/`, que é mais fácil de revisar e comparar.

```bash
cd curso
python cadernos/gerar.py          # gera todos os cadernos
python cadernos/gerar.py 04       # só os que começam com 04
```

O Python que roda o gerador precisa ter `nbformat`, `nbclient`, `ipykernel` e o pacote `atlas` instalados.
No projeto, use: `uv run --group notebooks python ../curso/cadernos/gerar.py` (de dentro de `projeto-atlas/`).
O gerador executa o caderno do começo ao fim e grava as saídas. Se uma célula der erro, a geração falha.

## Formato do arquivo-fonte

É o formato "percent", o mesmo do Jupytext e do VS Code:

```python
# %% [markdown]
# # Caderno 4 · Ferramentas
#
# Texto em markdown. Cada linha começa com "# ".

# %%
import json
print(json.dumps({"a": 1}))

# %% tags=["requer-chave"]
# chama o modelo
resposta = cliente.messages.create(...)
```

| Marcador | O que faz |
|---|---|
| `# %% [markdown]` | célula de texto |
| `# %%` | célula de código; roda na geração e grava a saída |
| `# %% tags=["requer-chave"]` | chama a API. **Não roda** na geração (fica sem saída). Comece com `# chama o modelo`. |
| `# %% tags=["exercicio"]` | o esqueleto que o aluno completa |
| `# %% tags=["solucao"]` | a resposta do exercício anterior; o código fica escondido no Jupyter |

## Regras

1. **Roda sem chave e sem custo.** Tudo o que não está marcado `requer-chave` precisa rodar offline.
   Nenhuma célula depois de uma `requer-chave` pode usar o que ela criou. Para estudar respostas,
   monte uma à mão com os tipos do SDK (`Message`, `TextBlock`, `ThinkingBlock`, `ToolUseBlock`, `Usage`)
   e diga no texto que é uma resposta montada para estudo.
2. **Explique antes de usar.** Antes da primeira célula que usa uma biblioteca ou função, uma célula de
   markdown diz para que ela serve e o que **recebe** e **devolve**. Prefira uma tabela
   `| Chamada | Recebe | Devolve |`. Comente no código as construções menos óbvias
   (`**dicionario`, `enumerate`, `:.3f`, `lambda`...).
3. **Exercícios na ordem certa:** enunciado (markdown) → `exercicio` → célula de teste → `solucao`.
   - O enunciado dá o nome da função, o que ela recebe e devolve, e uma dica.
   - O esqueleto tem a assinatura e `...  # escreva aqui`.
   - O teste usa `assert` com mensagem (`assert x == y, f"Veio {x!r}"`) e imprime algo quando passa.
   - O gerador roda a solução no lugar do esqueleto para gravar a saída do teste e depois devolve o esqueleto.
   - Cada `exercicio` precisa de uma `solucao` depois dele, antes do próximo exercício.
4. **Pequeno e focado.** De 15 a 30 células, 2 a 4 exercícios. Um caderno ensina a peça mais importante
   do módulo, não o pipeline inteiro. Use o código do `atlas` quando ele já existe, e mostre
   como ele funciona por dentro.
5. **Saídas limpas.** Nunca imprima caminhos absolutos (o gerador recusa `/Users/`, `/home/`, `C:\Users`),
   chaves ou dados pessoais. Para arquivos temporários, use `tempfile.TemporaryDirectory()` e imprima só nomes relativos.
   Saídas determinísticas: sem horário atual, números aleatórios sem semente ou ids aleatórios na tela.
6. **Sem sintaxe do curso.** Nada de `[[termo]]`, `:::bloco` ou `::arquivo` dentro do caderno: é markdown comum.
7. **Português do Brasil**, falando direto com a pessoa ("você"), frases curtas.
   O título é `# Caderno N · Assunto` e a primeira célula diz qual módulo do curso ele acompanha.
8. Termine com um **Resumo** de 3 a 5 itens e o próximo caderno.

Para o modelo completo, veja `fonte/01_primeira_chamada.py`.
