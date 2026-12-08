# Estado atual

Conferido em 2026-12-07.

- A fase 2 do plano das fases está feita: o leitor de `carteiras/*.yaml`, os modelos e as funções de peso por ativo e por setor. Além disso há `python -m fluxo_carteira`, que confere se o gateway responde, e o detector de linguagem de recomendação. O grafo, o cliente do gateway e o relatório não existem. Origem: `src/fluxo_carteira/`.
- Nenhuma dependência de execução foi instalada. Origem: `pyproject.toml`.
- A imagem Docker ainda não foi buildada, porque o Docker Desktop estava desligado quando o `Dockerfile` foi escrito. Origem: `AGENTS.md`.
- Não há commit. A branch `main` está vazia, e o Igor pediu para não commitar por enquanto. Origem: `git log`.
- A chave virtual `carteira_b3` existe no gateway desde 2026-12-08, com limite de US$ 2,00 durante o estudo de memória, os quatro aliases, o agente `pipeline-b3-mcp` e três tools do MCP B3. Origem: consulta ao gateway em 2026-12-08.
- A spec do diagnóstico está em rascunho, e o plano das fases só começa quando ela for aprovada. Origem: `docs/specs/2026-11-16-carteira-diagnostico.md`.
