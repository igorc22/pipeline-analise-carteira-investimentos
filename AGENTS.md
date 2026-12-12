# AGENTS.md: pipeline-analise-carteira-investimentos

Este arquivo orienta agentes de código (Claude Code, Codex, Cursor e similares) ao trabalhar neste repositório.

## O que é este repositório

Orquestrador de carteira do ecossistema B3. Ele recebe as posições de uma carteira de 10 a 15 ações, pede a análise de cada ação ao pipeline de inteligência financeira por A2A, através do gateway LiteLLM, e escreve um relatório rotulado `[Diagnóstico da Carteira]`. O perfil do investidor, a conversa em andamento e o histórico de diagnósticos ficam em três camadas de memória no Postgres do gateway.

Estado atual: setup e fases 1 a 4 feitos, e as duas entregas da memória (fase 5). Depois delas vieram o detector ampliado (`docs/specs/2026-12-10-detector-ampliado.md`), o painel em Streamlit (`docs/specs/2026-12-10-painel-da-carteira.md`) e o juiz de recomendação do gateway, pedido no corpo de cada chamada de modelo (`docs/specs/2026-12-10-guardrail-no-gateway.md`). O pacote `src/fluxo_carteira` lê a carteira, fala com o gateway por LLM, MCP e A2A, roda o grafo LangGraph (`grafo.py`), calcula a concentração e o risco da carteira sobre um ano de fechamentos, contra o IBOV e o CDI (`metricas.py`), e monta o relatório em código, sem LLM (`relatorio.py`). `python -m fluxo_carteira diagnosticar carteiras/exemplo.yaml` faz o diagnóstico inteiro, com 4 análises por vez e 180 segundos por ativo (`docs/decisoes/2026-12-09-janela-4-e-timeout-180.md`), e rodou dentro do container em 2026-12-09. Não há `Makefile`. O harness de desenvolvimento (contexto, skills, agentes, hooks e memória do projeto) está descrito em `docs/specs/2026-12-07-harness-de-desenvolvimento.md`.

O desenvolvimento é guiado por especificação. A spec fica em `docs/specs/`, o plano em `docs/planos/` (o das fases é `docs/planos/2026-11-16-fases-da-carteira.md`) e cada decisão em `docs/decisoes/`. Spec e plano levam no cabeçalho o status (rascunho, aprovada, implementada ou substituída), a data e a spec de origem, e plano só começa com a spec aprovada. Escreva esses documentos nessas pastas, em português, e não em pasta de plugin ou de ferramenta. As regras de carteira decididas são o peso de cada posição e de cada setor, comparados com os limites que o investidor declarou no perfil, e as métricas da fase 4 (`docs/specs/2026-12-09-metricas-da-carteira.md`): concentração, risco, correlação, contribuição ao risco e comparação com o IBOV e o CDI. A distância até uma alocação-alvo ainda não foi decidida, então não a implemente por conta própria, nem outra métrica fora dessa spec.

## Vizinhos

Este repositório não importa código de nenhum outro. Ele conversa com os vizinhos por protocolo, e cada um sobe pelo próprio compose. O gateway é a porta de saída: LLM e A2A passam por ele, com a chave virtual da carteira em `LITELLM_API_KEY`.

| Serviço | Na rede `agentes-net` | Da máquina | O que este projeto usa |
| :--- | :--- | :--- | :--- |
| Gateway LiteLLM (`litellm`) | `http://litellm:4000` | `http://localhost:4000` | chat e embeddings pelos aliases `gemini-flash`, `gemini-pro`, `claude-sonnet` e `embedding` |
| Pipeline B3 por A2A, pelo gateway (agente `pipeline-b3-mcp`) | `http://litellm:4000/a2a/pipeline-b3-mcp` | `http://localhost:4000/a2a/pipeline-b3-mcp` | análise de uma ação, com relatório em markdown e em JSON |
| MCP B3 (`mcp-server-b3-finance`), pelo gateway | `http://litellm:4000/mcp/`, tools `b3_finance-*` | `http://localhost:4000/mcp/` | cotação, setor e um ano de fechamentos das posições, do IBOV e do CDI diário, e os múltiplos que as teses acompanham, com a chave virtual liberando só `get_stock_quote`, `get_company_profile`, `get_historical_prices`, `get_cdi_history` e `get_fundamental_data` |
| Postgres com pgvector (compose do `litellm`) | `postgres-agentes:5432`, banco `agentes` | sem porta publicada | memória da carteira no schema `carteira`, com o papel `carteira_memoria` e a URL em `CARTEIRA_MEMORIA_URL`; o banco `litellm` fica fechado para esse papel |

O que vale saber de cada contrato antes de escrever um cliente:

- A carteira não chama `pipeline-b3-mcp:10001` nem `mcp-b3:8000` direto. Modelo, agente e tools têm o endereço do gateway, e quem cobra a chave e registra o gasto é ele. O agente de destino é o `pipeline-b3-mcp`, que lê modelo e dados só pelo gateway, então o custo interno de cada análise aparece no painel. O `pipeline-b3` original chama o provedor direto e não é o destino.
- O agente A2A aceita um ticker por mensagem e recusa dois. A análise leva de 20 a 30 segundos, e a skill se chama `analisar_acao`.
- A resposta do agente é um artefato de nome `relatorio`, com uma parte `text/markdown` e, quando o consolidador do pipeline não falha, uma parte `application/json` no formato `{"ticker": ..., "relatorio": {...}}`. Trate a parte JSON como opcional.
- O servidor A2A lê os cabeçalhos `langsmith-trace` e `baggage` para ligar a execução dele ao trace de quem chamou, e guarda o `x-litellm-trace-id` nos metadados. O gateway descarta o `langsmith-trace` e o `baggage` com o nome normal e repassa os dois quando chegam com o prefixo `x-a2a-pipeline-b3-mcp-`, que ele tira antes de entregar (`docs/decisoes/2026-12-09-trace-da-carteira-no-langsmith.md`).
- O MCP devolve erro estruturado, com `causa` e `retryable`, e algumas tools respondem `{"dados": ..., "avisos": [...]}`. Aviso de fonte parcial tem de chegar ao relatório da carteira.
- O nome de cada tool MCP ganha o prefixo do servidor cadastrado no gateway (`b3_finance-get_stock_quote`), e a chave virtual define quais tools a carteira enxerga.
- O setor da ação vem de `get_company_profile` do MCP B3 (campos `setor` e `subsetor`, da Brapi), que o servidor já tem entre as 12 tools. A carteira não mantém tabela própria de setores e não pede campo novo ao MCP para isso.
- O JSON do relatório do pipeline (`RelatorioFinal`) traz `resumo`, `indicadores` (textos no formato `Nome: valor`), `contexto`, `riscos`, `limitacoes` e `diagnostico`. Não traz preço, setor nem métrica de risco como campo. A carteira lê cotação, histórico e setor do MCP B3 pelo gateway.
- O Postgres do gateway está na `agentes-net` desde 2026-12-10, com o apelido `postgres-agentes`. O papel `carteira_memoria` só entra no banco `agentes`, e as tabelas do `PostgresStore` ficam no schema `carteira`. Papel ou schema novo é mudança no repositório `litellm`, por `postgres/migracoes/`.

## Regras que não mudam

- O relatório é diagnóstico, nunca recomendação. As Resoluções CVM 19 e 20 regulam quem recomenda valor mobiliário, e este projeto fica de fora delas: nada de "compre", "venda", preço-alvo ou carteira sugerida. O bloco de alocação mostra a distância entre a carteira e a alocação-alvo que o próprio investidor declarou, e para aí.
- Regra objetiva fica em código. Peso, concentração, VaR, correlação e checagem de restrição saem de função pura testada, e o LLM redige em cima desses números sem recalcular nenhum.
- Um ativo que falha não derruba a carteira. Timeout ou erro numa das análises vira aviso no relatório, com o ticker e a causa.
- Cada camada tem um dono de retry. Os clientes daqui usam `max_retries=0`, o gateway repete 429 e 5xx, e o grafo só decide retry de negócio.
- LLM, A2A e MCP saem pelo gateway, com alias de modelo e chave virtual. A master key nunca entra no `.env` daqui. O gateway é o único caminho: não há flag de bypass, e nenhum cliente daqui chama o provedor, o pipeline ou o MCP direto. Se o gateway cair, a carteira para.
- Tool que o LLM da carteira precise chamar não mora aqui. O Igor prefere acrescentá-la ao MCP B3 e manter um servidor MCP só. A memória não tem tools: o código lê e grava o store direto (`docs/decisoes/2026-12-11-sem-tools-de-memoria-no-mcp.md`). Este repositório não registra tool local, e cálculo determinístico do grafo (peso, concentração) roda como função, sem virar tool.
- Toda chamada A2A propaga o trace do LangSmith.
- Texto que veio de fora (o relatório do pipeline traz trecho de notícia e de página web) entra em prompt dentro de `<conteudo_externo fonte="..." ticker="...">` e nunca é gravado na memória de longo prazo. A memória guarda o que o investidor declarou e os números que o código calculou.
- A memória usa o checkpointer e o store do LangGraph, com o LangMem na camada longa (`docs/decisoes/2026-12-10-memoria-langgraph-e-langmem.md`). A camada factual só é gravada pelo código, com origem `investidor` ou `codigo`. A memória do produto segue `docs/specs/2026-12-10-memoria-da-carteira.md`: a entrega 1 (perfil, último diagnóstico e teses no store, em `memoria.py`) e a entrega 2 (o comando `conversar`, com o checkpointer e o LangMem, em `conversa.py`) estão feitas. O que já vale: três camadas (curta, factual e longa), a longa separada da `cvm_docs` do RAG, nada no `/memory` do proxy, e nenhum Postgres próprio neste repositório. Se a memória precisar de banco, é o do gateway.
- Carteira real é dado pessoal. O `.gitignore` e o `.dockerignore` deixam passar só `carteiras/exemplo.yaml`.
- Não altere outro repositório do ecossistema a partir daqui sem o Igor autorizar a mudança específica.

## Comandos

```bash
uv sync                          # instala as dependências, com o grupo dev (pytest, ruff)
uv run pytest -q                 # testes, sem rede externa
uv run ruff check src tests scripts dashboard   # lint
uv run python -m fluxo_carteira  # confere se o gateway responde em LITELLM_BASE_URL (sai com 1 se não)
uv run python scripts/gerar_harness.py    # regenera .claude/skills e .claude/agents a partir de .agents/
git config core.hooksPath .githooks       # ativa os hooks do repositório, uma vez por clone
uv run python scripts/barramentos.py resumo  # conta os barramentos dos hooks por regra

docker network create agentes-net          # uma vez, antes do primeiro up de qualquer projeto
docker compose config -q                   # valida o compose
docker compose run --rm --build carteira   # a mesma conferência, de dentro da agentes-net
docker compose run --rm carteira python -m fluxo_carteira analisar VALE3   # análise real pelo gateway, gasta chamadas de LLM
docker compose run --rm carteira python -m fluxo_carteira diagnosticar carteiras/exemplo.yaml   # diagnóstico real, cerca de US$ 0,16 com o cache frio
docker compose up -d --build painel          # painel em http://localhost:8502 (diagnóstico, conversa e memória); a 8501 é a do painel do pipeline
docker compose run --rm -T carteira python -m fluxo_carteira conversar carteiras/exemplo.yaml < perguntas.txt   # conversa sobre o último diagnóstico, uma pergunta por linha; --thread ID retoma
```

O serviço `carteira` não publica porta e não tem `restart`: roda uma tarefa e sai. O serviço `painel` usa a mesma imagem, publica só em `127.0.0.1:8502` (não tem login, e cada diagnóstico gasta) e sobe com a telemetria do Streamlit desligada. Dentro do container, `LITELLM_BASE_URL` vale `http://litellm:4000`, definido no `environment` do compose para sobrescrever o `localhost` do `.env`.

O `pytest-socket` bloqueia a rede externa com `--allow-hosts=127.0.0.1,::1`, configurado no `pyproject.toml`. Não troque por `--disable-socket`: no Windows o event loop do asyncio abre um par de sockets locais ao iniciar, e a flag derruba todo teste assíncrono. Nenhum teste chama API real, agente real nem LLM real.

## Estrutura

```
pipeline-analise-carteira-investimentos/
├── AGENTS.md                # este arquivo, lido por Claude Code (via CLAUDE.md) e Antigravity
├── CLAUDE.md                # importa o AGENTS.md
├── README.md                # o intuito do projeto, como rodar e a nota de git no Windows
├── pyproject.toml           # metadados, dependências de execução e grupo dev
├── uv.lock
├── .python-version          # 3.12
├── .gitignore
├── .dockerignore            # lista de permissão: pyproject, uv.lock e src/
├── .env.example             # LITELLM_BASE_URL, LITELLM_API_KEY, LangSmith (opcional) e CARTEIRA_MEMORIA_URL
├── Dockerfile               # builder com uv e runtime enxuto, usuário app
├── docker-compose.yml       # serviços carteira e painel na agentes-net; a carteira com o apelido carteira-b3, o painel em 127.0.0.1:8502
├── src/fluxo_carteira/      # o pacote (layout src, como no MCP)
│   ├── __main__.py          # conferência do gateway e despacho da CLI
│   ├── cli.py               # comandos analisar, diagnosticar e conversar
│   ├── modelos.py           # posição, perfil do investidor e carteira
│   ├── leitor.py            # lê carteiras/*.yaml e recusa o que não respeita o formato
│   ├── llm.py, mcp_b3.py, a2a_b3.py, rastreio.py   # clientes do gateway e rastreio da sessão
│   ├── cotacoes.py, setores.py   # cotação e setor pelo MCP B3
│   ├── pesos.py             # peso por ativo e por setor, funções puras
│   ├── historicos.py        # um ano de fechamentos, o IBOV e o CDI diário pelo MCP B3
│   ├── metricas.py          # concentração, risco, correlação, contribuição e beta, funções puras
│   ├── comparacao.py        # diferença desde o último diagnóstico e restrições violadas, funções puras
│   ├── indicadores.py       # indicadores das teses pelo get_fundamental_data do MCP B3
│   ├── memoria.py           # perfil, diagnósticos e teses no store do LangGraph (Postgres do gateway)
│   ├── simulacao.py         # recálculo da carteira sem ativos, a partir do último diagnóstico
│   ├── conversa.py          # comando conversar: checkpointer, texto de guarda e extração de teses
│   ├── grafo.py             # grafo LangGraph: coleta, análises em paralelo, pesos e relatório
│   ├── relatorio.py         # relatório em função pura, com o detector nos textos de fora
│   └── linguagem.py         # detector de linguagem de recomendação
├── dashboard/app.py         # painel em Streamlit: diagnóstico com andamento, conversa e memória
├── carteiras/               # exemplo.yaml (fictícia); as carteiras reais ficam fora do git
├── estudos/memoria/         # notebooks do estudo de memória, rodados à mão (o Mem0 num ambiente à parte)
├── tests/                   # espelha as pastas de src/fluxo_carteira
│   └── harness/             # testes do próprio harness (texto, caminhos, cabeçalhos, divergência)
├── scripts/                 # gerar_harness.py, validar_commit.py e barramentos.py
├── .githooks/               # commit-msg, pre-commit e pre-merge-commit
├── .agents/                 # fonte única do harness: skills/ e agents/
├── .claude/                 # skills e agents gerados a partir de .agents/ (não edite)
└── docs/
    ├── specs/               # o quê e por quê, com critérios de aceite
    ├── planos/              # como: tarefas, ordem e testes
    ├── decisoes/            # uma decisão por arquivo
    ├── modelos/             # modelo de decisão
    ├── imagens/             # GIFs do painel e mapas (tema escuro) que o README usa
    ├── registro/            # prompts usados e registro de eficiência
    └── memoria/             # estado atual, vizinhos, armadilhas e glossário
```

## Como trabalhar com o Igor

Estas regras valem para qualquer ferramenta. Parte delas também está na configuração pessoal do Claude Code, que o Antigravity não lê.

- Quando o Igor pedir um plano, entregue o plano e pare. Código só depois do aval.
- Trabalhe em fatias pequenas. Ao fim de cada uma, rode `uv run pytest -q` e `uv run ruff check src tests scripts dashboard` e relate o resultado como ele foi.
- Antes de apagar ou sobrescrever algo dele, olhe o que existe e avise. Repositório de outro projeto com trabalho não commitado não se altera sem ele pedir.
- Ambiguidade: se a escolha é reversível e barata, assuma, escreva a suposição na spec ou na decisão e siga. Se for irreversível ou sair do repositório (apagar, commitar, dar push, mexer em outro projeto, gastar com API), pergunte antes.
- Depuração: diagnostique a causa raiz em uma ou duas frases e só depois proponha o menor conserto, sem refatorar o que não é o problema.
- O relato final diz o que mudou e o que ficou pendente, sem recontar cada passo.
- Nenhum arquivo do repositório cita o documento de arquitetura da raiz do ecossistema. Explique o motivo no próprio texto.

## Precedência entre documentos

Decisão vigente vence spec, spec aprovada vence plano, plano vence memória. Conflito entre eles é defeito: corrija o documento de baixo e, se a decisão mudou, escreva uma decisão nova que substitui a antiga (modelo em `docs/modelos/decisao.md`).

## Harness

- A fonte do harness é `.agents/`. Edite lá e rode `uv run python scripts/gerar_harness.py`. Nunca edite `.claude/skills` nem `.claude/agents`, e um teste falha se eles divergirem.
- Antes de escrever um fato sobre outro repositório, use a skill `conferir-vizinho`. Texto antigo do repositório não é prova.
- `docs/memoria/` guarda estado, fatos de vizinhos, armadilhas e glossário. Mudança nela passa pela skill `curar-memoria` e pela aprovação do Igor. O agente `revisor-regulatorio` revisa texto de relatório e de prompt.
- O plano de cada fatia sai no nível que o `implementador` consegue executar sem decidir desenho: arquivos, assinaturas, regras numeradas e testes. Mesmo quando o agente principal implementa, o plano é escrito assim, para a delegação ser possível a qualquer momento.
- Quem planeja e revisa é o agente principal, no modelo mais forte. O agente `implementador`, num modelo mais barato, implementa uma fatia que o plano já detalhou, com teste antes do código e sem commit (`docs/decisoes/2026-12-08-modelo-por-papel.md`).
- Cada teste que cobre um critério de aceite cita a spec e o número do critério em um comentário, no formato `# cobre: <arquivo-da-spec-sem-extensão> CA3`. Um teste confere que toda spec fora do rascunho tem todos os critérios citados.
- `docs/registro/prompts.md` guarda os pedidos feitos aos agentes e o que a verificação disse, e `docs/registro/eficiencia.md` guarda o método e os números do uso de IA. Os hooks anotam cada barramento em `.harness/barramentos.jsonl`, fora do git, e `uv run python scripts/barramentos.py resumo` conta por regra.
- Os hooks de `.githooks/` barram commit fora do formato, lint quebrado e suíte vermelha no merge. Eval com LLM não roda no merge (`docs/decisoes/2026-12-07-sem-eval-no-merge.md`).

## Escrita

Todo texto passa pelas skills `anti-ai-slop-writing` e `humanizer`: README, este arquivo, planos, specs, mensagens de commit, descrições de PR e células markdown de notebook. Carregue as duas antes de escrever e rode o `humanizer` em modo arquivo depois que o texto estiver salvo.

Português do Brasil com acentuação, sem travessão e sem os símbolos de certo e errado. Decimais com vírgula em texto corrido (`12,34%`, `R$ 1.250,50`). Comentário de código explica o porquê em frase curta.

## Git e convenções

- Branch base `main`. Features em `feat/<nome>`, mergeadas com `--no-ff` depois dos testes.
- Commits em português, formato `tipo: descrição` (feat, fix, test, chore, docs, e `merge: <ramo>` no commit de merge), uma linha, sem corpo e sem linha de coautoria. O hook `commit-msg` confere.
- Nada de commit, push ou repositório remoto sem o Igor pedir.
- Nomes de função e variável em português e `snake_case`, classes em `PascalCase`, constantes em `UPPER_SNAKE_CASE`, docstrings em português. Campo de percentual leva o sufixo `_pct` e guarda o valor em percentual (`32,2`, não `0,322`).
- Campo sem dado é `None`, nunca `0`.
