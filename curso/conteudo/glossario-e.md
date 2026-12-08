# Termos acrescentados pelos módulos 14, 15 e apêndices
# Cada termo começa com "## ". A linha "sinonimos:" é opcional.

## MLOps
sinonimos: ML Ops, MLOps clássico
Práticas para levar modelos de machine learning tradicionais à produção: versionar dados e modelos, treinar de novo, publicar e monitorar. O LLMOps herda essas ideias e acrescenta prompts, ferramentas, avaliações com LLM e custo por token.

## Deploy
sinonimos: deploys, implantação, implantar, publicação em produção
Colocar uma versão nova do sistema no ar, onde usuários de verdade podem usá-la. Pode ser um contêiner novo, um prompt novo ou uma troca de modelo.

## Endpoint
sinonimos: endpoints, rota HTTP, rotas HTTP
Um endereço da API que aceita um tipo de pedido, por exemplo `POST /chat`. Cada endpoint tem um caminho, um método HTTP (GET, POST) e um formato de entrada e saída.

## Uvicorn
O servidor que roda aplicações FastAPI. Ele recebe as conexões HTTP e entrega cada pedido para o seu código Python.

## Health check
sinonimos: health checks, verificação de saúde, healthcheck
Um endpoint simples, como `/saude`, que responde "estou vivo". O load balancer e o Docker o chamam de tempos em tempos e param de mandar tráfego para uma cópia que não responde.

## Load balancer
sinonimos: balanceador de carga, balanceadores de carga
Um componente que recebe todas as requisições e as distribui entre várias cópias do seu servidor. Assim uma cópia pode cair ou ser trocada sem tirar o sistema do ar.

## Dockerfile
A receita de uma imagem Docker: um arquivo de texto com os passos para montar o ambiente (sistema base, dependências, código, comando de início).

## Makefile
sinonimos: make
Arquivo com atalhos de comandos. Em vez de decorar `uv run uvicorn atlas.api:app --reload`, você digita `make api`.

## Backoff exponencial
sinonimos: retry, retries, nova tentativa, novas tentativas
Tentar de novo uma chamada que falhou por um problema passageiro, esperando cada vez mais entre as tentativas (por exemplo 1 s, 2 s, 4 s). Evita sobrecarregar um serviço que já está com problemas.

## Idempotência
sinonimos: idempotente, idempotentes
Uma operação é idempotente quando executá-la duas vezes tem o mesmo efeito que executá-la uma vez. Ler dados é idempotente; enviar um e-mail ou cobrar um cartão não é, a menos que você tome cuidado.

## Cofre de segredos
sinonimos: segredos, segredo, secrets, secret manager, gerenciador de segredos
Serviço que guarda senhas e chaves de forma criptografada e entrega cada uma só para quem tem permissão. Exemplos: os *secrets* do GitHub, AWS Secrets Manager, Google Secret Manager, HashiCorp Vault.

## Dados pessoais
sinonimos: dado pessoal, PII, informação pessoal, informações pessoais
Qualquer informação que identifica uma pessoa, direta ou indiretamente: nome, CPF, e-mail, telefone, endereço. Em inglês se diz PII (*personally identifiable information*). No Brasil, o uso desses dados é regulado pela LGPD.

## LGPD
sinonimos: Lei Geral de Proteção de Dados
A lei brasileira de proteção de dados pessoais (Lei 13.709/2018). Exige motivo legítimo para usar dados pessoais, uso só do necessário, segurança e respeito aos direitos do titular, como acesso e eliminação.

## Log de auditoria
sinonimos: logs de auditoria, audit log, trilha de auditoria
Registro protegido e só de acréscimo de quem fez o quê e quando: qual usuário pediu, que ferramenta rodou com quais argumentos, quem aprovou. Serve para investigar incidentes e provar conformidade.

## Retenção de dados
sinonimos: política de retenção, prazo de retenção
Regra que define por quanto tempo cada tipo de dado (conversas, traces, memória) fica guardado e quando é apagado. Guardar para sempre aumenta o risco e pode violar a LGPD.

## OWASP
sinonimos: OWASP Top 10
Fundação aberta de segurança de software. Publica listas "Top 10" dos riscos mais importantes, inclusive para aplicações com LLM e para aplicações agênticas.

## GitHub Actions
O serviço de CI/CD do GitHub. Você descreve em um arquivo YAML o que rodar a cada mudança (testes, avaliações, build) e o GitHub executa em máquinas temporárias.

## Pull request
sinonimos: pull requests, PR, PRs
Um pedido para juntar uma mudança ao código principal. É onde colegas revisam e onde o CI roda testes e avaliações antes de aprovar.

## Gate de avaliação
sinonimos: portão de avaliação, eval gate, portão de qualidade
Uma etapa do CI que roda as avaliações e bloqueia a mudança se a taxa de aprovação ficar abaixo de um mínimo combinado.

## Fixação de modelo
sinonimos: model pinning, fixar o modelo, modelo fixado
Usar um identificador de modelo exato e fixo em produção, em vez de um apelido que muda sozinho. Trocar de modelo vira uma mudança planejada, testada com avaliações.

## Implantação canário
sinonimos: canário, canary, canary release
Publicar a versão nova para uma pequena parte do tráfego (por exemplo 5%) e comparar métricas com a versão antiga antes de liberar para todos.

## Rollback
sinonimos: rollbacks, reverter, reversão
Voltar rapidamente para a versão anterior quando a nova causa problemas. Só é rápido se a versão anterior (imagem, prompt, configuração) estiver guardada e identificada.

## Checkpoint
sinonimos: checkpoints, checkpointer, ponto de salvamento
Uma fotografia do estado de uma execução, salva em disco ou banco, para retomar dali se o processo cair. É a base da execução durável.

## Temporal
Plataforma open source de execução durável. Você escreve o fluxo como código comum e o Temporal registra cada etapa, refaz o que falhou e retoma depois de quedas.

## Agentes gerenciados
sinonimos: agente gerenciado, managed agents, Claude Managed Agents
Agentes em que o provedor hospeda o loop, as ferramentas, o sandbox e o estado da sessão. Você configura o agente e consome eventos por API, sem manter a infraestrutura do harness.

## Framework de agentes
sinonimos: frameworks de agentes, framework, frameworks
Biblioteca que já traz o loop, a integração com ferramentas, memória e orquestração prontos, como LangGraph, PydanticAI ou OpenAI Agents SDK. Economiza código, mas acrescenta abstrações que você precisa entender.

## Injeção de dependências
sinonimos: dependency injection
Em vez de uma peça criar sozinha aquilo de que precisa, ela recebe as peças prontas de fora. No Atlas, o `Agente` recebe o cliente do modelo, as ferramentas e o aprovador, e por isso é fácil trocar qualquer um deles nos testes.

## Cliente falso
sinonimos: fake, mock, mocks, dublê de teste
Uma imitação do cliente do modelo usada nos testes. Devolve respostas roteirizadas, sem rede e sem custo, para testar o loop do agente de forma rápida e repetível.

## Postgres
sinonimos: PostgreSQL
Banco de dados relacional open source muito usado em produção. Serve para guardar sessões, memória, checkpoints e, com a extensão pgvector, também embeddings.

## Redis
Banco de dados em memória, muito rápido, usado para cache, filas e sessões que precisam ser lidas por várias cópias do servidor.

## OAuth
sinonimos: OAuth 2.0, OAuth 2.1
Padrão aberto para uma pessoa dar a um aplicativo, ou a um agente, acesso limitado a uma conta dela sem entregar a senha. O aplicativo recebe um token com prazo de validade e escopos definidos.

## Escopo de acesso
sinonimos: escopo, escopos
O que um token pode fazer, por exemplo "ler agenda" sem "apagar e-mails". Peça sempre o menor escopo que resolve a tarefa.

## Busca de ferramentas
sinonimos: tool search
Recurso em que o modelo procura ferramentas pelo nome ou pela descrição e só carrega no contexto as que encontrar. Serve para agentes com dezenas ou centenas de ferramentas.

## Red teaming
sinonimos: red team, teste de ataque
Atacar de propósito o próprio sistema, como um invasor faria, para achar falhas antes que alguém as explore. Cada ataque que funciona vira um caso de avaliação.

## Usuário simulado
sinonimos: usuários simulados, simulador de usuário
Um modelo que faz o papel do cliente numa conversa de teste, seguindo um roteiro com objetivo e personalidade. Serve para avaliar conversas de vários turnos.

## Uso do computador
sinonimos: computer use, agente de navegador, agentes de navegador
Agente que opera uma tela: recebe capturas de tela e devolve ações de mouse e teclado. Útil quando não há API, mas lento, caro e exposto a injeção de prompt.
