# Vizinhos

Cada fato leva "conferido em data, repositório e commit". Para conferir de novo, use a skill `conferir-vizinho`.

Repositórios no GitHub (conferidos em 2026-12-11 com `git ls-remote`): `litellm-gateway-b3` (pasta local `litellm`), `mcp-server-b3-finance` e `pipeline-inteligencia-financeira-b3`. O `pipeline-inteligencia-financeira-b3-mcp` e esta carteira ainda não têm remote.

## mcp-server-b3-finance

- Tem 12 tools: `get_stock_quote`, `get_company_profile`, `get_fundamental_data`, `get_historical_prices`, `get_quarterly_history`, `get_piotroski_score`, `get_economic_indicators`, `get_cdi_history`, `get_risk_metrics`, `detect_stock_anomalies`, `search_financial_news` e `search_web`. O `get_cdi_history` devolve o CDI diário em % ao dia (série 12 do SGS) no envelope `dados` e `avisos`, e o `get_historical_prices` aceita `IBOV` ou `^BVSP`. Conferido em 2026-12-10, `mcp-server-b3-finance` no merge `643cbc1`, em `mcp-server-b3-finance/src/mcp_server_b3/tools/`, e pelo gateway com a chave da carteira.
- `get_company_profile` devolve `setor` e `subsetor` (Brapi). Conferido em 2026-12-07, commit `68bf314`, e de novo em 2026-12-11, no `e0f3eeb`, em `mcp-server-b3-finance/src/mcp_server_b3/clients/brapi_client.py`.
- Os dois campos vêm na classificação da B3, em português (por exemplo "Serviços Financeiros" e "Energia"), dentro do envelope `{"dados": ..., "avisos": [...]}`. Os 12 ativos da carteira de exemplo vieram com os dois preenchidos, e o resultado está em `tests/fixtures/setores_exemplo.json`. Conferido em 2026-12-08, pelo gateway, com o servidor no commit `68bf314`.

## litellm

- O fallback de `gemini-flash` e de `gemini-pro` é `claude-sonnet`. O cache de respostas usa Redis com ttl de 3600 segundos. Conferido em 2026-12-07, `litellm` no commit `2d0b8c8`, e de novo em 2026-12-11, no `b879b8a`, em `config.yaml`.
- Os agentes A2A permitidos para cadastro pela interface são `pipeline-b3` e `pipeline-b3-mcp`. Conferido em 2026-12-07, commit `2d0b8c8`, e de novo em 2026-12-11, no `b879b8a`, em `user_url_allowed_hosts`.
- O cartão do agente que o gateway publica (`/a2a/pipeline-b3-mcp/.well-known/agent-card.json`) traz `localhost:4000` na URL, então um cliente dentro do Docker não deve segui-lo. Conferido em 2026-12-08, pelo gateway, commit `2d0b8c8`.
- Numa análise A2A, o `x-litellm-session-id` de quem chama chega às chamadas internas do agente e agrupa o custo, mas essas chamadas são cobradas na chave do próprio agente (`pipeline_inteligencia_b3`), e só o envio da mensagem cai na chave do chamador. Um limite de orçamento na chave do chamador não limita o gasto das análises. Conferido em 2026-12-08, nos logs de gasto do gateway (`/spend/logs`), numa análise da VALE3 que custou US$ 0,0143 em 37 linhas, commit `2d0b8c8`.
- A chave do LangSmith do gateway é de organização (`lsv2_sk`) e só grava com o id do workspace, que o LiteLLM lê de `LANGSMITH_TENANT_ID` e manda como `x-tenant-id`. Sem ele, a API responde 403 mesmo com a chave válida. Conferido em 2026-12-09, LiteLLM 1.109.1 no container `litellm-litellm-1`, em `integrations/langsmith.py`, e com uma chamada que chegou ao projeto `litellm-gateway`.
- Liberar uma tool MCP para uma chave exige dois passos: a tool na `mcp_tool_permissions` da chave e na lista `allowed_tools` do cadastro do servidor. No gateway em uso, o `b3_finance` está no banco. O `servidores.yaml` já descreve o servidor e os agentes em arquivo, mas só entra no `include` depois que os cadastros da interface saírem do banco, porque um registro no banco com o mesmo nome vence o do arquivo. Conferido em 2026-12-11, `litellm` no `b879b8a`, em `config.yaml` e `litellm/docs/decisoes.md`. Sem o segundo passo, a chamada volta com "not allowed for server b3_finance". Conferido em 2026-12-10, em `/key/info` e `/v1/mcp/server/{id}`, LiteLLM 1.109.1.
- O Postgres está na `agentes-net` com o apelido `postgres-agentes`. O papel `carteira_memoria` só conecta no banco `agentes`, com `search_path` em `carteira, public`, e tem a conexão ao banco `litellm` recusada. Papel e schema novos entram por `postgres/migracoes/`, rodado à mão. Conferido em 2026-12-10, `litellm` no merge `2f82811`, com `psql` de dentro da rede.
- A chamada do próprio juiz de um `llm_as_a_judge` não aparece nos logs de gasto do gateway, nem na sessão nem fora dela, e só entra na conta do provedor. Conferido em 2026-12-10, LiteLLM 1.109.1, com o `/spend/logs/v2` na janela da medição.

## pipeline-inteligencia-financeira-b3-mcp

- É o agente de destino da carteira, cadastrado no gateway como `pipeline-b3-mcp`. Lê modelo e dados só pelo gateway. Conferido em 2026-12-07 por leitura do repositório, então sem commit.
- O cliente MCP dele (`fluxo_financeiro/mcp_b3/cliente.py`) abre uma sessão por chamada de tool, e o SDK faz um `list_tools` por sessão. Conferido em 2026-12-07 e 2026-12-08, e de novo em 2026-12-11, no `818b455`. A carteira reaproveita uma sessão por execução para evitar isso.

- O agente não suporta cancelamento: o `cancel` do executor levanta `UnsupportedOperationError`. Se o cliente desiste por tempo, a análise e o gasto dela continuam. Conferido em 2026-12-08, e de novo em 2026-12-11, no `818b455`, em `servidor_a2a/executor.py`.
- A recusa de dois tickers numa mensagem volta como tarefa em `TASK_STATE_REJECTED`, sem chamar modelo. Conferido em 2026-12-08, pelo gateway, com a mensagem "VALE3 PETR4".
- O padrão de ticker do agente aceita dígito no meio do código, como `B3SA3`, o mesmo formato da carteira (`[A-Z][A-Z0-9]{3}[0-9]{1,2}`). Até o commit `6063f30` ele era `[A-Z]{4}[0-9]{1,2}` e recusava a B3SA3 com "Ticker inválido". Corrigido e conferido em 2026-12-10, commit `8ea709c`, em `fluxo_financeiro/shared/utils.py`, com uma análise real da B3SA3 pelo gateway (sessão `carteira-cli-B3SA3-076cf2ab`).
- Um container só, com 11 análises ao mesmo tempo, levou de 96 a 165 segundos em cada uma, contra cerca de 22 de uma sozinha. Conferido em 2026-12-09, nos logs do agente, na sessão `carteira-exemplo-7636f1dd`. Com 4 por vez e o cache frio, cada análise levou de 35 a 78 segundos (mediana de 47), conferido em 2026-12-09 no `/spend/logs`, sessão `carteira-exemplo-32fff4b7`.
- O `.env` local liga o tracing do LangSmith com `LANGSMITH_AGENT_ID=pipeline-b3-mcp` e sem `LANGSMITH_PROJECT`. Sem trace pai, os runs vão para `pipeline-b3-mcp-local`. Com o `baggage` da carteira, vão para o projeto da carteira, como filhos do nó `analisar_ativo`. Conferido em 2026-12-09, no trace da sessão `carteira-exemplo-6403dd62`.

## pipeline-inteligencia-financeira-b3

- É o pipeline original e chama o provedor direto. Não é o destino da carteira. Conferido em 2026-12-07, commit `030a61c`.
- O padrão de ticker aceita dígito no meio do código, como `B3SA3`, o mesmo da carteira e do `pipeline-b3-mcp` (`[A-Z][A-Z0-9]{3}[0-9]{1,2}`), na extração e na validação de `fluxo_financeiro/shared/utils.py`. Até o `030a61c` ele recusava a B3SA3. Conferido em 2026-12-11, merge `75e47c7`, com os testes do `test_utils.py` dele.
