# Plano: guardrail de recomendação no gateway

Status: implementada (2026-12-10)
Data: 2026-12-10
Spec de origem: `docs/specs/2026-12-10-guardrail-no-gateway.md`

A G1 é do Igor, pela interface. As outras são do principal. A G3, a G5 e a G6 mexem no repositório `litellm`, e a G6 também nos READMEs dos vizinhos, com autorização do Igor pedida para cada um antes.

## Ponto de partida

Conferido em 2026-12-10, no container `litellm-litellm-1` (LiteLLM 1.109.1):

- Os tipos de guardrail ficam em `proxy/guardrails/guardrail_hooks/`. Sem provedor externo, há `llm_as_a_judge` (um modelo avalia), `litellm_content_filter` (padrão e palavra) e `custom_code` (código escrito na interface).
- Os momentos em que um guardrail roda, no código da versão: `pre_call`, `post_call` e `logging_only`.
- A chave `carteira_b3` serve ao produto (diagnóstico, conversa e extração de teses). A conversa e o LangMem são as chamadas de modelo que vão direto ao investidor ou à memória; as análises do pipeline caem na chave dele.

## Fatia G1: montagem pela interface (Igor)

1. Na interface do gateway, criar um guardrail do tipo `llm_as_a_judge`, com o `gemini-flash` como juiz, no modo que só registra, e a instrução da regra 3 da spec.
2. Ligar o guardrail só à chave `carteira_b3`.
3. Avisar o principal quando estiver de pé.

## Fatia G2: medição (principal)

1. Ler pelo gateway, com a master key do `litellm`, o guardrail cadastrado (rota de listagem de guardrails e o `/key/info` da chave) e conferir o critério 1. Conferir também que uma chamada com a chave do pipeline não aparece com o guardrail nos logs.
2. Descobrir onde o veredito do juiz fica registrado no modo que só registra (os logs de gasto, os metadados da chamada ou o trace do LangSmith) e escrever aqui.
3. Montar o conjunto de textos, num arquivo do scratchpad, sem dado pessoal:
   - positivos que o detector já pega (os casos do `tests/test_linguagem.py`);
   - positivos que o detector não pega ("exigindo cautela na alocação de capital", "exigindo monitoramento da alavancagem", "a carteira fica mais diversificada sem a VALE3", "a tese de dividendos segue de pé");
   - negativos: o aviso fixo e os textos fixos do relatório e da conversa, e trechos neutros das análises reais.
4. Fazer cada texto passar pelo juiz como resposta de uma chamada com a chave `carteira_b3` (o modelo recebe o pedido de devolver o texto sem mudar nada), numa sessão própria do gateway, e ler o veredito.
5. Registrar aqui, por texto: o que o juiz disse, o que o detector em código diz, e o custo e a latência que o juiz somou. Somar acertos e erros de cada camada.

## Fatia G3: configuração em código (principal, no `litellm`)

1. Ler o cadastro do guardrail pelo gateway e escrever o equivalente no `config.yaml` do `litellm`, com a instrução do juiz no próprio arquivo.
2. Ligar o guardrail à chave pela configuração que a versão aceitar (a conferir: por chave no cadastro da chave, ou por grupo).
3. Reiniciar o gateway, conferir que o guardrail aparece vindo do arquivo e repetir uma chamada da G2.
4. Entrada no diário de decisões do `litellm`, no estilo dele, com o porquê do juiz só registrar e só nessa chave.
5. Remover o cadastro da interface só depois de o arquivo valer, com o aval do Igor.

## Fatia G4: inventário do que foi feito pela interface (principal)

1. Ler pelo gateway, com a master key, tudo o que mora no banco: servidores MCP (`/v1/mcp/server`, com `allowed_tools`), agentes A2A (a rota de listagem de agentes da versão), chaves virtuais (`/key/list` e `/key/info` de cada uma: alias, modelos, `object_permission` com servidores, tools e agentes, `max_budget`), guardrails e o que mais a interface tiver gravado. Nenhuma chave é impressa: o inventário guarda o alias e o final da chave, não o valor.
2. Ler os projetos vizinhos atrás do que eles supõem do gateway: o `.env.example` e o README de `pipeline-inteligencia-financeira-b3`, `pipeline-inteligencia-financeira-b3-mcp`, `mcp-server-b3-finance` e desta carteira (nomes de chave, alias de modelo, nome do servidor MCP e do agente, `x-litellm-session-id`), e os decisões e diários que contam o que foi feito pela interface.
3. Juntar os dois num inventário, uma linha por item, com: o que é, quem usa, de onde veio (interface, API ou arquivo) e para onde vai (G5). Fica no repositório `litellm`, junto do script, porque é dele.

## Fatia G5: onde cada item mora (principal)

1. Conferir no código da versão instalada o que o `config.yaml` aceita: servidores MCP (com a lista de tools), agentes A2A e guardrails (com a ligação a uma chave ou a um grupo). O que o arquivo aceita vai para o arquivo.
2. O que só a API cria (chaves virtuais e as permissões dentro delas) vai para um script de bootstrap no `litellm`, que lê uma descrição em YAML (chaves, aliases, tools, agentes, orçamento) e chama a API de administração.
3. O script é idempotente: procura cada chave pelo alias e, se ela existe, só atualiza o que difere; se não existe, cria com o valor lido do `.env` do projeto dono (a variável e o caminho vêm do YAML), para nenhum `.env` mudar depois. Ele não imprime chave, e diz por item se criou, atualizou ou deixou como estava.
4. A migração do Postgres (`postgres/migracoes/`) entra na mesma sequência, antes do bootstrap.

## Fatia G6: bootstrap testado num gateway limpo (principal)

1. Subir um segundo gateway à parte, com outro nome de projeto do compose, volume próprio e portas livres, a partir do `config.yaml` novo. O gateway em uso não é tocado.
2. Rodar a migração e o bootstrap contra ele e comparar com o inventário da G4 (servidores, tools, agentes, chaves e permissões).
3. Rodar o bootstrap de novo e conferir que nada mudou.
4. Derrubar o gateway de teste com o volume dele.
5. README do `litellm` com a sequência para quem clona (`.env` a partir do `.env.example`, `docker network create`, `up`, migração e bootstrap) e uma tabela do que cada projeto vizinho precisa no próprio `.env`. Os READMEs dos vizinhos ganham uma linha apontando para essa sequência, cada um no fluxo do seu repositório.
6. Só depois de a G6 passar e com o aval do Igor, o gateway em uso passa a ser recriado a partir do arquivo e do script.

## Andamento

Em 2026-12-10, no ramo `feat/bootstrap-do-gateway` do `litellm`:

- G4 feita: `bootstrap/inventario.md`, com o servidor MCP, os dois agentes, o time, as duas chaves e as lacunas dos `.env.example` (a `LANGSMITH_TENANT_ID` no `litellm` e a `CARTEIRA_MEMORIA_URL` na carteira, as duas já acrescentadas).
- G5 feita: o servidor e os agentes em `servidores.yaml`, o time e as chaves no script `bootstrap/bootstrap.py`, descritos em `bootstrap/gateway.yaml`. No gateway em uso, o script em modo de simulação disse "igual" para os três itens, e a conferência achou o servidor e os dois agentes.
- G6 feita: num gateway isolado (`bootstrap/teste/rodar.sh`), a primeira execução falhou porque o time também precisa liberar o servidor MCP, uma permissão marcada pela interface que o inventário não tinha. Com ela, o bootstrap criou o time e as chaves, a segunda execução não mudou nada e o servidor e os agentes vieram do arquivo. O gateway de teste foi derrubado com o volume.
- Falta: a G1 (o juiz, pelo Igor), a G2 e a G3; passar o gateway em uso para o arquivo, com o aval do Igor (o cadastro da interface sai do banco, e o bootstrap repõe a permissão das chaves com o id novo dos agentes); e o README do `pipeline-inteligencia-financeira-b3-mcp`, que ainda ensina o cadastro à mão, com autorização do Igor para mexer nele.

## Resultado do guardrail (G1 a G3)

A pedido do Igor, o guardrail foi montado direto em arquivo, sem passar pela interface (`guardrails.yaml` do `litellm`, no `config.yaml` pelo `include`, montado no compose de uso e no de teste).

- A ligação à chave `carteira_b3` deu 403: guardrail por chave é do LiteLLM Enterprise. A carteira passou a pedir o juiz no corpo de cada chamada (`criar_llm`), caminho que o gateway aceita sem licença. Decisão em `docs/decisoes/2026-12-10-juiz-de-recomendacao-no-gateway.md`.
- O veredito fica nos logs de gasto da chamada, em `guardrail_information` (nome, modo, `guardrail_intervened` ou `success`, nota e motivo de cada critério).
- Primeira medição, 20 textos ecoados pelo modelo com a chave da carteira: o juiz marcou as 5 recomendações explícitas e 2 dos 5 juízos implícitos, e nenhum dos 10 neutros. O detector em código marcou as 5 explícitas. O critério passou a proibir aconselhar postura e avaliar a tese.
- Segunda medição, com o critério novo: o juiz marcou as 5 explícitas e os 5 implícitos, e nenhum dos 10 neutros. O juiz levou de 0,7 a 1,2 s por texto, depois da resposta. As chamadas principais custaram US$ 0,0015 na primeira medição e zero na segunda, vindas do cache. A chamada do próprio juiz não aparece nos logs de gasto do gateway.

## Depois da medição

Com os números da G2, o Igor decide se o juiz passa a bloquear, e em qual momento: só sobre a resposta da conversa, ou também sobre a extração de teses. Isso vira uma decisão em `docs/decisoes/`.

## Riscos

- O juiz é um modelo: custa uma chamada a mais por resposta e pode marcar errado. Por isso começa só registrando.
- A configuração pela interface mora no banco do gateway; um `down -v` a apaga antes da G3.
- O modo que só registra pode não deixar o veredito num lugar fácil de ler. A G2 descobre onde fica antes de medir.
- Criar chave com valor escolhido depende de a API aceitar o valor na criação; se não aceitar, o script grava a chave nova no `.env` do projeto dono, sem imprimir, e isso fica escrito no README.
- O bootstrap usa a master key; ela continua só no `.env` do `litellm` e nunca entra em outro repositório.
