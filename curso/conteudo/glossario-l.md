# Termos dos módulos 14 (LLMOps) e 15 (projeto final)
# Cada termo começa com "## ". A linha "sinonimos:" é opcional.

## Método HTTP
sinonimos: métodos HTTP, verbo HTTP, verbos HTTP
A palavra no começo de todo pedido HTTP, que diz o que o cliente quer. `GET` pede uma informação e não manda corpo. `POST` envia dados no corpo do pedido, como o JSON com a mensagem para o agente.

## Código de status HTTP
sinonimos: códigos de status HTTP, status HTTP, código HTTP, códigos HTTP
O número que abre toda resposta HTTP e resume o que aconteceu. `200` é "deu certo", `422` é "os dados do pedido são inválidos", `429` é "muitas requisições" e os da faixa `500` são erros do servidor.

## Cron
sinonimos: expressão cron, agendamento cron
Um jeito de escrever horários que se repetem, com cinco campos: minuto, hora, dia do mês, mês e dia da semana. `0 6 * * *` quer dizer "todo dia às 6h00"; o `*` vale "qualquer valor".

## Fixture
sinonimos: fixtures, fixture do pytest
Uma função do pytest que prepara algo para os testes, como configurações ou uma pasta temporária. Um teste que tem um parâmetro com o nome da fixture recebe o valor dela, criado de novo para cada teste.
