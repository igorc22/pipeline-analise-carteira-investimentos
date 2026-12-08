# Glossário

- Diagnóstico: o relatório descreve a carteira (pesos, distância até os limites que o investidor declarou) e não diz o que comprar ou vender. É o oposto de recomendação, que as Resoluções CVM 19 e 20 regulam.
- Posição: um ativo da carteira, com ticker, quantidade e preço médio.
- Perfil: o que o investidor declara. Nesta fase, `limite_ativo_pct` e `limite_setor_pct`.
- Setor e subsetor: campos de `get_company_profile`, vindos da classificação setorial da B3. O peso por setor usa o `setor`.
- Gateway: o LiteLLM, único caminho do produto para LLM, MCP e agentes.
- Alias de modelo: o nome estável que o gateway expõe (`gemini-flash`, `gemini-pro`, `claude-sonnet`, `embedding`).
- Chave virtual: a credencial da carteira no gateway, que libera só os aliases, o agente e as tools de leitura de que ela precisa. A master key nunca entra aqui.
- A2A: protocolo pelo qual a carteira pede a análise de uma ação ao agente `pipeline-b3-mcp`, um ticker por mensagem.
- Janela deslizante: o limite de N análises em andamento ao mesmo tempo.
- Conteúdo externo: texto de notícia ou de página web, que entra em prompt dentro de `<conteudo_externo>` e nunca vai para a memória de longo prazo.
- Portão de merge: os sensores determinísticos que rodam no `pre-merge-commit` (lint e suíte completa).
