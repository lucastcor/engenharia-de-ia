# Termos acrescentados pelos módulos 03, 04 e 05 (bibliotecas, fichas e exercícios).
# Cada termo começa com "## ". A linha "sinonimos:" é opcional.

## SQLite
sinonimos: sqlite3
Um banco de dados SQL que cabe num único arquivo, ou só na memória, sem servidor. Vem com o Python no módulo `sqlite3`. O Atlas carrega as vendas num SQLite em memória para o modelo consultar.

## Consulta parametrizada
sinonimos: consultas parametrizadas, placeholder, placeholders
Um comando SQL com `?` no lugar dos valores, que vão separados, numa tupla. O banco encaixa cada valor sem misturá-lo ao comando, o que evita a injeção de SQL.

## Ponto de cache
sinonimos: pontos de cache, breakpoint de cache, cache breakpoint
A marca `cache_control` num bloco do pedido. Ela diz à API: guarde tudo do começo até aqui. Uma chamada aceita no máximo 4 pontos de cache.

## Memoização
sinonimos: memoizar, memoizada
Guardar o resultado de uma função para cada argumento e devolver o resultado guardado quando a mesma chamada se repete, sem rodar a função de novo. Em Python, o decorador `@cache` do módulo `functools` faz isso.

## Closure
sinonimos: closures, função interna, funções internas
Uma função definida dentro de outra que continua enxergando as variáveis da função de fora, mesmo depois que ela terminou. As ferramentas do Atlas usam isso: `consultar_vendas` lembra qual banco usar sem receber o banco como parâmetro.
