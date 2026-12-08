---
id: m13
titulo: Inferência rápida e eficiente
curto: Inferência
linha: producao
resumo: O que acontece dentro do servidor quando um LLM responde, e como isso vira tempo e dinheiro. Você entende prefill, decode e KV cache, faz as contas de memória, conhece as técnicas dos servidores modernos, sobe um modelo aberto e aprende a otimizar o custo e a latência do seu agente.
objetivos:
- Explicar prefill e decode e por que cada fase tem um gargalo diferente
- Medir e interpretar TTFT, TPOT, throughput e goodput
- Calcular a memória do KV cache e dos pesos em diferentes precisões
- Explicar PagedAttention, prefix caching, quantização, decodificação especulativa e batching contínuo
- Servir um modelo aberto com uma API compatível com OpenAI e decidir quando isso compensa
- Aplicar as alavancas de custo e latência no próprio agente
---

@@ licao prefill-e-decode | Como um LLM gera texto: prefill e decode | 14 min

No módulo 1, você viu que um [[LLM]] gera texto um [[token]] de cada vez. Agora vamos abrir o capô. Entender o que acontece no servidor explica coisas que você sente no dia a dia: por que um prompt enorme demora para começar a responder, por que a resposta "digita" num ritmo constante, e por que respostas longas custam caro.

Essa parte do trabalho se chama [[inferência]]: usar o modelo já treinado para responder.

## As duas fases

Quase todos os LLMs atuais são [[transformer|transformers]]. Dentro deles, a operação central é a [[atenção]]: para gerar o próximo token, cada posição "olha" para todos os tokens anteriores e decide quais importam. Para isso, cada token produz dois vetores, chamados **chave** (K, de *key*) e **valor** (V, de *value*).

A geração de uma resposta acontece em duas fases bem diferentes:

:::flow
Prefill | lê o prompt inteiro de uma vez, em paralelo, e gera o 1º token
Decode | gera os tokens seguintes, um por vez, cada um dependendo dos anteriores
Fim | o modelo gera o token de parada ou atinge o limite
:::

- No **[[prefill]]**, todos os tokens do prompt já são conhecidos. A GPU processa todos juntos, numa grande multiplicação de matrizes. Essa fase é [[limitado por computação|limitada por computação]]: o gargalo é quantas contas a [[GPU]] faz por segundo. O tempo do prefill é a maior parte do [[TTFT]], o tempo até o primeiro token.
- No **[[decode]]**, cada token novo depende do anterior, então não dá para paralelizar dentro de uma mesma resposta. A cada passo, a GPU precisa ler **todos os pesos do modelo** da memória para gerar um único token. Essa fase é [[limitado por memória|limitada pela velocidade da memória]]. O tempo de cada passo é o [[TPOT]].

:::analogia
O prefill é como ler a prova inteira antes de começar: você passa os olhos por todas as questões de uma vez. O decode é escrever a resposta à mão, letra por letra. Por mais rápido que você leia, escrever continua sendo uma letra de cada vez.
:::

## O KV cache

Se, a cada novo token, o modelo recalculasse as chaves e os valores de todo o texto anterior, o trabalho cresceria sem parar. Em vez disso, ele guarda K e V de cada token já processado numa memória chamada [[KV cache]]. No passo seguinte, só o token novo é calculado, e o resto vem do cache.

O preço é memória. Clique em **Próximo** e acompanhe os cálculos com e sem o cache:

::widget prefill-decode

## Uma conta de guardanapo

Por que o decode depende tanto da memória? Faça a conta com um modelo de 8 bilhões de [[parâmetros]] guardado em 16 bits (2 bytes por parâmetro): são cerca de 16 GB de pesos. Para gerar **um** token, a GPU lê esses 16 GB.

Uma GPU de data center como a H100 lê cerca de 3,35 TB por segundo da sua memória. Então, para uma única resposta:

```texto title="limite do decode para uma resposta"
16 GB por token ÷ 3.350 GB/s ≈ 4,8 ms por token  →  no máximo ~200 tokens/s
```

É um teto teórico, que ignora o KV cache e outros custos. O ponto é que **as contas não são o gargalo, a leitura da memória é**. Isso explica uma ideia que vai aparecer o módulo todo: se a GPU já vai ler os pesos de qualquer jeito, vale aproveitar a mesma leitura para gerar tokens de **vários usuários ao mesmo tempo**. Isso é o [[batching contínuo|batching]], tema da lição 4.

:::fonte
Largura de banda de memória da H100 SXM: 3,35 TB/s, segundo a ficha técnica da NVIDIA. A divisão entre prefill limitado por computação e decode limitado por memória é descrita, por exemplo, no artigo do DistServe (Zhong et al., OSDI 2024, [arXiv:2401.09670](https://arxiv.org/abs/2401.09670)).
:::

:::exercicio O teto do decode
Escreva `teto_decode(parametros_bilhoes, bytes_por_parametro, banda_gb_s)`:

- **Recebe** o tamanho do modelo em bilhões de parâmetros, quantos bytes cada parâmetro ocupa (2 em 16 bits) e a velocidade de leitura da memória da GPU, em GB por segundo (todos `float`).
- **Devolve** o máximo de [[tokens por segundo]] de uma única resposta (`float`), supondo que cada token exige ler todos os pesos uma vez.

Para conferir: `teto_decode(8, 2, 3350)` dá cerca de 209, os "~200 tokens/s" da conta acima.
??? Dica
Primeiro, quantos GB são lidos por token: bilhões de parâmetros × bytes por parâmetro (1 bilhão de bytes é 1 GB). Depois, quantas vezes essa leitura cabe em um segundo.
??? Solução
```python
def teto_decode(parametros_bilhoes: float, bytes_por_parametro: float, banda_gb_s: float) -> float:
    gb_por_token = parametros_bilhoes * bytes_por_parametro    # 1 bilhão de bytes = 1 GB
    return banda_gb_s / gb_por_token

print(f"{teto_decode(8, 2, 3350):.0f} tokens/s")     # 209: modelo de 8B em 16 bits
print(f"{teto_decode(70, 2, 3350):.0f} tokens/s")    # 24: um modelo de 70B, também em 16 bits
print(f"{teto_decode(8, 0.5, 3350):.0f} tokens/s")   # 838: o de 8B com 4 bits por parâmetro (lição 4)
```
`:.0f` mostra o número sem casas decimais. Repare no último caso: com menos bytes por parâmetro, há menos para ler a cada token, e o teto sobe.
:::

## O que isso muda para você

| Você percebe | A causa | O que ajuda |
|---|---|---|
| Demora para começar com prompts grandes | prefill longo | [[prompt caching]], prompts mais enxutos |
| Resposta longa demora muito | muitos passos de decode | pedir respostas mais curtas, modelos mais rápidos |
| Saída custa mais que entrada | decode usa a GPU de forma menos eficiente | limitar tokens de saída |

Isso ajuda a entender por que, nos preços da API, o token de saída custa várias vezes o de entrada: no Opus 5.5, US$ 20 contra US$ 4 por milhão.

:::nota2026
Com o [[raciocínio adaptativo]], os modelos de 2026 geram tokens de raciocínio antes da resposta visível. Esses tokens também passam pelo decode, e são cobrados como saída. O primeiro texto que o usuário vê só aparece depois que o modelo termina de pensar. O [[esforço]] controla quanto ele pensa.
:::

:::quiz
? Por que o prefill é mais rápido por token do que o decode?
+ Porque no prefill todos os tokens do prompt são processados juntos, em paralelo
- Porque o prefill usa um modelo menor
- Porque o prefill não usa a GPU
> No prefill, o texto inteiro já é conhecido e a GPU calcula tudo numa passada. No decode, cada token depende do anterior, então é um de cada vez.

? Qual é o principal gargalo do decode?
- A quantidade de contas que a GPU faz por segundo
+ A velocidade de leitura da memória, porque os pesos são lidos de novo a cada token
- O tamanho do prompt
> O decode é limitado por memória: para cada token, todos os pesos passam da memória para os processadores, e há pouca conta a fazer com eles.

? O que o KV cache guarda?
- As respostas antigas para reutilizar em perguntas iguais
+ As chaves e os valores da atenção de cada token já processado, para não recalcular
- Os pesos do modelo
> O KV cache evita refazer a atenção sobre o texto anterior a cada novo token. Em troca, ocupa memória da GPU.
:::

@@ licao metricas-de-latencia | TTFT, TPOT, throughput e goodput | 17 min

"O agente está lento" pode significar coisas muito diferentes. Demora para começar? Digita devagar? Faz passos demais? Ou o servidor está atendendo gente demais? Para melhorar a velocidade, você precisa de nomes precisos para cada tipo de tempo.

## As quatro medidas

:::cols
**[[TTFT]]**: tempo até o primeiro token.

Vai do envio da pergunta até o primeiro pedaço da resposta. Depende sobretudo do prefill e da fila do servidor.
|||
**[[TPOT]]**: tempo por token de saída.

O intervalo médio entre um token e o seguinte, durante o decode. 60 [[tokens por segundo]] equivalem a um TPOT de cerca de 17 ms.
:::

:::cols
**[[Throughput]]**: vazão do servidor.

Quantos tokens (ou requisições) por segundo o servidor entrega, somando **todos** os usuários. É a medida de quem paga a GPU.
|||
**[[Goodput]]**: vazão útil.

Quantas requisições por segundo terminam **dentro das metas** de TTFT e TPOT. Resposta que estourou a meta não conta.
:::

Para uma única chamada, a conta aproximada é:

```texto title="tempo de uma chamada"
tempo total ≈ TTFT + TPOT × (tokens de saída − 1)
```

Com TTFT de 0,6 s, 60 tokens por segundo e 300 tokens de saída: 0,6 + 299 ÷ 60 ≈ 5,6 segundos. Num agente que faz 4 chamadas em sequência, isso se repete 4 vezes, mais o tempo das ferramentas.

## Throughput contra latência

Quem roda o servidor quer throughput alto: mais usuários por GPU, menos custo. Quem usa quer latência baixa. As duas coisas puxam para lados opostos. Juntar mais usuários no mesmo lote aumenta o throughput, mas cada passo de decode fica um pouco mais lento para cada um.

O goodput resolve esse impasse com uma pergunta só: "quantos usuários eu atendo **bem** por segundo?". Você fixa metas, os [[SLO|SLOs]] (por exemplo, TTFT abaixo de 2 s e TPOT abaixo de 50 ms), e maximiza quantos pedidos ficam dentro delas.

:::fonte
O conceito de goodput como "requisições por segundo que cumprem os SLOs de TTFT e TPOT" foi formalizado no DistServe (Zhong et al., OSDI 2024, [arXiv:2401.09670](https://arxiv.org/abs/2401.09670)).
:::

:::exercicio Conte o goodput
Escreva `goodput(pedidos, slo_ttft_s, slo_tpot_ms, segundos)`:

- **Recebe** `pedidos`, uma lista de tuplas `(ttft_em_segundos, tpot_em_ms)`, uma por requisição atendida; as duas metas (`float`); e quantos `segundos` durou a medição.
- **Devolve** quantas requisições por segundo ficaram **dentro das duas metas** (`float`).

Para conferir: com `pedidos = [(0.8, 30), (1.5, 45), (2.4, 20), (0.9, 60), (1.1, 35), (0.7, 25)]`, metas de 2 s e 50 ms e 2 segundos de medição, o goodput é `2.0`. O throughput, que conta tudo, seria `3.0`.
??? Dica
Percorra com `for ttft, tpot in pedidos:` (cada tupla vira duas variáveis) e conte os que passam em `ttft <= slo_ttft_s and tpot <= slo_tpot_ms`.
??? Solução
```python
def goodput(pedidos: list[tuple[float, float]], slo_ttft_s: float, slo_tpot_ms: float, segundos: float) -> float:
    dentro = sum(1 for ttft, tpot in pedidos if ttft <= slo_ttft_s and tpot <= slo_tpot_ms)
    return dentro / segundos

pedidos = [(0.8, 30), (1.5, 45), (2.4, 20), (0.9, 60), (1.1, 35), (0.7, 25)]
print(goodput(pedidos, 2.0, 50, 2.0))   # 2.0: 4 pedidos dentro das metas, em 2 segundos
print(len(pedidos) / 2.0)               # 3.0: o throughput conta todos
```
`sum(1 for ... if ...)` conta quantos itens passam no `if`.
:::

## Onde vai o tempo do seu agente

Na prática, quem usa uma API não controla o servidor. O que você controla é **quantas chamadas** faz, **quanto texto** pede e **o que roda em paralelo**. Mexa nos controles e veja onde o tempo vai:

::widget latencia

Algumas lições costumam aparecer:

- **Cortar um passo inteiro** geralmente economiza mais do que trocar por um modelo mais rápido, porque elimina um TTFT e uma geração completa.
- **Ferramentas em paralelo** só ajudam quando há mais de uma por passo e elas são independentes.
- **[[Streaming]]** não muda o tempo total, mas muda a **percepção**: o usuário vê as primeiras palavras logo e sabe que o sistema está trabalhando.

:::dica Latência percebida
Num agente, o usuário espera vários passos antes da resposta final. Mostrar o progresso ("consultando vendas…", "lendo a política de metas…") faz a espera parecer menor. O Atlas emite esses eventos pelo `_emitir`, e a API envia cada um ao navegador por [[SSE]].
:::

## Medindo o TTFT de verdade

Com streaming, você mede o TTFT no seu próprio código: é o tempo até chegar o primeiro pedaço de texto.

```python title="medir_ttft.py (exemplo, gasta tokens)"
import time
from anthropic import Anthropic

cliente = Anthropic()
inicio = time.perf_counter()
primeiro = None

with cliente.messages.stream(
    model="claude-haiku-5-5",
    max_tokens=500,
    messages=[{"role": "user", "content": "Explique o que é um cappuccino em 3 frases."}],
) as stream:
    for texto in stream.text_stream:
        if primeiro is None:
            primeiro = time.perf_counter() - inicio
    final = stream.get_final_message()

total = time.perf_counter() - inicio
saida = final.usage.output_tokens
print(f"TTFT: {primeiro:.2f} s | total: {total:.2f} s | {saida} tokens de saída")
print(f"Velocidade na geração: {saida / max(total - primeiro, 1e-6):.0f} tokens/s")
```

O que cada parte faz:

- `time.perf_counter()` é o relógio para medir intervalos, explicado na [lição de traces](#m12-l01). A conta é sempre "leitura de agora − leitura do início".
- `cliente.messages.stream(...)` recebe os mesmos parâmetros do `create`, mas é usado com `with`. Dentro do bloco, `stream.text_stream` entrega os pedaços de texto (`str`) assim que chegam, e `stream.get_final_message()` devolve a `Message` completa, com o `usage`. O SDK `anthropic` está em [Bibliotecas do curso](#ap-l04).
- `primeiro = None` antes do `for`, e `if primeiro is None` dentro dele, é um jeito de fazer algo **só na primeira volta**.
- `max(total - primeiro, 1e-6)` evita dividir por zero se a resposta inteira chegar num pedaço só. `1e-6` é 0,000001.

Rode algumas vezes: os números variam com a carga do servidor. É por isso que, em produção, você acompanha [[percentil|percentis]] e não uma medição só. Lembre também que, com raciocínio ativo, parte dos tokens de saída é raciocínio, gerado antes do primeiro texto visível.

:::exercicio TTFT e velocidade a partir dos instantes
Escreva `metricas_da_chamada(instantes, tokens_saida)`:

- **Recebe** `instantes`, a lista de momentos (em segundos, contados do envio) em que cada pedaço de texto chegou, em ordem; e `tokens_saida` (`int`), o `usage.output_tokens` da resposta.
- **Devolve** a tupla `(ttft, tokens_por_segundo)`, os dois `float`, com a mesma conta do script acima.

Para conferir: `metricas_da_chamada([0.6, 1.1, 3.0, 5.6], 300)` devolve `(0.6, 60.0)`. São os números do exemplo do começo da lição: TTFT de 0,6 s, 60 tokens por segundo e cerca de 5,6 s no total.
??? Dica
O TTFT é o primeiro instante (`instantes[0]`) e o fim é o último (`instantes[-1]`, a posição -1 é a última da lista). A velocidade é tokens ÷ (fim − TTFT).
??? Solução
```python
def metricas_da_chamada(instantes: list[float], tokens_saida: int) -> tuple[float, float]:
    ttft = instantes[0]                       # o primeiro pedaço
    fim = instantes[-1]                       # o último pedaço
    return ttft, tokens_saida / (fim - ttft)

print(metricas_da_chamada([0.6, 1.1, 3.0, 5.6], 300))   # (0.6, 60.0)
```
:::

:::pratica
No [Caderno 9 do laboratório](#lab-l10), você calcula TTFT e tokens por segundo a partir de uma lista de eventos de streaming simulados, com teste, e tira o p50 e o p95 de uma lista de latências.
:::

## Erros comuns

:::atencao
- **Otimizar a métrica errada.** Se o problema é o agente fazer 8 passos, trocar de modelo para ganhar 10% de TPOT quase não muda nada.
- **Medir uma vez.** A latência de uma API varia. Meça muitas vezes e olhe p50 e p95.
- **Confundir throughput com velocidade para o usuário.** Um servidor com throughput enorme pode estar entregando respostas lentas para cada pessoa.
:::

:::quiz
? Uma chamada tem TTFT de 1 s, gera 50 tokens por segundo e produz 201 tokens. Qual é o tempo total aproximado?
- 2 s
+ 5 s
- 201 s
> Tempo ≈ TTFT + (tokens − 1) ÷ velocidade = 1 + 200 ÷ 50 = 5 segundos.

? O que o goodput mede que o throughput não mede?
+ Quantas requisições por segundo terminam dentro das metas de latência
- Quantos tokens por segundo o servidor gera no total
- Quanto custa cada token
> O throughput conta tudo o que sai. O goodput só conta o que saiu dentro dos SLOs, que é o que importa para o usuário.

? O streaming reduz o tempo total de uma resposta?
- Sim, porque o modelo gera mais rápido
+ Não, mas o usuário vê as primeiras palavras muito antes, e a espera parece menor
- Sim, porque o servidor pula o prefill
> O tempo total é o mesmo. O streaming melhora a latência percebida, mostrando o texto à medida que é gerado.
:::

@@ licao kv-cache-e-paged-attention | KV cache, PagedAttention e prefix caching | 17 min

O KV cache evita recalcular a atenção, mas ocupa memória da GPU. E memória da GPU, a [[VRAM]], é o recurso mais disputado de um servidor de inferência: ela decide quantos usuários cabem ao mesmo tempo e quão longos podem ser os contextos. Nesta lição você faz as contas e conhece as técnicas que os servidores modernos usam para não desperdiçar nada.

## Quanto ocupa o KV cache

Para cada token, cada camada do modelo guarda um vetor K e um vetor V. A conta é:

```texto title="memória do KV cache por token"
2 (K e V) × camadas × cabeças KV × dimensão por cabeça × bytes por número
```

Para um modelo da classe de 8 bilhões de parâmetros, como o Llama 3 8B (32 camadas, 8 cabeças KV, dimensão 128), em 16 bits (2 bytes):

```texto title="Llama 3 8B, FP16"
2 × 32 × 8 × 128 × 2 bytes = 131.072 bytes ≈ 128 KB por token
```

| Modelo | KV por token | 8 mil tokens | 128 mil tokens |
|---|---:|---:|---:|
| classe 8B (32 camadas) | 128 KB | 1 GB | 16 GB |
| classe 70B (80 camadas) | 320 KB | 2,5 GB | 40 GB |

Releia a última coluna: **uma única** conversa de 128 mil tokens num modelo de 8B ocupa 16 GB só de KV cache, o mesmo que os pesos do modelo inteiro. Com dez usuários assim, nenhuma GPU comum dá conta.

:::fonte
Arquitetura do Llama 3 8B e 70B (número de camadas, 8 cabeças KV, dimensão 128) segundo a configuração publicada pela Meta em 2024. Os valores da tabela são contas a partir desses números, em FP16.
:::

:::conceito Por que "cabeças KV" e não só "cabeças"
Modelos antigos tinham uma cabeça de K e V para cada cabeça de atenção. Os modelos atuais usam [[grouped-query attention]]: várias cabeças de atenção compartilham as mesmas K e V. O Llama 3 8B tem 32 cabeças de atenção, mas só 8 cabeças KV, o que divide o KV cache por 4.
:::

:::exercicio A memória do KV cache
Escreva `kv_cache_gb(tokens, camadas, cabecas_kv, dim_cabeca, bytes_por_numero=2)`:

- **Recebe** o número de tokens da conversa e os números da arquitetura (todos `int`), mais os bytes por número (2 em FP16, o valor padrão).
- **Devolve** a memória do KV cache em GB (`float`), contando 1 GB como 1024³ bytes, como na tabela acima.

Para conferir: `kv_cache_gb(8_192, 32, 8, 128)` dá `1.0` (classe 8B com 8.192 tokens, os "8 mil" da tabela) e `kv_cache_gb(131_072, 80, 8, 128)` dá `40.0` (classe 70B, "128 mil tokens").
??? Dica
Use a fórmula da lição para os bytes de **um** token, multiplique pelos tokens e divida por `1024 ** 3` (`**` é potência). O `_` em `8_192` só separa os milhares: para o Python, é o número 8192.
??? Solução
```python
def kv_cache_gb(tokens: int, camadas: int, cabecas_kv: int, dim_cabeca: int, bytes_por_numero: float = 2) -> float:
    por_token = 2 * camadas * cabecas_kv * dim_cabeca * bytes_por_numero   # 2: um K e um V
    return tokens * por_token / 1024 ** 3

print(kv_cache_gb(8_192, 32, 8, 128))      # 1.0
print(kv_cache_gb(131_072, 80, 8, 128))    # 40.0
print(kv_cache_gb(65_536, 32, 8, 128))     # 8.0: a conta do quiz abaixo
print(kv_cache_gb(131_072, 32, 8, 128, bytes_por_numero=1))   # 8.0: o KV cache em FP8 (lição 4)
```
:::

## O problema do desperdício

Quando um pedido chega, o servidor não sabe quantos tokens a resposta vai ter. Os servidores antigos reservavam, para cada pedido, um bloco contínuo de memória do tamanho máximo possível. Se a resposta terminava cedo, o resto ficava reservado e vazio. E os buracos entre os blocos não serviam para ninguém.

O artigo do [[PagedAttention]] mediu que esses sistemas desperdiçavam de 60% a 80% da memória do KV cache.

## PagedAttention: memória em páginas

A solução veio dos sistemas operacionais. Em vez de um bloco contínuo grande, o KV cache de cada pedido é guardado em **páginas** pequenas, de tamanho fixo (por exemplo, 16 tokens cada), espalhadas em qualquer lugar da memória. Uma tabela diz onde está cada página.

:::flow
Pedido chega | ganha uma página
Página enche | ganha outra, em qualquer lugar livre
Tabela | anota a ordem das páginas de cada pedido
Pedido termina | as páginas voltam para a fila de livres
:::

:::analogia
É como um estacionamento. O jeito antigo reservava, para cada família, 10 vagas lado a lado, porque talvez viessem 10 carros. O jeito novo dá uma vaga por carro que chega, em qualquer lugar livre, e anota num caderno onde estão os carros de cada família.
:::

Com isso, o desperdício cai para quase nada, cabem muito mais pedidos ao mesmo tempo, e o throughput sobe. O [[vLLM]] nasceu desse artigo.

:::fonte
Kwon et al., *Efficient Memory Management for Large Language Model Serving with PagedAttention* (SOSP 2023, [arXiv:2309.06180](https://arxiv.org/abs/2309.06180)): sistemas anteriores desperdiçavam de 60% a 80% da memória do KV cache; o vLLM ficou abaixo de 4% de desperdício e alcançou de 2 a 4 vezes mais throughput com a mesma latência.
:::

## Prefix caching: não repita o mesmo começo

Muitos pedidos começam com o **mesmo texto**: o mesmo prompt de sistema, as mesmas definições de ferramentas, o mesmo documento. Se o KV cache desse começo já foi calculado uma vez, por que calcular de novo?

- O **vLLM** tem *automatic prefix caching*: reconhece blocos de prompt idênticos a pedidos anteriores e reaproveita as páginas do KV cache.
- O [[SGLang]] usa o [[RadixAttention]]: guarda todos os prefixos já processados numa árvore. Um pedido novo percorre a árvore até onde o texto coincide e só calcula o resto. Quando a memória enche, os ramos usados há mais tempo são descartados primeiro.

:::fonte
Zheng et al., *SGLang: Efficient Execution of Structured Language Model Programs* (2024, [arXiv:2312.07104](https://arxiv.org/abs/2312.07104)), que apresenta o RadixAttention.
:::

## A mesma ideia na API: prompt caching

O [[prompt caching]] da API da Anthropic é a versão "como serviço" dessa ideia: o provedor guarda o processamento do começo do seu prompt, e a leitura desse trecho custa muito menos e fica mais rápida. Mas só funciona se o começo for **exatamente igual** de uma chamada para outra.

O Atlas cuida disso em dois lugares. Primeiro, as ferramentas vão sempre na mesma ordem:

::arquivo src/atlas/tools/base.py#RegistroDeFerramentas.schemas

:::funcao def schemas(self) -> list[dict[str, Any]]
Para que serve: Devolve as ferramentas no formato que a API espera em `tools=[...]`, sempre na mesma ordem.
Recebe: nada além do próprio registro.
Devolve: uma lista de dicionários `{"name", "description", "input_schema"}`, em ordem alfabética de nome.
Usa: `self.nomes()`, que devolve `sorted(self._ferramentas)`, os nomes em ordem alfabética, e o método `schema()` de cada `Ferramenta` ([módulo 5](#m05-l04)).
Cuidado: um dicionário do Python guarda os itens na ordem em que entraram. Sem o `sorted`, registrar as ferramentas em outra ordem mudaria o começo do prompt e quebraria o cache.
:::

Depois, o prompt de sistema põe a parte estável primeiro, marcada para cache, e a parte que muda (a memória do usuário, que é congelada no começo de cada conversa) depois:

::arquivo src/atlas/agente.py#Agente._sistema

:::funcao def _sistema(self) -> list[dict[str, Any]]
Para que serve: Monta o prompt de sistema em blocos: a parte estável primeiro, marcada para cache, e a memória do usuário depois.
Recebe: nada além do próprio agente. Usa `self.sistema` (por padrão, o texto de `prompts/sistema.md`) e `self._memoria_congelada`.
Devolve: uma lista de blocos `{"type": "text", "text": ...}`. O primeiro leva `"cache_control": {"type": "ephemeral"}`. O segundo, com a memória entre as tags `<memoria_longo_prazo>`, só aparece se houver memória.
Cuidado: a memória entra congelada, numa "foto" tirada por `congelar_memoria()` quando a conversa começa. Se ela mudasse no meio da conversa, o prompt de sistema deixaria de ser idêntico entre as chamadas, e o cache de tudo o que vem depois dela se perderia.
:::

:::atencao A regra de ouro do cache
**O que não muda vem primeiro. O que muda vem por último.** Uma data, um horário ou um ID no começo do prompt de sistema muda a cada chamada e invalida o cache de tudo o que vem depois. Trocar a ordem das ferramentas faz o mesmo.
:::

:::quiz
? Um modelo da classe 8B usa cerca de 128 KB de KV cache por token em FP16. Quanto ocupa uma conversa de 64 mil tokens?
- 128 MB
+ Cerca de 8 GB
- Cerca de 64 GB
> 64 mil × 128 KB = 8.192 MB, cerca de 8 GB, só para essa conversa.

? Que problema o PagedAttention resolve?
+ O desperdício de memória causado por reservar blocos grandes e contínuos para cada pedido
- A lentidão do prefill
- A perda de qualidade da quantização
> Guardando o KV cache em páginas pequenas, alocadas sob demanda, quase nada fica reservado sem uso, e cabem mais pedidos na mesma GPU.

? Você colocou a data e a hora atual na primeira linha do prompt de sistema. O que acontece com o cache?
- Nada, o cache ignora datas
+ O começo muda a cada chamada, então o cache de tudo o que vem depois deixa de ser aproveitado
- O cache fica mais eficiente
> Prefix caching só reaproveita um começo idêntico. Informações que mudam devem ir para o final.
:::

@@ licao quantizacao-especulativa-batching | Quantização, decodificação especulativa e batching contínuo | 16 min

Três técnicas respondem por boa parte da eficiência dos servidores de inferência de 2026. Cada uma ataca um problema diferente: a **quantização** diminui a memória, a **decodificação especulativa** acelera cada resposta, e o **batching contínuo** atende mais gente ao mesmo tempo.

## Quantização: números com menos bits

Cada parâmetro do modelo é um número. A [[precisão numérica]] diz quantos bits são usados para guardá-lo. [[Quantização]] é guardar os mesmos pesos com menos bits.

| Precisão | Bytes por parâmetro | Modelo 8B | Modelo 70B |
|---|---:|---:|---:|
| FP16 / BF16 | 2 | 16 GB | 140 GB |
| FP8 / INT8 | 1 | 8 GB | 70 GB |
| INT4 | 0,5 | 4 GB | 35 GB |

A conta é direta: **parâmetros × bytes por parâmetro**. Só que esses são só os pesos. A memória total precisa somar o KV cache de todos os pedidos ao mesmo tempo e uma folga para o servidor.

Com a tabela, dá para responder perguntas práticas:

- Um modelo de 70B em FP16 (140 GB) **não cabe** numa GPU de 80 GB. Precisa de pelo menos duas.
- O mesmo modelo em INT4 (35 GB) cabe numa GPU de 80 GB e ainda sobra espaço para o KV cache.
- Um modelo de 8B em INT4 (4 GB) roda num notebook ou numa placa de vídeo de jogos.

:::exercicio Quanto ocupam os pesos
Escreva `memoria_pesos_gb(parametros_bilhoes, bits)`:

- **Recebe** o tamanho do modelo em bilhões de parâmetros (`float`) e quantos bits cada parâmetro usa (`int`: 16, 8 ou 4).
- **Devolve** a memória só dos pesos, em GB (`float`).

Depois, use a função para dizer quais combinações cabem numa GPU de 80 GB. Para conferir: `memoria_pesos_gb(70, 4)` dá `35.0` e `memoria_pesos_gb(8, 16)` dá `16.0`, como na tabela.
??? Dica
Bytes por parâmetro = bits ÷ 8. E bilhões de parâmetros × bytes por parâmetro = GB.
??? Solução
```python
def memoria_pesos_gb(parametros_bilhoes: float, bits: int) -> float:
    return parametros_bilhoes * bits / 8        # bits ÷ 8 = bytes por parâmetro

for parametros, bits in [(8, 16), (70, 16), (70, 8), (70, 4)]:
    gb = memoria_pesos_gb(parametros, bits)
    print(f"{parametros}B em {bits} bits: {gb:.0f} GB | cabe em 80 GB? {gb <= 80}")
# 8B em 16 bits: 16 GB | cabe em 80 GB? True
# 70B em 16 bits: 140 GB | cabe em 80 GB? False
# 70B em 8 bits: 70 GB | cabe em 80 GB? True
# 70B em 4 bits: 35 GB | cabe em 80 GB? True
```
"Cabe" aqui conta só os pesos. Os 70 GB do modelo em 8 bits deixam só 10 GB para o KV cache de todos os pedidos.
:::

:::analogia
É como a compressão de uma foto em JPEG. Uma compressão leve é impossível de notar a olho nu. Uma compressão forte deixa o arquivo pequeno, mas começam a aparecer borrões nos detalhes.
:::

Em geral, 8 bits fica muito perto da qualidade original e 4 bits perde um pouco mais, dependendo do modelo e do método (GPTQ e AWQ são métodos comuns para 4 bits). A perda costuma aparecer primeiro em tarefas difíceis, como raciocínio longo e uso de ferramentas. **Não confie em tabelas de terceiros: rode as suas avaliações** (módulo 11) com o modelo quantizado.

O próprio KV cache também pode ser quantizado. Em FP8, ele ocupa metade da memória, o que dobra quantos tokens cabem.

## Decodificação especulativa: chutar e conferir

O decode é lento porque gera um token por vez, e cada passo lê o modelo inteiro. A [[decodificação especulativa]] usa um truque: um [[modelo rascunho]], pequeno e rápido, gera vários tokens à frente. O modelo grande confere todos eles **numa passada só**, como se fosse um prefill.

:::flow loop
Rascunho | o modelo pequeno chuta 4 tokens: " a loja bateu a"
Conferência | o modelo grande avalia os 4 de uma vez
Aceita | mantém os chutes certos até o primeiro erro
Corrige | troca o primeiro chute errado pelo token do modelo grande
:::

Quando o rascunho acerta bastante, o modelo grande avança vários tokens por passada em vez de um. E o mais importante: o método foi desenhado para que o resultado tenha **a mesma distribuição** que o modelo grande teria sozinho. Você ganha velocidade sem perder qualidade.

Funciona melhor quando o texto é previsível: código, extração de dados, reescrever um texto com poucas mudanças. Variantes mais novas, como EAGLE e Medusa, usam "cabeças" extras no próprio modelo no lugar de um modelo rascunho separado.

:::fonte
Leviathan, Kalman e Matias, *Fast Inference from Transformers via Speculative Decoding* (ICML 2023, [arXiv:2211.17192](https://arxiv.org/abs/2211.17192)): acelerações de 2 a 3 vezes nos experimentos, com a mesma distribuição de saída do modelo original.
:::

## Batching contínuo: ninguém espera o mais lento

Na primeira lição você viu que, no decode, a GPU lê todos os pesos a cada passo. Se ela já vai ler, vale gerar o próximo token de **muitos pedidos** na mesma leitura. Isso é processar em lote (*batching*).

O jeito antigo, o batching estático, montava um lote e só aceitava pedidos novos quando **todos** do lote terminavam. Uma resposta de 2.000 tokens segurava as de 20.

O [[batching contínuo]] decide o lote **a cada passo** de decode. Terminou um pedido? Na hora entra outro no lugar.

:::cols
**Batching estático**

A mesa do restaurante só é liberada quando todos terminam de comer, mesmo que um esteja só no cafezinho.
|||
**Batching contínuo**

Cada cadeira liberada recebe um cliente novo imediatamente. O restaurante fica sempre cheio.
:::

Hoje, todo servidor sério de inferência usa batching contínuo, junto com o PagedAttention. Duas evoluções comuns em 2026:

- **[[Prefill em pedaços]]** (*chunked prefill*): um prompt enorme é dividido em partes, misturadas aos passos de decode dos outros pedidos, para que ninguém fique travado esperando.
- **Prefill e decode separados**: como as duas fases têm gargalos diferentes, alguns sistemas as rodam em GPUs diferentes, cada uma configurada para a sua fase. Essa ideia vem do DistServe.

:::fonte
Yu et al., *Orca: A Distributed Serving System for Transformer-Based Generative Models* ([OSDI 2022](https://www.usenix.org/conference/osdi22/presentation/yu)), que propôs o agendamento a cada iteração, base do batching contínuo.
:::

## Quando você usa uma API

Se você só chama a API da Anthropic, quem aplica essas técnicas é o provedor. Mesmo assim, entender as técnicas ajuda: explica por que respostas longas custam mais, por que o cache barateia a entrada, e o que esperar ao rodar um [[modelo aberto]] por conta própria (próxima lição).

:::quiz
? Um modelo de 70B em INT4 ocupa quanto, só de pesos?
- 140 GB
- 70 GB
+ 35 GB
> 70 bilhões × 0,5 byte = 35 GB. Ainda falta somar o KV cache e uma folga.

? Por que a decodificação especulativa não muda a qualidade da resposta?
+ Porque o modelo grande confere cada chute e o método mantém a mesma distribuição de saída dele
- Porque o modelo rascunho é tão bom quanto o grande
- Porque ela só é usada em textos curtos
> O modelo rascunho só propõe. O grande aceita ou corrige, de forma que o resultado segue a distribuição do modelo grande.

? Qual é a diferença central do batching contínuo?
- Ele processa um pedido de cada vez
+ Ele recompõe o lote a cada passo de decode, colocando pedidos novos assim que outros terminam
- Ele espera o lote encher antes de começar
> No batching estático, o lote espera o pedido mais longo. No contínuo, as vagas são ocupadas a cada passo, e a GPU fica sempre cheia.
:::

@@ licao servindo-modelos-abertos | Servindo modelos abertos | 16 min

Até aqui, o Atlas usou modelos de fronteira pela API. Mas há outra opção: baixar um [[modelo aberto|modelo aberto]] e rodá-lo no seu próprio computador ou servidor. Isso pode fazer sentido por privacidade, por custo em volume muito alto, ou para funcionar sem internet. Também traz trabalho e responsabilidades novas.

## As principais ferramentas

| Ferramenta | Onde roda | Para quê |
|---|---|---|
| [[vLLM]] | servidores com GPU | produção com muitos usuários; PagedAttention, batching contínuo, prefix caching |
| [[SGLang]] | servidores com GPU | produção; forte em reaproveitar prefixos (RadixAttention) e em saídas estruturadas |
| [[llama.cpp]] | CPU, GPU, Mac | rodar modelos quantizados em máquinas modestas; inclui o `llama-server` |
| [[Ollama]] | seu computador | o jeito mais simples de baixar e testar modelos com um comando |

O llama.cpp e o Ollama usam modelos no formato [[GGUF]], geralmente já quantizados. O vLLM e o SGLang carregam os pesos direto do Hugging Face, o maior repositório público de modelos.

## Uma API que todo mundo entende

Todas essas ferramentas oferecem uma [[API compatível com OpenAI]]: o mesmo formato de requisição em `/v1/chat/completions`. Na prática, trocar de servidor costuma ser só trocar o endereço. Os exemplos abaixo usam `curl` para não depender de nenhum SDK.

:::steps
--- Teste local com o Ollama
Instale o Ollama pelo site oficial e baixe um modelo pequeno. Ele fica disponível em `localhost:11434`.

```bash title="Terminal"
ollama run qwen3:8b
```

Em outro terminal, chame a API compatível com OpenAI:

```bash title="Terminal"
curl http://localhost:11434/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "qwen3:8b", "messages": [{"role": "user", "content": "O que é um cappuccino?"}]}'
```
--- Servidor de produção com o vLLM
Numa máquina Linux com GPU NVIDIA, instale o vLLM e suba o modelo. Usamos a porta 8001 porque a API do Atlas já usa a 8000.

```bash title="Terminal"
uv pip install vllm
vllm serve Qwen/Qwen3-8B --port 8001
```

A chamada é a mesma, só muda o endereço e o nome do modelo:

```bash title="Terminal"
curl http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "Qwen/Qwen3-8B", "messages": [{"role": "user", "content": "O que é um cappuccino?"}]}'
```
--- Ferramentas no modelo aberto
Para que o modelo use ferramentas, o vLLM precisa saber como ler as chamadas que ele gera. Cada família de modelos tem um formato. Para o Qwen, por exemplo:

```bash title="Terminal"
vllm serve Qwen/Qwen3-8B --port 8001 --enable-auto-tool-choice --tool-call-parser hermes
```

O Qwen3 também "pensa" antes de responder, por padrão. Para esse raciocínio não se misturar ao texto da resposta, acrescente `--reasoning-parser qwen3` (ou `deepseek_r1`, em versões mais antigas do vLLM). Consulte a documentação do vLLM e do modelo para os *parsers* certos.
:::

O SGLang segue a mesma ideia, com `python -m sglang.launch_server --model-path Qwen/Qwen3-8B --port 30000`, e o llama.cpp com `llama-server -m modelo.gguf --port 8080`.

:::fonte
Documentação oficial de [vLLM](https://docs.vllm.ai), [SGLang](https://github.com/sgl-project/sglang), [llama.cpp](https://github.com/ggml-org/llama.cpp) e [Ollama](https://ollama.com), consultada em dezembro de 2026. Comandos e opções mudam entre versões; confira a versão que você instalou.
:::

## Quantize, confira e meça

Hospedar bem é um ciclo de três passos, cada um com uma ferramenta aberta:

:::steps
--- Quantize
O LLM Compressor, do projeto vLLM, gera uma versão [[quantização|quantizada]] do modelo (por exemplo, com pesos em 4 bits ou em FP8) num formato que o vLLM carrega direto.
--- Confira a qualidade
Compare o modelo original e o quantizado no mesmo teste. O lm-evaluation-harness, da EleutherAI, roda benchmarks conhecidos, mas o teste que mais importa são as **suas** avaliações (módulo 11). Uma queda de 1 ponto num benchmark pode virar uma queda grande na sua tarefa.
--- Meça sob carga
Um servidor que responde bem a um usuário pode travar com cinquenta. Ferramentas como `vllm bench serve` e o GuideLLM disparam pedidos com concorrência crescente e medem o [[TTFT]], o tempo entre tokens e quantos tokens por segundo o servidor entrega no total. Procure o ponto em que a latência começa a subir rápido: essa é a capacidade real da sua GPU.
:::

O curso *Fast & Efficient LLM Inference with vLLM* (DeepLearning.AI com a Red Hat) tem laboratórios com esses passos.

## E o Atlas?

O Atlas fala com o SDK da Anthropic, que tem o próprio formato de mensagens e de ferramentas. Para usar um modelo aberto, você teria duas opções:

1. Escrever um adaptador que converte as mensagens e as ferramentas para o formato compatível com OpenAI.
2. Colocar um [[gateway de LLM]] na frente, que faz essa conversão e também permite [[fallback]] entre provedores.

Antes de trocar, rode as avaliações do módulo 11 com o modelo novo. Modelos abertos pequenos costumam ir bem em tarefas simples e perder em tarefas com muitos passos e ferramentas.

## Quando hospedar compensa

:::cols
**Pode compensar**

- Dados que não podem sair da empresa, por contrato ou lei
- Volume muito alto e **constante**, que mantém a GPU ocupada
- Necessidade de funcionar sem internet
- Um modelo ajustado para a sua tarefa ([[ajuste fino]])
- Controle total de versão: o modelo nunca muda sem você querer
|||
**Costuma não compensar**

- Volume baixo ou irregular: a GPU custa por hora, mesmo parada
- Tarefas de agente difíceis, onde os modelos de fronteira ainda são bem melhores
- Equipe sem experiência para operar GPUs, atualizações e segurança
- Quando você precisa de contextos muito longos com muitos usuários
:::

Faça a conta antes de decidir. Suponha uma GPU alugada a US$ 2 por hora (o preço real varia muito por provedor e modelo de GPU). Ligada o mês todo, são cerca de 730 horas, ou uns US$ 1.460 por mês, use você ou não. Compare com quanto você gastaria na API com o **seu** volume, e não se esqueça de somar o tempo das pessoas que vão operar o servidor.

:::exercicio API ou GPU própria?
Escreva `custo_mensal_api(perguntas_por_dia, tokens_entrada, tokens_saida, preco_entrada, preco_saida, dias=30)`:

- **Recebe** o volume (perguntas por dia), os tokens de entrada e de saída **por pergunta**, somando todos os passos do agente (`int`), os preços por milhão de tokens (`float`) e os dias do mês.
- **Devolve** o custo mensal na API, em dólares (`float`).

Para conferir: a equipe do quiz abaixo, com 200 perguntas por dia, 20.000 tokens de entrada e 1.000 de saída por pergunta no Opus 5.5 (US$ 4 e US$ 20 por milhão), gasta `600.0` por mês. Compare com os US$ 1.460 da GPU. Depois, descubra o [[ponto de equilíbrio]]: a partir de quantas perguntas por dia a GPU empataria?
??? Dica
Custo de uma pergunta = (entrada × preço de entrada + saída × preço de saída) ÷ 1.000.000. Depois, multiplique pelas perguntas por dia e pelos dias. Para o ponto de equilíbrio, divida o custo da GPU pelo custo mensal de **uma** pergunta por dia.
??? Solução
```python
def custo_mensal_api(perguntas_por_dia: int, tokens_entrada: int, tokens_saida: int,
                     preco_entrada: float, preco_saida: float, dias: int = 30) -> float:
    por_pergunta = (tokens_entrada * preco_entrada + tokens_saida * preco_saida) / 1_000_000
    return perguntas_por_dia * dias * por_pergunta

api = custo_mensal_api(200, 20_000, 1_000, 4.00, 20.00)
gpu = 2.00 * 730
print(f"API: US$ {api:.2f} por mês | GPU: US$ {gpu:.2f} por mês")   # API: US$ 600.00 por mês | GPU: US$ 1460.00 por mês
empate = gpu / custo_mensal_api(1, 20_000, 1_000, 4.00, 20.00)
print(f"A GPU empata a partir de {empate:.0f} perguntas por dia")    # 487
```
E essa conta ainda favorece a GPU: ela não inclui o tempo de quem opera o servidor, e um modelo aberto pequeno não faz o mesmo trabalho que o Opus 5.5.
:::

:::dica O meio-termo: roteamento
Muitas empresas usam os dois. Um [[roteamento|roteador]] manda pedidos simples (classificar, extrair, resumir) para um modelo aberto pequeno e barato, e pedidos difíceis para um modelo de fronteira. É a mesma ideia que o Atlas usa ao mandar conversas simples para o Haiku.
:::

:::quiz
? Qual é a vantagem de um servidor oferecer uma API compatível com OpenAI?
+ O mesmo código cliente funciona com vários servidores, trocando só o endereço e o nome do modelo
- O modelo fica mais inteligente
- Não é preciso GPU
> Com um formato comum, você troca Ollama por vLLM, ou um provedor por outro, sem reescrever a aplicação.

? Uma equipe recebe 200 perguntas por dia, em horário comercial, e não tem restrição de privacidade. Hospedar um modelo próprio numa GPU alugada provavelmente compensa?
- Sim, sempre sai mais barato que a API
+ Provavelmente não: a GPU custa por hora mesmo ociosa, e o volume é baixo
- Sim, porque modelos abertos são melhores em agentes
> Com volume baixo e irregular, a GPU fica parada a maior parte do tempo. A API, cobrada por token, tende a sair mais barata e exige menos operação.

? Para testar rapidamente um modelo aberto no seu notebook, qual ferramenta é a mais simples?
- vLLM com várias GPUs
+ Ollama
- Escrever um servidor de inferência do zero
> O Ollama baixa e roda o modelo com um comando e já expõe uma API local. O vLLM e o SGLang são pensados para servidores com GPU.
:::

@@ licao otimizando-o-agente | Otimizando o seu agente: custo e latência | 19 min

Você provavelmente não vai operar GPUs. Mas vai pagar a conta da API e ouvir reclamações de lentidão. A boa notícia: as maiores economias estão no **seu** código, não no servidor. Esta lição junta as alavancas que você tem, na ordem em que costumam valer a pena.

## Regra zero: meça antes

Toda otimização começa nos traces (módulo 12). Descubra onde vai o dinheiro e o tempo: quais passos são mais caros, quantos tokens vêm do cache, quantos passos uma tarefa típica leva. E toda otimização termina nas avaliações (módulo 11): ficar mais barato e errar mais não é otimizar.

:::flow loop
Medir | traces mostram onde vão custo e tempo
Mudar | uma alavanca de cada vez
Avaliar | a qualidade se manteve?
Comparar | custo e latência caíram de verdade?
:::

## As alavancas

### 1. Prompt caching

É a maior economia para agentes, porque cada passo do loop reenvia o prompt de sistema, as ferramentas e o histórico. No Opus 5.5, a entrada custa US$ 4 por milhão de tokens e a leitura do cache custa US$ 0,20, 20 vezes menos. A gravação no cache custa um pouco mais que a entrada normal (1,25 vez, no cache de 5 minutos), então o ganho vem das leituras seguintes.

O Atlas já usa cache em duas camadas: o prompt de sistema estável, marcado com `cache_control` (lição 3), e o `cache_control` automático na chamada, que guarda o histórico da conversa a cada passo. Confira nos traces se `cache_lido` está acima de zero.

### 2. O modelo certo para cada passo

Nem todo passo precisa do maior modelo. O Atlas usa três:

| Papel | Modelo | Por quê |
|---|---|---|
| Agente principal | Opus 5.5 (`modelo`) | planeja e usa ferramentas em várias etapas |
| Roteador e subagentes | Haiku 5.5 (`modelo_rapido`) | tarefas simples, muitas chamadas |
| Juiz das avaliações | Sonnet 5.5 (`modelo_juiz`) | bom julgamento, custo menor |

O [[esforço]] é outra alavanca: tarefas simples não precisam de esforço alto, que gera mais tokens de raciocínio.

### 3. Menos passos

Cada passo do loop paga um TTFT e reenvia o contexto. Ferramentas que devolvem dados já agregados (um `SUM` em vez de mil linhas) e descrições claras, que evitam tentativas erradas, cortam passos. O limite de passos (`max_passos`) e o [[orçamento]] protegem contra loops.

### 4. Ferramentas em paralelo

Quando o modelo pede várias ferramentas de leitura no mesmo passo, o Atlas roda todas ao mesmo tempo:

::arquivo src/atlas/agente.py#Agente._executar_ferramentas

Repare na condição: só roda em paralelo se **todas** forem somente leitura e nenhuma precisar de aprovação. Ações que mudam algo continuam em sequência, por segurança.

:::funcao def _executar_ferramentas(self, chamadas: list[Any]) -> list[dict[str, Any]]
Para que serve: Executa todas as ferramentas pedidas num passo e devolve os resultados juntos, em paralelo quando é seguro.
Recebe: `chamadas`, os blocos `tool_use` da resposta, cada um com `id`, `name` e `input`.
Devolve: uma lista de blocos `tool_result`, **na mesma ordem** das chamadas, prontos para voltar ao modelo numa única mensagem.
Usa:
- `self._executar_uma(chamada)` para cada pedido ([módulo 12](#m12-l01)).
- `ThreadPoolExecutor(max_workers=4)` e `pool.map(funcao, lista)`, da biblioteca `concurrent.futures` ([módulo 5](#m05-l04)): rodam a função em até 4 linhas de execução ao mesmo tempo e devolvem os resultados na ordem da lista.
Cuidado: o paralelo só acontece se houver mais de uma chamada e **todas** forem somente leitura, sem aprovação.
:::

A condição usa duas construções menos comuns ([Python que aparece no curso](#ap-l05)):

- `all(... for c in chamadas)` devolve `True` só se a condição valer para **todas** as chamadas. Ele para na primeira que falhar.
- `(f := self.registro.obter(c.name))` usa o operador `:=`, apelidado de "morsa". Ele guarda o resultado em `f` e, na mesma expressão, usa esse valor. Assim dá para testar `f is not None` e logo depois ler `f.somente_leitura`, sem chamar `obter` duas vezes.

### 5. Saídas mais curtas

O token de saída custa 5 vezes o de entrada. Pedir "responda em até 5 linhas" ou usar [[saída estruturada]] reduz o custo e o tempo de decode ao mesmo tempo.

### 6. Streaming

Não muda o custo nem o tempo total, mas muda muito a experiência: o usuário vê o progresso. O Atlas transmite texto e eventos de ferramentas.

### 7. Cache semântico

O [[cache semântico]] guarda respostas prontas e as devolve quando chega uma pergunta **parecida**, comparando [[embedding|embeddings]]. Uma resposta do cache custa quase nada e sai na hora. Mas tem riscos sérios:

- "Qual o faturamento de março?" e "Qual o faturamento de maio?" são muito parecidas e têm respostas diferentes.
- Dados mudam: a resposta de ontem pode estar errada hoje.

Use só para perguntas estáveis, como as políticas da empresa, com prazo de validade curto e um limite de semelhança bem alto.

### 8. API de lotes

Para trabalhos que não precisam de resposta imediata (relatórios noturnos, classificar milhares de comentários, as chamadas do juiz nas avaliações), a [[API de lotes]] custa 50% menos, e o desconto se soma ao do cache. A maioria dos lotes termina em menos de uma hora, mas o prazo máximo é de 24 horas. Não serve para o loop do agente, que precisa de cada resposta para decidir o passo seguinte.

:::fonte
Preços e regras da Anthropic em dezembro de 2026: Opus 5.5 a US$ 4 de entrada e US$ 20 de saída por milhão de tokens, leitura de cache a US$ 0,20; gravação de cache a 1,25 vez a entrada (5 minutos) ou 2 vezes (1 hora); API de lotes com 50% de desconto, resultados em até 24 horas. Veja as páginas de [preços](https://platform.claude.com/docs/en/about-claude/pricing) e de [processamento em lotes](https://platform.claude.com/docs/en/build-with-claude/batch-processing), porque os valores mudam.
:::

## Faça as contas

:::exercicio A economia do cache
Escreva `custo_prefixo(passos, tokens_prefixo, preco_entrada, preco_leitura, com_cache)`:

- **Recebe** quantas chamadas o agente faz (`passos`), o tamanho do começo fixo do prompt (sistema + ferramentas) em tokens, os preços por milhão de entrada e de leitura de cache (`float`) e se o cache está ligado (`bool`).
- **Devolve** quanto custa enviar só esse começo fixo em todas as chamadas, em dólares (`float`).

Sem cache, todas as chamadas pagam o preço de entrada. Com cache, a 1ª chamada grava (1,25 × o preço de entrada) e as outras leem. Para conferir: com 6 passos, 8.000 tokens e os preços do Opus 5.5 (US$ 4,00 e US$ 0,20), sem cache dá `0.192` e com cache dá `0.048`, uma economia de 75%.
??? Dica
Com cache: (tokens × entrada × 1,25 + (passos − 1) × tokens × leitura) ÷ 1.000.000. Comece com `if not com_cache:` e devolva a conta simples.
??? Solução
```python
def custo_prefixo(passos: int, tokens_prefixo: int, preco_entrada: float, preco_leitura: float,
                  com_cache: bool) -> float:
    if not com_cache:
        return passos * tokens_prefixo * preco_entrada / 1_000_000
    gravar = tokens_prefixo * preco_entrada * 1.25             # a 1ª chamada grava
    ler = (passos - 1) * tokens_prefixo * preco_leitura       # as outras leem
    return (gravar + ler) / 1_000_000

sem = custo_prefixo(6, 8_000, 4.00, 0.20, com_cache=False)
com = custo_prefixo(6, 8_000, 4.00, 0.20, com_cache=True)
print(f"sem cache US$ {sem:.3f} | com cache US$ {com:.3f} | economia {1 - com / sem:.0%}")
# sem cache US$ 0.192 | com cache US$ 0.048 | economia 75%
print(f"{custo_prefixo(1, 8_000, 4.00, 0.20, False):.3f} {custo_prefixo(1, 8_000, 4.00, 0.20, True):.3f}")
# 0.032 0.040
```
Repare no último caso: com uma chamada só, o cache **encarece** (US$ 0,040 contra US$ 0,032), porque gravar custa 1,25 vez a entrada. O ganho vem das leituras seguintes. `:.0%` mostra o número como porcentagem, sem casas decimais.
:::

:::exercicio Quanto custa o lote
Escreva `custo_lote(chamadas, tokens_entrada, tokens_saida, preco_entrada, preco_saida)`:

- **Recebe** quantas chamadas, os tokens de entrada e de saída **de cada uma** (`int`) e os preços por milhão (`float`).
- **Devolve** o custo total pela API de lotes (`float`), com o desconto de 50%.

Para conferir: o juiz das avaliações (Sonnet 5.5, US$ 2 e US$ 10 por milhão) julgando 2.000 respostas, com 3.000 tokens de entrada e 300 de saída cada, custa `9.0` pela API de lotes, contra US$ 18,00 com as chamadas normais.
??? Solução
```python
def custo_lote(chamadas: int, tokens_entrada: int, tokens_saida: int,
               preco_entrada: float, preco_saida: float) -> float:
    uma = (tokens_entrada * preco_entrada + tokens_saida * preco_saida) / 1_000_000
    return chamadas * uma * 0.5        # 50% de desconto

print(f"US$ {custo_lote(2_000, 3_000, 300, 2.00, 10.00):.2f}")   # US$ 9.00
```
:::

:::pratica
No [Caderno 9 do laboratório](#lab-l10), você soma o custo de várias chamadas a partir do `usage`, inclusive uma resposta em que o fallback entrou em ação, e refaz estas contas de cache e de lotes com a tabela `PRECOS` do Atlas.
:::

## Experimente

Escolha o cenário "Agente do Atlas" e mexa na porcentagem de cache e no modelo. Veja quanto muda o custo por dia:

::widget custo

## Resumo das alavancas

| Alavanca | Reduz custo | Reduz latência | Cuidado |
|---|---|---|---|
| Prompt caching | muito | sim (TTFT) | manter o começo do prompt estável |
| Modelo menor por passo | muito | sim | avaliar a qualidade |
| Menos passos | sim | muito | não cortar passos necessários |
| Ferramentas em paralelo | não | sim | só para leituras independentes |
| Saídas curtas | sim | sim | não cortar informação útil |
| Streaming | não | percebida | nenhum |
| Cache semântico | muito | muito | respostas erradas ou velhas |
| API de lotes | 50% | não (piora) | só para trabalho sem pressa |

## Erros comuns

:::atencao
- **Otimizar no escuro.** Sem traces, você otimiza o que acha que é caro, não o que é.
- **Trocar de modelo sem avaliar.** Um modelo menor que erra 10% a mais pode sair mais caro, contando o retrabalho.
- **Quebrar o cache sem perceber.** Um horário no prompt de sistema, ferramentas em ordem aleatória ou uma memória que muda no início do prompt derrubam a taxa de cache.
- **Mudar várias coisas de uma vez.** Se o custo caiu e a qualidade também, você não sabe qual mudança causou o quê.
:::

:::quiz
? No Opus 5.5, quanto custa ler 1 milhão de tokens do cache, comparado com a entrada normal?
- O mesmo preço
- A metade
+ 20 vezes menos: US$ 0,20 contra US$ 4
> A leitura do cache é a alavanca mais forte para agentes, que reenviam o mesmo contexto a cada passo.

? Por que a API de lotes não serve para o loop do agente?
+ Porque o loop precisa de cada resposta na hora para decidir o próximo passo, e os lotes podem levar horas
- Porque ela não aceita ferramentas
- Porque ela custa mais caro
> A API de lotes troca rapidez por preço. É ótima para trabalho sem pressa, mas o loop de um agente depende de respostas imediatas.

? Qual é o principal risco do cache semântico no Atlas?
- Ele deixa as respostas mais lentas
+ Devolver uma resposta pronta para uma pergunta parecida, mas diferente, como outro mês
- Ele aumenta o custo da API
> Perguntas sobre meses ou lojas diferentes são parecidas no texto, mas têm respostas diferentes. Use cache semântico só para perguntas estáveis, com limite de semelhança alto.
:::
