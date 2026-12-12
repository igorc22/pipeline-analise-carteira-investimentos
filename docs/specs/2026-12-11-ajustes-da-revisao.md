# Spec: ajustes da revisão de 2026-12-10 nos cinco repositórios

Status: implementada (2026-12-11, sem a etapa das imagens; aval do Igor em 2026-12-11, com as recomendações das seis decisões)
Data: 2026-12-11
Plano: `docs/planos/2026-12-11-ajustes-da-revisao.md`

## Problema

A revisão de 2026-12-10 achou documentação, comentários, imagens e memória que ficaram para trás depois das fases 4 e 5, do painel, do bootstrap do gateway e do juiz de recomendação. O levantamento ficou espalhado em quatro rascunhos, e a releitura de 2026-12-11 achou erros neles: a 12ª tool do MCP dada como `detect_stock_anomalies`, o clone dado como calculando risco localmente e propostas de memória sem texto exato. Antes das publicações no GitHub, cada repositório precisa dizer o que o código faz hoje.

## Objetivo

Uma lista única de ajustes, por repositório, com o texto exato onde a mudança é de memória, a ordem de execução e critérios que o harness daqui consiga cobrar.

## Fora do escopo

- Código de produção, com uma exceção possível: o padrão de ticker do pipeline original (decisão 2).
- Migrar o gateway em uso para o `servidores.yaml`. Isso exige tirar os cadastros da interface do Postgres e trocar o id dos agentes nas chaves, e pede plano próprio no `litellm`. Aqui só entra a correção do README de quem sobe do zero.
- `maximum_spend_logs_retention_period` no `litellm/config.yaml`. É melhoria, não incongruência.
- As pendências técnicas do clone: regenerar `pipeline-inteligencia-financeira-b3-mcp/tests/evals/fixtures/` (de 2026-12-08) e reaproveitar a sessão MCP em `pipeline-inteligencia-financeira-b3-mcp/fluxo_financeiro/mcp_b3/cliente.py`.
- O push de cada repositório. A spec só exige que a fatia de um repositório esteja mergeada antes do push dele.

## Regras

1. Uma fatia por repositório, num ramo próprio (`git switch -c docs/ajustes-da-revisao`), com commit e merge no formato que o `AGENTS.md` dele pede. Nada de push.
2. Nenhuma fatia de vizinho começa sem a autorização do Igor para aquele repositório, anotada no plano com a data.
3. Antes de mudar um texto que afirma um fato, o fato é conferido no HEAD do repositório dono (skill `conferir-vizinho`). Um item da seção "Conferir antes de editar" não vira texto sem essa conferência.
4. Observação de execução (chamada pelo gateway, container rodando, trace) guarda a data e a sessão em que foi feita. Ela não ganha commit novo sem rodar de novo.
5. `AGENTS.md` e `CLAUDE.md` dos quatro vizinhos são arquivos locais, fora do git (cada `.gitignore` os lista). O ajuste neles não gera commit, e o relato da fatia diz isso.
6. Ordem: as fatias dos vizinhos; depois a documentação da carteira; por último a memória da carteira, que cita os hashes finais de cada vizinho.
7. O texto vem antes das imagens. Os desenhos saem do Excalidraw, sem arquivo-fonte nos repositórios (nenhum `.excalidraw`), e a revisão deles é uma etapa à parte, depois de todas as fatias de texto. Esta spec lista o rótulo que muda em cada imagem para essa etapa. Captura de tela do gateway só com o gateway no ar e os cadastros atuais.

## Decisões do Igor (2026-12-11)

O Igor aprovou a recomendação de cada uma. A aprovação vale também como autorização para as fatias dos quatro vizinhos, nos ajustes que esta spec lista e em nenhum outro.

1. O histórico da carteira fica em ordem: nenhum commit da `main` tem data de autor anterior à de um dos pais (critério 8).
2. O pipeline original recusa a B3SA3: extração em `pipeline-inteligencia-financeira-b3/fluxo_financeiro/shared/utils.py` linha 21 e validação na linha 55, as duas com `[A-Z]{4}[0-9]{1,2}`. Ele recebe o conserto do clone (`d0ad69a`, `fix: ticker com dígito no meio do código, como B3SA3`), com o teste antes do código.
3. Uma decisão nova, `2026-12-11-sem-tools-de-memoria-no-mcp.md` em `docs/decisoes/`, no modelo de `docs/modelos/decisao.md`, registra que a memória não tem tools. A fase 5 saiu com a memória lida e gravada pelo código (`src/fluxo_carteira/memoria.py` e `src/fluxo_carteira/conversa.py`, sem `bind_tools` nem as tools do LangMem), mas o `AGENTS.md` (linha 43) e o plano das fases (linha 213) ainda dão a escolha como aberta. A decisão volta à mesa quando o modelo da conversa precisar decidir sozinho quando ler ou gravar memória.
4. As entradas 2, 3 e 4 de `docs/memoria/armadilhas.md` (`--allow-hosts`, `LITELLM_BASE_URL` no container e `docker network create agentes-net`) saem, porque repetem o `AGENTS.md`, e a skill `curar-memoria` não deixa a memória repetir o `AGENTS.md`.
5. Branches locais. Os sete ramos do `litellm` já mergeados na `main` (`feat/`, `chore/` e `docs/`) saem com `git branch -d`, que recusa ramo não mergeado. Os ramos `backup/` dos vizinhos ficam até a última publicação.
6. Os quatro rascunhos de 2026-12-10 em `docs/specs/` (a revisão consolidada e as três notas de achados) nunca entraram no git e saem no fim da execução. Esta spec os substitui por inteiro.

## Conferir antes de editar

A releitura de 2026-12-11 não cobriu estes pontos. Eles valem como suspeita até a conferência da regra 3:

- As imagens, com exceção de `docs/imagens/mapa-carteira.png`. A descrição das outras veio das notas, e os GIFs foram vistos só pelo primeiro quadro.
- A linha 241 do `AGENTS.md` do MCP (imagem nunca buildada). Em 2026-12-11 o Docker estava desligado, e o container `healthy` que as notas citam não pôde ser visto de novo.
- O `CLAUDE.md` local do pipeline original: as linhas 270 (`feat/busca-tavily` sem merge), 289 e 290 (MCP e A2A no roteiro) e 318 e 319 (`camelCase`) conferem com as notas, e o aviso de `snake_case` que as contradiz não foi lido.
- O `git ls-remote` de 2026-12-11 mostrou o MCP em `68bf314` e o `litellm` em `2d0b8c8` no GitHub. Repetir antes de cada fatia.

## Ajustes no `litellm`

HEAD `7dc585c` em 2026-12-11.

- `litellm/README.md`: as linhas 9, 19 e 115 dizem que o Postgres fica fora da `agentes-net`. Hoje ele entra nela com o apelido `postgres-agentes` (`litellm/docker-compose.yml`, linhas 57 a 63). A linha 3 cita os notebooks, e a pasta `notebooks/` não existe. A linha 56, em "Subir do zero", manda incluir o `servidores.yaml` no `config.yaml` e não manda montar `./servidores.yaml:/app/servidores.yaml:ro` no compose. A linha 125 cita só o `pipeline-b3`, e o destino da carteira é o `pipeline-b3-mcp`. A linha 130 diz que o alias `embedding` não foi conferido, e a carteira já o usa com `dimensions=1536`. A estrutura (linhas 28 a 39 e 50) omite `guardrails.yaml`, `servidores.yaml`, `bootstrap/` e o `Makefile`.
- `litellm/docker-compose.yml`: o comentário da linha 37 diz que o Postgres e o Redis ficam só na rede privada, e o da linha 64 diz que só a rede do Compose enxerga o banco. Os dois passam a dizer que o banco também está na `agentes-net` e que não publica porta.
- `litellm/guardrails.yaml`: os comentários das linhas 1, 2 e 4 dizem que o juiz fica ligado à chave da carteira pelo bootstrap. Hoje ele é pedido no corpo da chamada, porque guardrail por chave exige LiteLLM Enterprise (`litellm/bootstrap/gateway.yaml`, linha 22).
- `litellm/docs/decisoes.md` é um diário, e o texto antigo não se reescreve. As linhas 27 e 45 contam a flag que desliga o gateway; entra um parágrafo datado dizendo que a carteira e o clone não têm essa flag e que o gateway é o único caminho deles. A seção "O que ainda não resolvi" (linhas 87 a 101) fica só com o que segue aberto: o MCP sem autenticação, o servidor do RAG, o papel por projeto no Postgres, a migração para o `servidores.yaml` e o juiz que só registra. Saem as pendências resolvidas nas seções anteriores: aliases sem chamada real, LangSmith sem trace, falta de chave virtual, tools da Brapi e da Tavily sem teste, A2A sem chamada e a linha 97, que a linha 100 e as linhas 71 a 77 já respondem. O fallback para o `claude-sonnet` fica, desligado por escolha (sem `ANTHROPIC_API_KEY`).
- `litellm/bootstrap/inventario.md`: o guardrail aparece como inexistente e ligado à chave (linhas 41, 67, 75 e 76), o `servidores.yaml` e o `pipeline-b3` aparecem como decisões abertas da G5 (linhas 19, 26 e 27), e a tabela de variáveis (linhas 55 a 57) dá como faltando o que já existe: `LANGSMITH_TENANT_ID` (`litellm/.env.example`, linha 45), `CARTEIRA_MEMORIA_URL` no `.env.example` da carteira e o registro pelo bootstrap no README do clone (`d3a7e8b`).
- `litellm/AGENTS.md` (local): a linha 18 exige `LITELLM_ENABLED=false` em todo cliente e passa a dizer que a regra vale só para o pipeline original. As linhas 7, 41 a 45 e 56 citam `notebooks/`. A estrutura (linhas 47 a 59 e 68) omite `guardrails.yaml`, `servidores.yaml`, `bootstrap/` e o `Makefile`. A linha 75 diz que MCP e A2A não ficam em arquivo.
- Remover `litellm/sh.exe.stackdump`, resíduo de uma falha do `msys-2.0.dll`, sem rastreio no git.
- Imagens: `litellm/docs/img/litellm-arquitetura.png` (de `ada2043`) mostra 9 tools, só a master key, o agente `pipeline-b3`, o Postgres fora da `agentes-net` e "bypass por flag", e não mostra `guardrails.yaml`, `servidores.yaml` nem `bootstrap/`. `litellm/docs/img/litellm-ui-agents.png` mostra só o `pipeline-b3` em "Needs Setup".

## Ajustes no `mcp-server-b3-finance`

HEAD `643cbc1` em 2026-12-11.

- `mcp-server-b3-finance/AGENTS.md` (local): a linha 11 diz "só stdio", e o `docker-compose.yml` sobe `streamable-http` na porta 8000, na `agentes-net`, com o apelido `mcp-b3`. A linha 220 diz que o `uv.lock` está fora do git, e `git ls-files uv.lock` o lista. A linha 241 depende da conferência com o Docker ligado.
- Roteiro, na linha 225 do `AGENTS.md` e na 227 do README: "pipeline passar a consumir este servidor" vira dois fatos. O clone e a carteira já consomem pelo gateway, e o clone pede `get_risk_metrics` e `get_piotroski_score` ao servidor. O pipeline original ainda calcula risco e Piotroski em `pipeline-inteligencia-financeira-b3/fluxo_financeiro/tools/financial_data.py` (linhas 224 e 442).
- Imagens: `mcp-server-b3-finance/docs/imagens/arquitetura-mcp.png` mostra 9 tools. São 12: mercado 7, risco 1, macro 2 (com `get_cdi_history`), notícias 1 e web 1, cada grupo num arquivo de `mcp-server-b3-finance/src/mcp_server_b3/tools/`. Na faixa do que falta, só o cache continua ausente. `mcp-server-b3-finance/docs/imagens/litellm-mcp-tools.png` mostra "Available Tools 9", e a legenda da linha 114 do README muda junto com a captura.

## Ajustes no `pipeline-inteligencia-financeira-b3-mcp`

HEAD `f510281` em 2026-12-11, sem remote.

- `README.md`: as linhas 7 e 110 citam 436 testes, e a coleta dá 440 unitários mais 7 evals. As linhas 7 e 178 dizem que a chave virtual não tem o `gemini-pro`, contra a linha 49 e a chave `pipeline_inteligencia_b3` de `litellm/bootstrap/gateway.yaml` (linha 30), que o inclui. A linha 177 dá `get_company_profile` e `search_web` como de um ramo não mergeado, e esse ramo está na `main` do MCP desde `68bf314`. A linha 7 abre com "Estado em 19/11/2026" e mistura essa prova contra o gateway com a contagem de testes. A data da prova fica, e a contagem nova ganha a data dela, porque a prova não roda de novo nesta spec.
- `AGENTS.md` (local), linha 9: 436 testes, "ainda precisa do alias `gemini-pro`" e a conferência de 17/11/2026.
- Imagem `pipeline-inteligencia-financeira-b3-mcp/docs/img/arquitetura.png`: mostra 11 tools (são 12) e o `gemini-pro` pendente na chave. O rótulo "LangSmith ativo via LANGSMITH_AGENT_ID" está certo, porque quem lê essa variável é o SDK do LangSmith.

## Ajustes no `pipeline-inteligencia-financeira-b3`

HEAD `030a61c` em 2026-12-11.

- `README.md`, linha 160: 390 testes. A coleta dá 429 unitários mais 7 evals.
- `CLAUDE.md` (local), depois da conferência: tirar o "sem merge" do `feat/busca-tavily`, registrar o merge do agente A2A (`030a61c`), tirar MCP e A2A do roteiro futuro e resolver o conflito entre `camelCase` e `snake_case`.
- Padrão de ticker, conforme a decisão 2.

## Ajustes na carteira

- `AGENTS.md`: a tabela de vizinhos (linha 21) passa a listar as cinco tools da chave, com `get_fundamental_data`. A linha 9 cita o detector ampliado, o painel e o juiz pedido no corpo das chamadas. A regra da linha 43 aponta para a decisão 3. O comando de lint (linha 55) fica igual ao da linha 131. A estrutura deixa de dizer que as dependências entram por fase (linha 81), põe `LANGSMITH_*` e `CARTEIRA_MEMORIA_URL` no `.env.example` (linha 86), põe o serviço `painel` no compose (linha 88) e põe o comando `conversar` no `cli.py` (linha 91).
- Lint: `dashboard` entra no `ruff check` do `AGENTS.md` (linhas 55 e 131), do `README.md` (linha 42), do `.githooks/pre-commit` e do `.githooks/pre-merge-commit`. Em 2026-12-11, `uv run ruff check dashboard` passou sem nenhum aviso.
- `README.md`: a linha 5 deixa de dizer "O fluxo previsto". "Como rodar" ganha o `conversar` e o `docker compose up -d --build painel`. Em "Projetos vizinhos", o MCP passa a citar o CDI diário (`get_cdi_history`) e os múltiplos (`get_fundamental_data`).
- `docs/planos/2026-11-16-fases-da-carteira.md`: o status do cabeçalho passa a cobrir as fases 4 e 5 e o painel. As linhas 11, 15, 17 e 27 ganham o estado de hoje ao lado do da época: 12 tools no MCP, 5 na chave e o Postgres na `agentes-net`. A linha 194 cita `get_fundamental_data`. Na seção "Em aberto", o item 1 aponta para `docs/decisoes/2026-12-10-memoria-langgraph-e-langmem.md`, o item 2 para a decisão 3 e o item 3 para `docs/decisoes/2026-12-09-janela-4-e-timeout-180.md`.
- `docs/imagens/mapa-carteira.png`: a caixa do LiteLLM troca `embedding (3072 dimensões)` por 1536, que é o padrão de `criar_embeddings` em `src/fluxo_carteira/llm.py`. A etiqueta "repositório no GitHub só no dia 12" na caixa do pipeline MCP muda para "ainda sem repositório no GitHub".
- As três notas e a spec consolidada, conforme a decisão 6.

## Memória da carteira

Esta é a última fatia, pela skill `curar-memoria`. Onde aparece `<HEAD do ...>` ou `<data>`, entra o valor do dia da gravação.

`docs/memoria/estado.md`:

1. Linha 3, de `Conferido em 2026-12-09.` para `Conferido em <data>.`
2. Linha 5, de `As fases 1 a 4 do plano das fases estão feitas.` para `As fases 1 a 3 do plano das fases estão feitas.` O resto da linha não muda, e a fase 4 continua na linha 6.
3. Linha 8, a segunda frase passa de `Juízo implícito ("exigindo cautela") continua passando e fica para a camada no gateway.` para `Juízo implícito ("exigindo cautela") passa pelo detector, e quem o registra é o juiz do gateway (entrada do juiz, abaixo).`
4. Linha 11, de `e a spec da memória do produto está aprovada, com o Postgres do gateway e duas entregas.` para `e a spec da memória do produto está implementada, com o Postgres do gateway e as duas entregas abaixo.`
5. Entrada nova: `Seguem abertos em <data>: as medições de docs/registro/eficiencia.md (critério 14 da spec do harness, pendente), os evals da fase 6 e a migração do gateway em uso para o servidores.yaml do litellm. Origem: docs/registro/eficiencia.md, docs/planos/2026-11-16-fases-da-carteira.md e litellm/docs/decisoes.md.` Na gravação, os caminhos vão entre crases.

`docs/memoria/vizinhos.md`:

1. Linha 5, para: `Repositórios no GitHub (conferidos em <data> com git ls-remote): litellm-gateway-b3 (pasta local litellm), mcp-server-b3-finance e pipeline-inteligencia-financeira-b3. O pipeline-inteligencia-financeira-b3-mcp e esta carteira ainda não têm remote.` Os nomes vão entre crases na gravação. A contagem de commits à frente fica de fora, porque vence no primeiro push.
2. Linha 10, de `Conferido em 2026-12-07, mesmo commit,` para `Conferido em 2026-12-07, commit 68bf314,`. Se a releitura de `brapi_client.py` no HEAD confirmar o fato, acrescenta-se `e de novo em <data>, no <HEAD do MCP>`. A linha 11 não muda, porque foi uma chamada pelo gateway com o servidor em `68bf314`.
3. Linha 20, a frase `O b3_finance está no banco do gateway, e não no config.yaml.` passa a: `No gateway em uso, o b3_finance está no banco. O servidores.yaml já descreve o servidor e os agentes em arquivo, mas só entra no include depois que os cadastros da interface saírem do banco, porque um registro no banco com o mesmo nome vence o do arquivo. Conferido em <data>, litellm no <HEAD do litellm>, em config.yaml e docs/decisoes.md.` As linhas 15 e 16 ganham `e de novo em <data>, no <HEAD do litellm>` se a releitura confirmar. As linhas 17 e 18 não mudam.
4. Linha 26, sai a frase `Em 2026-12-08 ele já tinha commits locais, sem remote (último 8ea709c).`, que a linha 31 contradiz: o conserto do ticker que está em `8ea709c` é de 2026-12-10. Nas linhas 27 e 29, `commit 6063f30` passa a `conferido de novo em <data>, no <HEAD do clone>`, depois de reler `fluxo_financeiro/mcp_b3/cliente.py` e `servidor_a2a/executor.py`. Na linha 33, sai `commit 8ea709c`, e a origem fica com a data e a sessão `carteira-exemplo-6403dd62` (regra 4).
5. Seção do pipeline original, entrada nova, conforme a decisão 2. Se o original ficar como está: `O padrão de ticker do pipeline original é [A-Z]{4}[0-9]{1,2}, na extração e na validação de fluxo_financeiro/shared/utils.py, e recusa a B3SA3. Conferido em 2026-12-11, commit 030a61c.` Se for consertado, a entrada cita o merge do conserto.

`docs/memoria/glossario.md`:

1. Linha 5, para: `Perfil: o que o investidor declara no YAML: investidor_id, limite_ativo_pct, limite_setor_pct, horizonte_anos, restricoes, acompanhamento e teses. Limite ausente vale None, e o relatório não o compara.`
2. Verbete novo: `Restrição: grupo nomeado de tickers que o investidor declara fora do critério dele (por exemplo, sem estatais). O código confere se a carteira tem algum desses tickers.`
3. Verbete novo: `Tese: motivo que o investidor dá para manter um ativo, escrito no YAML ou dito na conversa (registrado pelo LangMem). Pode levar um indicador (dividend_yield, pl ou roe), lido de get_fundamental_data do MCP B3.`
4. Verbete novo: `Juiz de recomendação: guardrail llm_as_a_judge do gateway, em logging_only, que a carteira pede no corpo de cada chamada de modelo. Ele só registra o veredito, e o detector em código continua sendo a barreira do relatório.`

`docs/memoria/armadilhas.md`: remover as entradas 2, 3 e 4, conforme a decisão 4.

## Critérios de aceite

1. O `AGENTS.md` da carteira lista as cinco tools da chave, com `get_fundamental_data`, cita o comando `conversar` e o serviço `painel` na estrutura e não diz mais "decisão final na fase 5".
2. O `ruff check` do `AGENTS.md`, do `README.md`, do `.githooks/pre-commit` e do `.githooks/pre-merge-commit` inclui `dashboard`.
3. O `README.md` da carteira não tem "O fluxo previsto", mostra o `conversar` e o `painel` em "Como rodar" e cita `get_cdi_history` e `get_fundamental_data` entre os vizinhos.
4. O plano das fases cita `get_fundamental_data`, e os três itens de "Em aberto" apontam para a decisão que os resolveu.
5. Existe a decisão sobre as tools de memória em `docs/decisoes/`, com status vigente.
6. A memória tem as mudanças aprovadas: `estado.md` sem `Conferido em 2026-12-09`, `vizinhos.md` sem `mesmo commit` nem `último 8ea709c`, o verbete Perfil com `horizonte_anos`, e `uv run pytest -q tests/harness` passa.
7. Os quatro rascunhos de 2026-12-10 em `docs/specs/` não existem.
8. Nenhum commit da `main` da carteira tem data de autor anterior à de um dos pais.
9. O plano registra, para cada vizinho, o merge da fatia, os arquivos locais ajustados sem commit e a saída do comando de conferência daquele repositório (a suíte de testes para o MCP e os dois pipelines, e `docker compose config -q` para o `litellm`).
10. Pendente: etapa das imagens, depois do texto. O plano registra, para cada imagem desta spec, se foi trocada e em qual commit, ou se continua pendente, e por quê.
