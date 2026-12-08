# Vizinhos

Cada fato leva "conferido em data, repositório e commit". Para conferir de novo, use a skill `conferir-vizinho`.

Repositórios no GitHub (conferidos em 2026-12-08 com `gh repo list igorc22`): `litellm-gateway-b3` (pasta local `litellm`), `mcp-server-b3-finance` e `pipeline-inteligencia-financeira-b3`. A variante `pipeline-inteligencia-financeira-b3-mcp` não aparece na lista.

## mcp-server-b3-finance

- Tem 11 tools: `get_stock_quote`, `get_company_profile`, `get_fundamental_data`, `get_historical_prices`, `get_quarterly_history`, `get_piotroski_score`, `get_economic_indicators`, `get_risk_metrics`, `detect_stock_anomalies`, `search_financial_news` e `search_web`. Conferido em 2026-12-07, `mcp-server-b3-finance` no commit `68bf314`, em `mcp-server-b3-finance/src/mcp_server_b3/tools/`.
- `get_company_profile` devolve `setor` e `subsetor` (Brapi). Conferido em 2026-12-07, mesmo commit, em `mcp-server-b3-finance/src/mcp_server_b3/clients/brapi_client.py`.

## litellm

- O fallback de `gemini-flash` e de `gemini-pro` é `claude-sonnet`. O cache de respostas usa Redis com ttl de 3600 segundos. Conferido em 2026-12-07, `litellm` no commit `2d0b8c8`, em `config.yaml`.
- Os agentes A2A permitidos para cadastro pela interface são `pipeline-b3` e `pipeline-b3-mcp`. Conferido em 2026-12-07, mesmo commit, em `user_url_allowed_hosts`.

## pipeline-inteligencia-financeira-b3-mcp

- É o agente de destino da carteira, cadastrado no gateway como `pipeline-b3-mcp`. Lê modelo e dados só pelo gateway. Conferido em 2026-12-07 por leitura do repositório, que está sem commit.
- O cliente MCP dele (`fluxo_financeiro/mcp_b3/cliente.py`) abre uma sessão por chamada de tool, e o SDK faz um `list_tools` por sessão. Conferido em 2026-12-07, repositório sem commit.

## pipeline-inteligencia-financeira-b3

- É o pipeline original e chama o provedor direto. Não é o destino da carteira. Conferido em 2026-12-07, commit `030a61c`.
