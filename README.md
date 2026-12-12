# Análise de carteira B3

Este repositório é o orquestrador de carteira de um ecossistema de agentes de investimento para a bolsa brasileira. A ideia: quem tem de 10 a 15 ações não enxerga a carteira como um todo, porque a análise de cada ação existe (no pipeline de inteligência financeira) mas ninguém junta as análises, os pesos e os limites que o próprio investidor declarou.

O fluxo recebe as posições, pede a análise de cada ação ao pipeline por A2A, através do gateway LiteLLM, e devolve um relatório rotulado `[Diagnóstico da Carteira]` com o peso de cada posição e de cada setor contra os limites do investidor. Ele traz também a concentração da carteira e, sobre um ano de fechamentos, a volatilidade, o VaR, a maior queda, a correlação entre os ativos, a contribuição de cada um ao risco e o beta, ao lado do IBOV e do CDI do mesmo período. Com a memória ligada (`CARTEIRA_MEMORIA_URL`, no Postgres do gateway), ele compara com o diagnóstico anterior e mostra as restrições e as teses que o investidor declarou no YAML. O comando `conversar` responde "e se eu tirar a VALE3?" recalculando em código a partir do último diagnóstico, guarda a conversa e registra as teses que o investidor disse nela. O painel em Streamlit (`docker compose up -d --build painel`, em http://localhost:8502) junta as três coisas numa tela. É um diagnóstico e nunca uma recomendação: as Resoluções CVM 19 e 20 regulam quem recomenda valor mobiliário, e o projeto fica de fora delas. O relatório não diz o que comprar ou vender.

## Como fica na tela

O painel roda em `127.0.0.1:8502` e lê a carteira fictícia `carteiras/exemplo.yaml`, com 12 ações. O GIF abaixo é um diagnóstico real, gravado em 2026-12-10: levou 3 minutos e 49 segundos, e a fila de análises aparece acelerada (cada ativo conclui por A2A, 4 ao mesmo tempo). Depois da última análise, o painel mostra o relatório e a rolagem passa pelas análises que o pipeline devolveu.

![Diagnóstico da carteira de exemplo rodando no painel, com as análises concluindo uma a uma](docs/imagens/painel-diagnostico.gif)

A aba Conversa responde "e se eu tirar a VALE3?" recalculando os pesos em código, sem pedir conta ao modelo, e a aba Memória lista o perfil, as teses do YAML e a tese que o investidor disse na conversa.

![Conversa sobre o último diagnóstico e aba de memória no painel](docs/imagens/painel-conversa.gif)

## O trace no LangSmith

Cada diagnóstico vira um trace no projeto `carteira-b3-local`. O GIF mostra o do diagnóstico acima (`diagnosticar_carteira`, 231,94 s): o nó `analisar_ativo` com a análise do pipeline por baixo (supervisor, coleta de dados pelas tools do MCP, cálculo das métricas de risco) e, na aba Output, o que o grafo devolveu, com o histórico de fechamentos, o IBOV, o CDI e os pesos por setor. O trace leva a carteira inteira por ser um projeto de estudo.

![Trace do diagnóstico no LangSmith, com a análise do pipeline embaixo de cada ativo](docs/imagens/langsmith-trace.gif)

## Como as peças se ligam

O desenho da carteira mostra o grafo, o gateway por onde passa tudo, o Postgres da memória e o trace do LangSmith. Está no mapa de ideias do projeto, e a imagem é um recorte dele.

![Mapa da carteira: grafo LangGraph, gateway LiteLLM, MCP B3, pipeline por A2A, memória em três camadas e LangSmith](docs/imagens/mapa-carteira.png)

O harness de desenvolvimento tem o mesmo tratamento: os guias que o agente lê antes de agir, os hooks que conferem depois e os papéis de cada modelo.

![Mapa do harness: agente principal, implementador, hooks, specs, planos, decisões e memória](docs/imagens/mapa-harness.png)

## Por que ele existe

É um projeto de estudo. Ele serve para exercitar, num caso concreto, um gateway de LLM como único caminho de saída, agentes que conversam por A2A, ferramentas por MCP e memória em camadas. Serve também para mostrar com número se o uso de IA no desenvolvimento é eficiente: o harness de desenvolvimento (contexto, skills, agentes, hooks e memória do projeto) fica versionado aqui, e o método de medição está em `docs/registro/eficiencia.md`.

## Como rodar

```bash
uv sync                                   # dependências, com o grupo dev
uv run pytest -q                          # testes, sem rede externa
uv run ruff check src tests scripts dashboard   # lint
uv run python -m fluxo_carteira           # confere se o gateway responde em LITELLM_BASE_URL
uv run python -m fluxo_carteira analisar VALE3   # pede uma análise real ao agente pelo gateway (gasta LLM)
uv run python -m fluxo_carteira diagnosticar carteiras/exemplo.yaml   # diagnóstico da carteira inteira (gasta LLM)
git config core.hooksPath .githooks       # ativa os hooks do repositório, uma vez por clone
```

Para rodar dentro da rede do ecossistema, crie a rede uma vez com `docker network create agentes-net` e use `docker compose run --rm --build carteira`. Copie o `.env.example` para `.env` e preencha a chave virtual da carteira, que nunca é a master key do gateway. O painel sobe com `docker compose up -d --build painel`, em http://localhost:8502, e a conversa sobre o último diagnóstico roda com `docker compose run --rm -T carteira python -m fluxo_carteira conversar carteiras/exemplo.yaml < perguntas.txt`, uma pergunta por linha.

## Mapa do repositório

- `AGENTS.md`: regras de trabalho, lidas por Claude Code (via `CLAUDE.md`) e por Antigravity.
- `docs/specs/`, `docs/planos/`, `docs/decisoes/`: o desenvolvimento é guiado por especificação. A spec diz o quê e por quê, o plano diz como, e cada decisão tem o motivo e a condição para reabrir.
- `docs/memoria/`: estado atual, fatos sobre os outros projetos, armadilhas e glossário.
- `docs/imagens/`: os GIFs do painel e os mapas da carteira e do harness que o README usa. Os mapas são recortes do desenho do ecossistema, em tema escuro.
- `.agents/`: fonte única das skills e dos agentes. A pasta `.claude/` é gerada a partir dela com `uv run python scripts/gerar_harness.py` e não se edita.
- `.githooks/`: barram commit fora do formato e merge com lint ou testes quebrados.

## Projetos vizinhos

Este repositório não importa código dos outros. Ele depende deles em execução, cada um subindo pelo próprio compose na rede `agentes-net`:

- [`litellm-gateway-b3`](https://github.com/igorc22/litellm-gateway-b3): o gateway LiteLLM, com chaves virtuais, cotas, fallback, cache e traces no LangSmith. Por ele passam o LLM, o A2A e o MCP.
- [`mcp-server-b3-finance`](https://github.com/igorc22/mcp-server-b3-finance): o servidor MCP com cotação, histórico de preços (com o IBOV), perfil da empresa (incluindo o setor), o CDI diário (`get_cdi_history`) e os múltiplos que as teses acompanham (`get_fundamental_data`).
- [`pipeline-inteligencia-financeira-b3`](https://github.com/igorc22/pipeline-inteligencia-financeira-b3): o pipeline multi-agente que analisa uma ação. A carteira chama a variante `pipeline-inteligencia-financeira-b3-mcp`, que lê modelo e dados só pelo gateway e ainda não tem repositório publicado.

## Git no Windows

O git no Windows não guarda o bit de execução dos arquivos. Quem clonar em Linux ou Mac precisa marcar os hooks como executáveis, senão o git os ignora sem avisar:

```bash
git update-index --chmod=+x .githooks/commit-msg .githooks/pre-commit .githooks/pre-merge-commit
```

Rode esse comando no Windows quando adicionar os hooks ao git pela primeira vez. Em quem já clonou, `chmod +x .githooks/*` resolve.
