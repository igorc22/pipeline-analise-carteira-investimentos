# Estado atual

Conferido em 2026-12-09.

- As fases 1, 2 e 3 do plano das fases estão feitas. `python -m fluxo_carteira diagnosticar carteiras/exemplo.yaml` lê a carteira, busca cotação e setor pelo MCP, pede a análise de cada ação ao pipeline por A2A, calcula os pesos e escreve o relatório em código, sem LLM. Rodou dentro do container em 2026-12-09. Origem: `src/fluxo_carteira/` e `docs/planos/2026-12-09-fase-3-grafo.md`.
- O grafo roda 4 análises por vez, com 180 segundos por ativo. Esses valores vieram da primeira execução real. A execução com o cache frio, em 2026-12-09, confirmou os dois valores: nenhuma análise passou de 78 segundos. Origem: `docs/decisoes/2026-12-09-janela-4-e-timeout-180.md`.
- O detector de linguagem de recomendação (`linguagem.py`) deixa passar recomendação dita como substantivo ou rating, imperativos além de "compre" e "preço justo", e marca errado "a venda já anunciada". A ampliação fica para uma fatia própria, depois do grafo. Origem: revisão do `revisor-regulatorio` em 2026-12-09, em `docs/registro/prompts.md`.
- A chave virtual `carteira_b3` existe no gateway desde 2026-12-08, com limite de US$ 2,00 durante o estudo de memória, os quatro aliases, o agente `pipeline-b3-mcp` e três tools do MCP B3. O gasto das análises cai na chave do pipeline, e esse limite não o cobre. Origem: `/spend/logs` em 2026-12-08 e 2026-12-09. A chave do pipeline (`pipeline_inteligencia_b3`), que paga as análises, tem limite de US$ 5,00 desde 2026-12-09, sem período de renovação. Origem: `/key/update` no gateway.
- A carteira manda o trace ao LangSmith (projeto `carteira-b3-local`), com a análise do pipeline embaixo de cada nó `analisar_ativo`. O trace leva a carteira inteira por ser um projeto de estudo. Origem: `docs/decisoes/2026-12-09-trace-da-carteira-no-langsmith.md`, merge `3bc27d7`.
- O estudo de memória tem spec aprovada e plano em rascunho, esperando o aval do Igor. Origem: `docs/planos/2026-12-08-estudo-de-memoria.md`.
