# Termos acrescentados pelos módulos 06, 07 e 08 (código explicado e exercícios)
# Cada termo começa com "## ". A linha "sinonimos:" é opcional.

## Trava
sinonimos: travas, lock, locks, mutex
Objeto que deixa só uma linha de execução por vez entrar num trecho de código. Quem chega enquanto outra está lá dentro espera a vez. Em Python, é o `threading.Lock()`, usado com `with trava:`.

## Condição de corrida
sinonimos: condições de corrida, race condition
Erro que aparece quando duas linhas de execução mexem no mesmo dado ao mesmo tempo e o resultado depende de quem chega primeiro. Exemplo: as duas leem a mesma lista, cada uma acrescenta um item e grava, e a segunda gravação apaga o item da primeira.

## Palavras vazias
sinonimos: palavra vazia, stopwords, stop words
Palavras muito comuns que quase não dizem nada sobre o assunto do texto, como "de", "para" e "que". Buscas por palavras costumam ignorá-las. No Atlas, a lista fica em `PARADAS`, no arquivo `tools/conhecimento.py`.

## IDF
sinonimos: frequência inversa de documento, inverse document frequency
Sigla de *inverse document frequency*. É o peso de uma palavra numa busca: quanto menos trechos a contêm, maior o peso. Uma palavra rara, como "reembolso", vale mais que uma que aparece em todo lugar, como "loja".
