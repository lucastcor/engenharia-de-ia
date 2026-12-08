# Termos acrescentados pelos módulos 09, 10 e 11 (código explicado e exercícios).
# Cada termo começa com "## ". A linha "sinonimos:" é opcional.

## Fábrica
sinonimos: fábricas, factory, função fábrica
Uma função que monta um objeto complexo ligando as peças dele. No Atlas, `criar_atlas` cria a memória, as ferramentas, o cliente do modelo e o aprovador, e devolve um `Agente` pronto. Como as peças podem vir de fora, fica fácil trocar uma delas nos testes.

## Falhar fechado
sinonimos: falha fechado, fail closed, seguro por padrão
Quando falta informação ou algo dá errado, escolher a opção segura: negar a ação, parar o loop, não executar. O contrário, "falhar aberto", deixa passar quando está em dúvida.

## Limite suave
sinonimos: limites suaves, soft limit
Um limite conferido de tempos em tempos, e não a cada centavo. Pode ser ultrapassado um pouco antes de agir. O orçamento do Atlas é assim: confere antes de cada chamada, então a última chamada pode passar do teto. Um limite rígido estima o custo antes e nunca passa.

## Subprocesso
sinonimos: subprocessos, processo filho, processos filhos
Um programa que o seu programa inicia e espera terminar, como rodar `python -m pytest` de dentro do Python. Em Python, é a biblioteca `subprocess`. O subprocesso tem as mesmas permissões do seu usuário, por isso não é uma sandbox.

## Saída padrão
sinonimos: stdout, stderr, saída de erro
Os dois canais de texto de um programa no terminal: a saída padrão (`stdout`), com o que ele imprime normalmente, e a saída de erro (`stderr`), com avisos e tracebacks. Com `capture_output=True`, o `subprocess.run` guarda os dois para você ler.

## Pasta temporária
sinonimos: pastas temporárias, diretório temporário, TemporaryDirectory
Uma pasta criada para uma tarefa e apagada logo depois, com tudo o que tem dentro. Em Python, `tempfile.TemporaryDirectory()` dentro de um `with`. Serve para rodar código ou testes sem sujar o projeto e sem deixar restos de uma execução para a outra.

## Política de permissão
sinonimos: políticas de permissão, regras de permitir e negar
Um conjunto de regras que diz, para cada ação do agente, se ela roda direto (permitir), precisa de um humano (perguntar) ou nunca roda (negar). Quando uma ação cai em mais de uma regra, o seguro é negar vencer.

## Combinação (contagem)
sinonimos: combinações, coeficiente binomial, math.comb
Quantas formas existem de escolher k itens de um grupo de n, sem importar a ordem. Escolher 2 de 4 dá 6 formas. Em Python, `math.comb(n, k)`. As fórmulas de pass@k e pass^k usam essa conta.

## Convergência
sinonimos: convergence
Uma medida de eficiência da trajetória de um agente: o tamanho do caminho ideal dividido pela média de passos que ele de fato usou. Perto de 1, o agente vai direto ao ponto; 0,5 quer dizer o dobro do trabalho necessário.

## Normalização Unicode
sinonimos: NFC, unicodedata
Deixar letras acentuadas sempre na mesma forma interna. Um "é" pode ser guardado como um caractere só ou como "e" mais um acento separado; na tela os dois são iguais, mas para o `==` e para o regex são diferentes. `unicodedata.normalize("NFC", texto)` junta tudo na forma de um caractere só.

## Argumento de linha de comando
sinonimos: argumentos de linha de comando, opções de linha de comando, argparse
O que você escreve depois do nome do programa no terminal, como `--k 3` ou `--juiz`. Em Python, a biblioteca `argparse` lê esses argumentos, confere os tipos e gera a ajuda do `--help`.
