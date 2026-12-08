# Termos acrescentados pelos módulos 02, 03 e 04.
# Cada termo começa com "## ". A linha "sinonimos:" é opcional.

## Feedback externo
sinonimos: sinal externo
Informação que vem de fora do modelo e mostra se a resposta está certa: um erro de execução, o resultado de um teste, um validador ou o comentário de uma pessoa. Torna a reflexão muito mais eficaz que a autocrítica pura.

## Determinístico
sinonimos: determinística, determinísticos, determinísticas
Que sempre dá o mesmo resultado para a mesma entrada, como uma função comum de código. Checagens determinísticas (contar palavras, validar um formato) são grátis e não erram. O oposto é o não determinismo dos LLMs: a mesma pergunta pode gerar respostas diferentes.

## Crítico
sinonimos: críticos
Em um ciclo de reflexão, a chamada ao LLM que avalia um rascunho com uma rubrica e devolve se ele foi aprovado e quais problemas concretos encontrou, sem reescrever o texto.

## TTL
sinonimos: time to live, tempo de vida
Quanto tempo um item fica guardado em um cache antes de expirar. No prompt caching da API, o padrão é 5 minutos, renovados a cada leitura.

## Changelog
sinonimos: registro de mudanças, histórico de mudanças
Lista, em ordem, do que mudou em cada versão de um arquivo ou sistema, e por quê. No Atlas, o histórico dos prompts fica no README.

## Git
sinonimos: repositório git
Programa que guarda o histórico de versões dos arquivos de um projeto. Permite ver quem mudou o quê, comparar versões e voltar atrás. Prompts versionados ficam no git junto com o código.
