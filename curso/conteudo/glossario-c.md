# Glossário: termos novos dos módulos 8, 9 e 10
# Cada termo começa com "## ". A linha "sinonimos:" é opcional.

## Edição de contexto
sinonimos: context editing, clear_tool_uses
Técnica que apaga partes antigas do histórico, em geral os resultados de ferramentas mais velhos, quando o contexto passa de um limite. O resto da conversa fica intacto. A API do Claude oferece isso pronto.

## Envenenamento de memória
sinonimos: memory poisoning, memória envenenada
Ataque em que um texto malicioso faz o agente gravar uma informação ou "regra" falsa na memória de longo prazo. Como a memória volta ao contexto em toda sessão, o ataque continua agindo depois que o texto original sumiu.

## Similaridade de cosseno
sinonimos: similaridade do cosseno, cosine similarity
Medida de quão parecidos são dois vetores, olhando o ângulo entre eles. Vai até 1 quando apontam para a mesma direção. É a forma mais comum de comparar embeddings.

## Busca híbrida
sinonimos: hybrid search
Combinação de uma busca por palavras (como o BM25) com uma busca por significado (embeddings). As duas listas de resultados são juntadas numa só, por exemplo com a fórmula RRF (*Reciprocal Rank Fusion*).

## Reranqueamento
sinonimos: reranking, reranker, reranqueador
Segunda etapa de uma busca: um modelo especializado relê os melhores candidatos junto com a pergunta e os reordena com mais cuidado. Só os primeiros vão para a janela de contexto.

## Consolidação de memória
sinonimos: consolidação, consolidar, sleep-time
Revisão de cada fato novo contra a memória que já existe, decidindo se ele entra como novo, atualiza, apaga ou não muda nada (ADD, UPDATE, DELETE ou NOOP). Costuma rodar em segundo plano, entre sessões.

## Grafo de conhecimento
sinonimos: grafos de conhecimento, knowledge graph, grafo temporal
Forma de guardar fatos como ligações entre coisas: "Marina" → "gerencia" → "loja Centro". Na versão temporal, cada ligação tem datas de validade, e fatos antigos são marcados como vencidos em vez de apagados.

## Exfiltração
sinonimos: exfiltrar, vazamento de dados
Retirada de dados de um sistema sem autorização, por exemplo quando um texto injetado faz o agente enviar informação privada para um endereço externo.

## Path traversal
sinonimos: travessia de diretórios, directory traversal
Ataque que usa caminhos como `../../.env` para "subir" pastas e chegar a arquivos fora da área permitida. A defesa é resolver o caminho completo e conferir se ele continua dentro da pasta autorizada.

## Expressão regular
sinonimos: expressões regulares, regex
Um padrão de texto escrito numa mini linguagem, usado para encontrar trechos que combinam com ele. Em Python, fica no módulo `re`.

## Protocol (Python)
sinonimos: Protocol, typing.Protocol
Recurso do Python para definir um contrato: "qualquer objeto que tenha estes métodos serve". A classe não precisa herdar de nada; basta ter os métodos certos.

## Diff
sinonimos: diffs
A lista das diferenças entre duas versões de um arquivo ou projeto: linhas removidas, linhas acrescentadas. É a forma padrão de revisar uma mudança de código.

## Timeout
sinonimos: timeouts, tempo limite
O tempo máximo que um programa espera por uma operação, como uma chamada de rede ou um comando. Passado esse tempo, a operação é cancelada e vira erro, em vez de travar tudo.

## Revelação progressiva
sinonimos: progressive disclosure
Princípio de mostrar a informação aos poucos, só quando ela é útil. Nas Agent Skills, só o nome e a descrição ficam sempre no contexto; o resto é lido quando a tarefa pede.

## 12-Factor Agents
sinonimos: 12 fatores, twelve-factor agents
Conjunto de princípios publicado pela HumanLayer em 2025 para construir agentes confiáveis em produção, como "seja dono da sua janela de contexto" e "contate humanos com chamadas de ferramenta".

## Traceback
sinonimos: stack trace, pilha de chamadas
A mensagem de erro detalhada do Python: mostra em qual arquivo e linha o erro aconteceu e qual foi o caminho até ali. É uma informação valiosa para um agente corrigir o próprio código.

## smolagents
Biblioteca aberta da Hugging Face para criar agentes em poucas linhas. Oferece o `CodeAgent`, que age escrevendo Python, e o `ToolCallingAgent`, que age com chamadas em JSON.

## MicroVM
sinonimos: microVMs, Firecracker
Uma máquina virtual mínima, que liga em frações de segundo e tem o próprio kernel. Isola melhor que um container e é usada por serviços de sandbox como o E2B.

## Allowlist
sinonimos: lista de permitidos, lista permitida
Uma lista do que é permitido; tudo o que não está nela é bloqueado. É mais segura que uma lista de proibidos, porque o que você esqueceu fica bloqueado por padrão.

## Egresso de rede
sinonimos: egress, network egress, saída de rede
O tráfego que sai de um sistema para a internet. Bloquear o egresso de uma sandbox impede que o código envie dados para fora.

## Código de saída
sinonimos: exit code, returncode
Número que um programa devolve ao terminar. Zero significa sucesso; qualquer outro valor indica erro. O `pytest`, por exemplo, devolve um código diferente de zero quando algum teste falha.

## Permissões
sinonimos: permissão, modo de permissão, modos de permissão
Regras que dizem o que um agente pode fazer sozinho e o que precisa de aprovação: ler, editar arquivos, rodar comandos, acessar a rede.

## Hook
sinonimos: hooks, gancho, ganchos
Um script que o harness roda automaticamente antes ou depois de um evento, como o uso de uma ferramenta. Serve para bloquear ações, formatar código ou registrar o que aconteceu.

## Worktree
sinonimos: worktrees, git worktree
Recurso do git que cria uma segunda pasta de trabalho ligada ao mesmo repositório, num branch próprio. Permite que vários agentes trabalhem em paralelo sem mexer nos mesmos arquivos.
