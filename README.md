# Análise de carteira B3

Este repositório é o orquestrador de carteira de um ecossistema de agentes de investimento para a bolsa brasileira. A ideia: quem tem de 10 a 15 ações não enxerga a carteira como um todo, porque a análise de cada ação existe (no pipeline de inteligência financeira) mas ninguém junta as análises, os pesos e os limites que o próprio investidor declarou.

O fluxo previsto recebe as posições, pede a análise de cada ação ao pipeline por A2A, através do gateway LiteLLM, e devolve um relatório rotulado `[Diagnóstico da Carteira]` com o peso de cada posição e de cada setor contra os limites do investidor. Ele traz também a concentração da carteira e, sobre um ano de fechamentos, a volatilidade, o VaR, a maior queda, a correlação entre os ativos, a contribuição de cada um ao risco e o beta, ao lado do IBOV e do CDI do mesmo período. Com a memória ligada (`CARTEIRA_MEMORIA_URL`, no Postgres do gateway), ele compara com o diagnóstico anterior e mostra as restrições e as teses que o investidor declarou no YAML. O comando `conversar` responde "e se eu tirar a VALE3?" recalculando em código a partir do último diagnóstico, guarda a conversa e registra as teses que o investidor disse nela. O painel em Streamlit (`docker compose up -d --build painel`, em http://localhost:8502) junta as três coisas numa tela. É um diagnóstico e nunca uma recomendação: as Resoluções CVM 19 e 20 regulam quem recomenda valor mobiliário, e o projeto fica de fora delas. O relatório não diz o que comprar ou vender.

## Por que ele existe

É um projeto de estudo. Ele serve para exercitar, num caso concreto, um gateway de LLM como único caminho de saída, agentes que conversam por A2A, ferramentas por MCP e memória em camadas. Serve também para mostrar com número se o uso de IA no desenvolvimento é eficiente: o harness de desenvolvimento (contexto, skills, agentes, hooks e memória do projeto) fica versionado aqui, e o método de medição está em `docs/registro/eficiencia.md`.

## Como rodar

```bash
uv sync                                   # dependências, com o grupo dev
uv run pytest -q                          # testes, sem rede externa
uv run ruff check src tests scripts       # lint
uv run python -m fluxo_carteira           # confere se o gateway responde em LITELLM_BASE_URL
uv run python -m fluxo_carteira analisar VALE3   # pede uma análise real ao agente pelo gateway (gasta LLM)
uv run python -m fluxo_carteira diagnosticar carteiras/exemplo.yaml   # diagnóstico da carteira inteira (gasta LLM)
git config core.hooksPath .githooks       # ativa os hooks do repositório, uma vez por clone
```

Para rodar dentro da rede do ecossistema, crie a rede uma vez com `docker network create agentes-net` e use `docker compose run --rm --build carteira`. Copie o `.env.example` para `.env` e preencha a chave virtual da carteira, que nunca é a master key do gateway.

## Mapa do repositório

- `AGENTS.md`: regras de trabalho, lidas por Claude Code (via `CLAUDE.md`) e por Antigravity.
- `docs/specs/`, `docs/planos/`, `docs/decisoes/`: o desenvolvimento é guiado por especificação. A spec diz o quê e por quê, o plano diz como, e cada decisão tem o motivo e a condição para reabrir.
- `docs/memoria/`: estado atual, fatos sobre os outros projetos, armadilhas e glossário.
- `.agents/`: fonte única das skills e dos agentes. A pasta `.claude/` é gerada a partir dela com `uv run python scripts/gerar_harness.py` e não se edita.
- `.githooks/`: barram commit fora do formato e merge com lint ou testes quebrados.

## Projetos vizinhos

Este repositório não importa código dos outros. Ele depende deles em execução, cada um subindo pelo próprio compose na rede `agentes-net`:

- [`litellm-gateway-b3`](https://github.com/igorc22/litellm-gateway-b3): o gateway LiteLLM, com chaves virtuais, cotas, fallback, cache e traces no LangSmith. Por ele passam o LLM, o A2A e o MCP.
- [`mcp-server-b3-finance`](https://github.com/igorc22/mcp-server-b3-finance): o servidor MCP com cotação, histórico de preços e perfil da empresa (incluindo o setor).
- [`pipeline-inteligencia-financeira-b3`](https://github.com/igorc22/pipeline-inteligencia-financeira-b3): o pipeline multi-agente que analisa uma ação. A carteira chama a variante `pipeline-inteligencia-financeira-b3-mcp`, que lê modelo e dados só pelo gateway e ainda não tem repositório publicado.

## Git no Windows

O git no Windows não guarda o bit de execução dos arquivos. Quem clonar em Linux ou Mac precisa marcar os hooks como executáveis, senão o git os ignora sem avisar:

```bash
git update-index --chmod=+x .githooks/commit-msg .githooks/pre-commit .githooks/pre-merge-commit
```

Rode esse comando no Windows quando adicionar os hooks ao git pela primeira vez. Em quem já clonou, `chmod +x .githooks/*` resolve.
