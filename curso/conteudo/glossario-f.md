# Termos acrescentados pelos módulos 00, 01 e 02 (explicação do código para quem escreve à mão).
# Cada termo começa com "## ". A linha "sinonimos:" é opcional.

## F-string
sinonimos: f-strings, string formatada
Um texto com `f` antes das aspas, como `f"Total: {valor:.2f}"`. O que está entre chaves é calculado e entra no texto; depois dos dois-pontos vem o formato (`.2f` quer dizer duas casas decimais).

## Docstring
sinonimos: docstrings
O texto entre três aspas logo abaixo da linha `def` (ou `class`), explicando o que a função faz. Não muda o comportamento: serve para quem lê o código, para o editor e para o comando `help()`.

## Argumento
sinonimos: argumentos, argumento por nome, argumentos por nome, argumento posicional, argumentos posicionais
O valor que você passa ao chamar uma função. Ele preenche um parâmetro da função, pela posição (`dobro(5)`) ou pelo nome (`dobro(x=5)`).

## Callback
sinonimos: callbacks, função de retorno
Uma função que você entrega a outro código para ele chamar depois, quando algo acontecer. No Atlas, `on_text` é um callback: o cliente do modelo o chama a cada pedaço de texto que chega.
