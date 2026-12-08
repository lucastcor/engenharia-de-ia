# Termos dos módulos 12 (observabilidade) e 13 (inferência)
# Cada termo começa com "## ". A linha "sinonimos:" é opcional.

## Gerenciador de contexto
sinonimos: gerenciadores de contexto, context manager, context managers
Um objeto usado com `with` que faz algo ao entrar no bloco e algo ao sair, mesmo se der erro. Abrir e fechar um arquivo, ou começar e terminar a medição de um span, são exemplos.

## UUID
sinonimos: UUIDs, uuid4
Sigla de *universally unique identifier*: um número de 128 bits sorteado, escrito como 32 letras e algarismos. É tão grande que dois iguais, na prática, nunca aparecem. Serve para dar um id a cada execução sem combinar nada antes.

## Span pai
sinonimos: spans pai, span-pai, parent span
O span dentro do qual outro span foi aberto. Guardando o pai de cada span, a ferramenta de observabilidade desenha a árvore da execução sozinha.

## Amostragem de traces
sinonimos: sampling de traces, amostragem dos traces
Guardar só uma parte dos traces, por exemplo 10% das execuções, ou todas as que deram erro. Reduz custo e volume quando há milhões de execuções.

## Instrumentação
sinonimos: instrumentar, instrumentado, instrumentação automática
Acrescentar ao código os pontos que registram traces, métricas e logs. Pode ser feita à mão ou por uma biblioteca que faz isso sozinha para um SDK conhecido.

## Exportador
sinonimos: exportadores, exporter, exporters
A peça do OpenTelemetry que envia os spans prontos para algum lugar: uma ferramenta de observabilidade, um arquivo ou a tela.

## OTLP
sinonimos: OpenTelemetry Protocol
O formato de envio do OpenTelemetry. É como os spans, métricas e logs viajam pela rede até a ferramenta que vai mostrá-los.

## Mascaramento
sinonimos: mascarar, mascaramento de dados, data masking
Trocar dados sensíveis por marcadores antes de gravá-los, como `joao@exemplo.com` por `[EMAIL]`. Assim o log continua útil sem expor a pessoa.

## Grouped-query attention
sinonimos: GQA, cabeças KV, cabeça KV
Um jeito de organizar a atenção em que várias cabeças de atenção dividem as mesmas chaves e valores (as "cabeças KV"). Deixa o KV cache várias vezes menor, com pouca perda de qualidade.

## Prefill em pedaços
sinonimos: chunked prefill
Dividir o prefill de um prompt enorme em partes e intercalar essas partes com os passos de decode de outros pedidos. Assim ninguém fica parado esperando um prompt gigante terminar.

## Tokens por segundo
sinonimos: tokens/s, velocidade de geração
Quantos tokens de saída o modelo gera por segundo depois do primeiro. É o inverso do TPOT: 50 tokens por segundo equivalem a 20 ms por token.

## Ponto de equilíbrio
sinonimos: break-even
O volume a partir do qual duas opções custam o mesmo. Abaixo dele, uma sai mais barata; acima, a outra.
