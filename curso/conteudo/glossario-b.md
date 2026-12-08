# Glossário complementar (módulos 5, 6 e 7)
# Mesmo formato de glossario.md. Só termos que ainda não existem lá.

## ACI
sinonimos: interface agente-computador, agent-computer interface
Sigla de *agent-computer interface*. É o desenho das ferramentas pensando no modelo como usuário: nomes claros, descrições que dizem quando usar, parâmetros difíceis de errar, saídas curtas e erros que ensinam.

## Poka-yoke
sinonimos: à prova de erros
Expressão japonesa para "à prova de erros". É desenhar algo de modo que o erro fique difícil ou impossível, como uma ferramenta que só aceita caminhos absolutos ou valores de uma lista fixa.

## Tool Runner
sinonimos: tool_runner, beta_tool
Recurso do SDK do Claude que escreve o loop do agente por você: gera o esquema a partir das suas funções, executa as ferramentas que o modelo pedir, devolve os resultados e repete até o fim ou até um limite de voltas.

## Ferramenta de servidor
sinonimos: ferramentas de servidor, server tools, server tool
Ferramenta que roda nos servidores do provedor do modelo, e não no seu código, como busca na web, leitura de páginas e execução de código. Você só a declara na lista de ferramentas.

## Injeção de SQL
sinonimos: SQL injection
Ataque em que um texto malicioso faz um sistema rodar comandos SQL que não deveria, como apagar uma tabela. Com agentes, o risco cresce porque é o modelo quem escreve o SQL.

## AST
sinonimos: árvore sintática, abstract syntax tree
*Abstract syntax tree*, ou árvore sintática. É a representação de um código ou expressão como uma árvore de partes (números, operadores, chamadas). Permite analisar uma expressão e aceitar só o que é seguro, sem executá-la como código.

## Recurso MCP
sinonimos: recursos MCP, resource MCP
Dado que um servidor MCP oferece para leitura, identificado por um endereço como `atlas://documentos`. Diferente de uma ferramenta, um recurso não executa ação: só entrega conteúdo.

## Transporte MCP
sinonimos: transporte, stdio, Streamable HTTP
O "fio" por onde cliente e servidor MCP conversam. Com `stdio`, o app inicia o servidor como processo local e troca mensagens pela entrada e saída padrão. Com Streamable HTTP, o servidor roda em outra máquina e é acessado pela rede.

## AAIF
sinonimos: Agentic AI Foundation
*Agentic AI Foundation*, fundação ligada à Linux Foundation criada em dezembro de 2025 para manter padrões abertos de agentes, como o MCP e o AGENTS.md.

## Portão
sinonimos: portões, gate, quality gate, checagem entre passos
Também chamado de portão de qualidade: uma checagem feita pelo seu código entre dois passos de um workflow. Se o resultado não passa (texto longo demais, JSON inválido, número fora do esperado), o fluxo para ou tenta de novo antes de seguir.

## Replanejamento
sinonimos: replanejar, re-planejamento
Pedir ao modelo um plano novo quando um passo do plano atual falha ou traz uma surpresa. Deve ter um limite de tentativas, para não virar um loop sem fim.

## Handoff
sinonimos: handoffs, passagem de bastão
Padrão em que um agente transfere a conversa inteira para outro agente mais especializado, como uma triagem que passa o cliente para o agente de cobrança. Quem recebe passa a conduzir a conversa.

## Quadro-negro
sinonimos: blackboard, estado compartilhado
Padrão multiagente em que os agentes não falam direto entre si: leem e escrevem num espaço comum, como um arquivo ou uma tabela, onde cada um acompanha o progresso dos outros.

## Agent card
sinonimos: agent cards, cartão do agente
Documento JSON que um agente publica no protocolo A2A para se apresentar: nome, descrição, habilidades, endereço e forma de autenticação. Funciona como um cartão de visitas lido por outros agentes.
