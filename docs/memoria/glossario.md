# Glossário

- Diagnóstico: o relatório descreve a carteira (pesos, distância até os limites que o investidor declarou) e não diz o que comprar ou vender. É o oposto de recomendação, que as Resoluções CVM 19 e 20 regulam.
- Posição: um ativo da carteira, com ticker, quantidade e preço médio.
- Perfil: o que o investidor declara no YAML: `investidor_id`, `limite_ativo_pct`, `limite_setor_pct`, `horizonte_anos`, `restricoes`, `acompanhamento` e `teses`. Limite ausente vale `None`, e o relatório não o compara.
- Restrição: grupo nomeado de tickers que o investidor declara fora do critério dele (por exemplo, sem estatais). O código confere se a carteira tem algum desses tickers.
- Tese: motivo que o investidor dá para manter um ativo, escrito no YAML ou dito na conversa (registrado pelo LangMem). Pode levar um indicador (`dividend_yield`, `pl` ou `roe`), lido de `get_fundamental_data` do MCP B3.
- Setor e subsetor: campos de `get_company_profile`, vindos da classificação setorial da B3. O peso por setor usa o `setor`.
- Gateway: o LiteLLM, único caminho do produto para LLM, MCP e agentes.
- Juiz de recomendação: guardrail `llm_as_a_judge` do gateway, em `logging_only`, que a carteira pede no corpo de cada chamada de modelo. Ele só registra o veredito, e o detector em código continua sendo a barreira do relatório.
- Alias de modelo: o nome estável que o gateway expõe (`gemini-flash`, `gemini-pro`, `claude-sonnet`, `embedding`).
- Chave virtual: a credencial da carteira no gateway, que libera só os aliases, o agente e as tools de leitura de que ela precisa. A master key nunca entra aqui.
- A2A: protocolo pelo qual a carteira pede a análise de uma ação ao agente `pipeline-b3-mcp`, um ticker por mensagem.
- Janela deslizante: o limite de N análises em andamento ao mesmo tempo.
- Conteúdo externo: texto de notícia ou de página web, que entra em prompt dentro de `<conteudo_externo>` e nunca vai para a memória de longo prazo.
- Portão de merge: os sensores determinísticos que rodam no `pre-merge-commit` (lint e suíte completa).
