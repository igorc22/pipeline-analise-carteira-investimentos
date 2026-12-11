# Decisão: a carteira manda o trace ao LangSmith, e o pipeline entra como filho pelo cabeçalho de convenção do gateway

Status: vigente
Data: 2026-12-09
Decidido por: Igor

## Decisão

A carteira tem chave própria do LangSmith e manda o trace de cada execução: o diagnóstico vira um run raiz `diagnosticar_carteira`, com os nós do grafo embaixo, e o comando `analisar` vira um run raiz `analisar_acao`. Cada chamada A2A leva o `langsmith-trace` e o `baggage` do run em curso com o prefixo `x-a2a-<agente>-` (por exemplo `x-a2a-pipeline-b3-mcp-langsmith-trace`). O gateway tira o prefixo e repassa o cabeçalho ao agente, que pendura a análise embaixo do nó `analisar_ativo` daquele ticker. Sem o prefixo, o gateway descarta o cabeçalho. O nome do agente no prefixo é o mesmo da URL (`CARTEIRA_AGENTE_A2A`), em minúsculas. Esta decisão substitui a regra 7 da fase 1 em `docs/planos/2026-11-16-fases-da-carteira.md`, que mandava `langsmith-trace` sem prefixo.

A carteira manda ao LangSmith o estado completo dos nós: posições, quantidades, `investidor_id`, pesos e o relatório. O Igor escolheu assim porque este é um projeto de estudo, rodado com a carteira fictícia `carteiras/exemplo.yaml`, e ver o estado de cada nó ajuda a depurar. Num uso real, posição e identificação do investidor são dado pessoal e financeiro e não deveriam sair da máquina. Nesse caso, o `.env` liga `LANGSMITH_HIDE_INPUTS=true` e `LANGSMITH_HIDE_OUTPUTS=true`, que mantêm a árvore, os nomes, os tempos e os erros e escondem o conteúdo. As análises do pipeline só recebem o ticker e não mudam com isso.

## Motivo

Em 2026-12-09, uma análise da VALE3 mandada pelo gateway com um `langsmith-trace` de pai montado à mão saiu no LangSmith como raiz, com trace próprio, no projeto `pipeline-b3-mcp-local`. O log do pipeline não registrou nem o aviso de cabeçalho inválido, então o cabeçalho não chegou. O run trazia nos metadados só o `litellm_trace_id` e o `litellm_agent_id`, que o gateway cria.

O código do gateway (LiteLLM 1.109.1, `proxy/agent_endpoints/a2a_endpoints.py`) monta os cabeçalhos do agente de dois jeitos: uma lista `extra_headers` no cadastro do agente, com os nomes que ele copia da requisição, ou a convenção `x-a2a-<id ou nome do agente>-<cabeçalho>`, que ele repassa sem o prefixo. A mesma análise com `x-a2a-pipeline-b3-mcp-langsmith-trace` pôs os 57 runs do pipeline (Supervisor, router, Consolidador e as chamadas ao modelo) dentro do trace do pai.

Com a fatia implementada, o diagnóstico real da `carteiras/exemplo.yaml` (sessão `carteira-exemplo-6403dd62`, 188 segundos) gerou no LangSmith um run `diagnosticar_carteira` com 12 nós `analisar_ativo`, cada um com o run `LangGraph` do pipeline como filho direto. Os 624 runs do trace ficaram no projeto `carteira-b3-local`, inclusive os do pipeline, porque o `baggage` leva o projeto do pai.

## Alternativas descartadas

Cadastrar `langsmith-trace` e `baggage` no `extra_headers` do agente no gateway: a carteira mandaria o cabeçalho com o nome normal, mas a mudança seria no repositório `litellm`, e a convenção resolve sem mexer em outro projeto.

Esconder o conteúdo desde já com `LANGSMITH_HIDE_INPUTS` e `LANGSMITH_HIDE_OUTPUTS`: protege a carteira real, mas tira do LangSmith o estado que o estudo quer ver.

## Quando reabrir

Quando a carteira for rodar com posições reais de alguém, ou se o gateway mudar a convenção `x-a2a-` numa atualização do LiteLLM.
