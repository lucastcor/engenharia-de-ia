---
id: lab
titulo: Laboratório: cadernos Jupyter
curto: Laboratório
linha: laboratorio
resumo: Dez cadernos Jupyter para escrever, rodar e testar as peças mais importantes do curso com as próprias mãos. Cada um vem com as saídas gravadas, exercícios com teste e solução escondida.
objetivos:
- Rodar os cadernos no seu computador, com ou sem chave da API
- Escrever à mão as funções centrais de um agente e conferir com testes
- Ler as saídas gravadas para entender cada passo antes de rodar
---

@@ licao como-usar | Como usar os cadernos | 8 min

As lições explicam. Os [[cadernos Jupyter|cadernos]] são onde você **faz**. Cada caderno pega a peça mais importante de um ou dois módulos e quebra em passos pequenos: uma explicação, uma célula de código, a saída logo abaixo. No meio, exercícios para você escrever a função sem copiar, com um teste que diz se acertou.

Nesta página você vê cada caderno já rodado, com as saídas. Para escrever e rodar de verdade, abra no seu computador.

## Instalar e abrir

Os cadernos ficam em `projeto-atlas/notebooks/`. O Jupyter é uma dependência opcional do projeto, no grupo `notebooks`:

:::steps
--- Instale o grupo de dependências dos cadernos
```bash
cd projeto-atlas
uv sync --all-extras --group notebooks
```
Isso instala o JupyterLab e o [[kernel]] Python no mesmo ambiente do Atlas. Assim, `import atlas` funciona dentro dos cadernos. O `--all-extras` mantém o extra `mcp`: o `uv sync` deixa o ambiente exatamente como o comando pede, e sem essa opção o MCP seria desinstalado.
--- Abra o JupyterLab
```bash
uv run --group notebooks jupyter lab notebooks/
```
O navegador abre com a lista de cadernos. Clique em `01_primeira_chamada.ipynb`.
--- Prefere o VS Code?
Abra a pasta `projeto-atlas`, clique num arquivo `.ipynb` e escolha o ambiente `.venv` como kernel (canto superior direito).
:::

## Como rodar

- **Shift + Enter** roda a célula selecionada e passa para a próxima. Rode na ordem, de cima para baixo: uma célula usa o que as de cima criaram.
- Se algo ficar estranho, use **Kernel › Restart Kernel and Clear Outputs** e rode de novo desde o começo.
- As saídas que você vê ao abrir são as gravadas. Elas mudam quando você roda a célula.

## Os três tipos de célula especial

| Você vê | O que é | O que fazer |
|---|---|---|
| `# chama o modelo` na primeira linha | chama a API da Anthropic | precisa da chave no `.env`; custa frações de centavo. Sem chave, pule. |
| uma função com `...  # escreva aqui` | exercício | escreva o código no lugar do `...`, rode a célula e rode o teste logo abaixo |
| uma célula fechada, logo depois do teste | a solução | abra só depois de tentar. Rodar a solução substitui a sua função. |

O teste dá erro enquanto o exercício não estiver pronto. Isso é de propósito: o erro diz o que faltou. Quando passa, ele imprime o resultado.

:::dica Sem chave, quase tudo funciona
Os cadernos foram feitos para rodar **sem chave e sem custo**. Onde seria preciso uma resposta do modelo, eles montam uma resposta de exemplo com os mesmos tipos do SDK. As únicas células que precisam da chave são as marcadas com `# chama o modelo`, e nada depois depende delas.
:::

## Os cadernos

| Caderno | Acompanha | O que você escreve |
|---|---|---|
| [1 · A primeira chamada](#lab-l02) | módulo 1 | `texto_da_resposta`, `custo_simples` |
| [2 · O loop do agente](#lab-l03) | módulos 2 e 5 | `pedidos_de_ferramenta`, `montar_tool_result`, `loop` |
| [3 · Prompts e reflexão](#lab-l04) | módulos 3 e 4 | `montar_prompt`, `custo_com_cache`, `ciclo_de_reflexao` |
| [4 · Ferramentas](#lab-l05) | módulo 5 | `EntradaPreco`, `executar`, `calcular_seguro` |
| [5 · Workflows e multiagentes](#lab-l06) | módulos 6 e 7 | `encadear`, `rotear`, `em_paralelo` |
| [6 · Memória e busca](#lab-l07) | módulo 8 | `normalizar`, `idf`, `bm25` |
| [7 · Guardrails e harness](#lab-l08) | módulos 9 e 10 | `embrulhar_externo`, `caminho_seguro`, `decidir` |
| [8 · Avaliações](#lab-l09) | módulo 11 | `contem_todos`, `pass_at_k`, `taxa_de_acerto` |
| [9 · Observabilidade e inferência](#lab-l10) | módulos 12 e 13 | `cronometro`, `custo_total`, `tokens_por_segundo`, `percentil` |
| [10 · API e produção](#lab-l11) | módulos 14 e 15 | `adicionar_rota_versao`, `PedidoBusca`, `formatar_sse` |
| [11 · Operações: estado, busca e painel](#lab-l12) | módulos 17 e 18 | `chave_da_acao`, `recall_em_k`, `taxa_por_grupo` |

## De onde vêm os cadernos

Quem mantém o curso não edita os `.ipynb` à mão. Cada caderno é escrito como um arquivo Python comum em `curso/cadernos/fonte/` e gerado com `python cadernos/gerar.py`, que roda tudo e grava as saídas. Se quiser criar o seu próprio caderno, o guia está em `curso/cadernos/COMO-ESCREVER.md`.

@@ licao caderno-01 | Caderno 1 · A primeira chamada | 25 min

Você monta um pedido ao modelo, lê a resposta bloco a bloco e calcula quanto ela custou. É o caderno do [módulo 1](#m01). Os exercícios: juntar o texto de uma resposta ignorando o raciocínio e fazer a conta do custo à mão.

::caderno notebooks/01_primeira_chamada.ipynb

@@ licao caderno-02 | Caderno 2 · O loop do agente | 30 min

O caderno do [módulo 2](#m02) e da lição [O loop do agente do zero](#m05-l02). Você escreve, peça por peça, o loop que transforma um modelo num agente. No lugar do modelo entra um "cliente de mentira" com respostas roteirizadas, então dá para ver o histórico de mensagens crescendo a cada volta sem gastar nada. No fim, o mesmo roteiro roda no `Agente.executar` de verdade, com a ferramenta SQL do Atlas.

Exercícios: `pedidos_de_ferramenta`, `montar_tool_result` e o `loop` completo, com as três formas de parar (`end_turn`, `max_tokens` e o limite de passos).

::caderno notebooks/02_loop_do_agente.ipynb

@@ licao caderno-03 | Caderno 3 · Prompts e reflexão | 30 min

O caderno dos módulos [3](#m03) e [4](#m04). Você monta prompts com tags a partir de dados, vê como o Atlas carrega o prompt de sistema, coloca o `cache_control` no lugar certo do pedido e calcula quanto o cache economiza. Depois escreve o ciclo de reflexão (gerar, criticar, revisar) e roda o `refinar_relatorio` do Atlas com um cliente falso.

Exercícios: `montar_prompt`, `custo_com_cache` e `ciclo_de_reflexao`.

::caderno notebooks/03_prompts_e_reflexao.ipynb

@@ licao caderno-04 | Caderno 4 · Ferramentas | 30 min

O caderno do [módulo 5](#m05). Da classe Pydantic ao JSON Schema que vai para a API, o registro de ferramentas que nunca deixa uma exceção escapar, a calculadora segura com `ast` e as ferramentas reais do Atlas rodando sem chave, inclusive um erro de validação voltando como texto para o modelo.

Exercícios: `EntradaPreco` (uma classe Pydantic), o `executar` do registro, com testes dos três jeitos de dar errado, e `calcular_seguro`.

::caderno notebooks/04_ferramentas.ipynb

@@ licao caderno-05 | Caderno 5 · Workflows e multiagentes | 30 min

O caderno dos módulos [6](#m06) e [7](#m07). Quatro dos cinco workflows do módulo 6, com funções de mentira: encadeamento com portão de qualidade, roteamento, paralelização com `ThreadPoolExecutor` (e a prova de que fica mais rápido) e orquestrador → trabalhadores. O quinto, avaliador-otimizador, está no Caderno 3. O `rotear` e o `pesquisar_em_equipe` do Atlas rodam com clientes falsos.

Exercícios: `encadear`, `rotear` e `em_paralelo`.

::caderno notebooks/05_workflows_e_multiagentes.ipynb

@@ licao caderno-06 | Caderno 6 · Memória e busca | 30 min

O caderno do [módulo 8](#m08). Você escreve a busca [[BM25]] do zero e confere, nota por nota, que ela dá o mesmo resultado que a busca do Atlas nos documentos do Café Aurora. Depois usa a memória de longo prazo numa pasta temporária, vê um fato sobreviver de uma conversa para outra e entende por que a memória fica congelada durante a conversa.

Exercícios: `normalizar`, `idf` e `bm25`.

::caderno notebooks/06_memoria_e_busca.ipynb

@@ licao caderno-07 | Caderno 7 · Guardrails e harness | 30 min

O caderno dos módulos [9](#m09) e [10](#m10). As travas do Atlas funcionando de verdade: o embrulho do texto que vem de fora, a checagem que impede um caminho de sair da pasta, uma política que permite, pergunta ou nega, os limites de passos e de orçamento parando o agente, e um mini executor de código com tempo limite.

Exercícios: `embrulhar_externo`, `caminho_seguro` e `decidir`.

::caderno notebooks/07_guardrails_e_harness.ipynb

@@ licao caderno-08 | Caderno 8 · Avaliações | 30 min

O caderno do [módulo 11](#m11). Você troca o "parece que funciona" por números: lê os casos de avaliação do Atlas, roda os avaliadores por código, monta o prompt de um LLM-juiz, calcula pass@k e pass^k com `math.comb` e fecha uma tabela de resultados com o portão de CI.

Exercícios: `contem_todos`, `pass_at_k` e `taxa_de_acerto`.

::caderno notebooks/08_avaliacoes.ipynb

@@ licao caderno-09 | Caderno 9 · Observabilidade e inferência | 30 min

O caderno dos módulos [12](#m12) e [13](#m13). Você abre spans com o tracer do Atlas, roda uma execução inteira do agente sem chave e lê o trace que ela grava. Desse registro saem os números de produção: custo (inclusive com fallback), TTFT, tokens por segundo, p50 e p95, e as contas de cache e de lotes.

Exercícios: `cronometro`, `custo_total`, `tokens_por_segundo` e `percentil`.

::caderno notebooks/09_observabilidade_e_inferencia.ipynb

@@ licao caderno-10 | Caderno 10 · API e produção | 30 min

O caderno dos módulos [14](#m14) e [15](#m15). Você escreve uma API FastAPI do zero, com validação e testes sem subir servidor, monta eventos SSE e uma rota de streaming, entende a fila e a thread que ligam o agente ao gerador e, no fim, testa a API real do Atlas com um cliente falso.

Exercícios: `adicionar_rota_versao`, `PedidoBusca` e `formatar_sse`.

::caderno notebooks/10_api_e_producao.ipynb

@@ licao caderno-11 | Caderno 11 · Operações: estado, busca e painel | 30 min

O caderno dos módulos [17](#m17) e [18](#m18). Você guarda uma conversa em checkpoints e a continua depois de um "reinício", lê a linha do tempo de um turno que falhou e roda esse turno de novo a partir do estado anterior. Depois mede a busca nos documentos com as três buscas do Atlas, vê o limiar do cache semântico separar (ou confundir) duas perguntas parecidas, divide dez mil usuários num teste A/B e gera as métricas do painel a partir dos traces que o próprio caderno gravou. Tudo sem chave.

Exercícios: `chave_da_acao`, `recall_em_k` e `taxa_por_grupo`.

O mini-projeto de MLOps do [módulo 16](#m16) não tem caderno: ele é um projeto à parte, com os próprios testes, e você o roda pelo terminal, de dentro de `mlops/`.

::caderno notebooks/11_operacoes.ipynb
