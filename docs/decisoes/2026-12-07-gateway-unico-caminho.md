# Decisão: o gateway é o único caminho do produto

Status: vigente
Data: 2026-12-07 (registro da decisão tomada no planejamento inicial)
Decidido por: Igor

## Decisão

LLM, A2A e MCP do código de produto saem pelo gateway LiteLLM, com alias de modelo e chave virtual. Não existe flag de bypass (a ideia de um `LITELLM_ENABLED` foi descartada), e nenhum cliente chama provedor, pipeline ou MCP direto. Se o gateway cair, a carteira para.

## Motivo

- Quem cobra a chave e registra o gasto é o gateway, então o custo da carteira e o de cada análise ficam agrupados no painel.
- Um caminho só elimina o mapeamento de nomes de tool com e sem prefixo, que existia só por causa do bypass.
- O agente de destino é o `pipeline-b3-mcp`, que também lê modelo e dados só pelo gateway.

## Alternativas descartadas

- Uma flag `LITELLM_ENABLED` para chamar o provedor e o MCP direto quando o gateway caísse. Exigiria manter dois caminhos e o mapeamento de nomes de tool com e sem prefixo, e deixaria o gasto do bypass fora do painel.

## Quando reabrir

Se o gateway virar um ponto de falha que a carteira não possa tolerar, a alternativa é um segundo gateway, e não um caminho direto ao provedor.
