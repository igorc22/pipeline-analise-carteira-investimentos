---
name: conferir-vizinho
description: Use antes de afirmar ou escrever, em qualquer arquivo do repositório, um fato sobre outro projeto do ecossistema (quantas tools o MCP B3 tem, que campo uma tool devolve, qual agente é o destino, o que o gateway configura). Confere no código do vizinho e registra data, repositório e commit.
---
<!-- Gerado por scripts/gerar_harness.py a partir de .agents/. Não edite aqui. -->

# Conferir fato de vizinho

Origem: em 2026-12-07 o `AGENTS.md` dizia que o MCP B3 não devolvia o setor da ação e que o agente de destino era o `pipeline-b3`. Os dois estavam errados, e a spec herdaria o erro. O MCP já tinha `get_company_profile` com `setor` e `subsetor`, e o destino era o `pipeline-b3-mcp`.

## Quando usar

Sempre que uma frase nova ou revisada afirmar algo sobre `mcp-server-b3-finance`, `litellm`, `pipeline-inteligencia-financeira-b3` ou `pipeline-inteligencia-financeira-b3-mcp`. Texto antigo do repositório não conta como prova.

## Passos

1. Ache o repositório vizinho na pasta acima deste (`../<nome>`) e leia o código ou a configuração que sustenta o fato. Nome de tool vem de `tools/`, campo de resposta vem dos modelos, aliases e fallbacks vêm da `config.yaml` do gateway.
2. Anote o commit com `git -C ../<nome> rev-parse --short HEAD`. Se o repositório não tiver commit, escreva "sem commit".
3. Se o fato mudou ou estava errado, corrija o texto que o afirmava e procure outros arquivos com a mesma afirmação (`docs/`, `AGENTS.md`).
4. Registre o fato em `docs/memoria/vizinhos.md`, no formato "conferido em data, repositório e commit".
5. Se não der para conferir (vizinho fora do disco, sem acesso), escreva o fato como "não verificado" em vez de afirmá-lo.

## O que não fazer

- Não altere o vizinho. Mudança em outro repositório depende de o Igor pedir.
- Não copie fato de outro documento de texto sem abrir o código.
