# Plano: ajustes da revisão de 2026-12-10

Status: implementada (2026-12-11, com a etapa das imagens)
Data: 2026-12-11
Spec de origem: `docs/specs/2026-12-11-ajustes-da-revisao.md`

Todas as fatias são do agente principal. As fatias F2 a F5 mexem nos vizinhos, autorizados pelo Igor em 2026-12-11 ao aprovar a spec, só nos ajustes que ela lista. A etapa das imagens (Excalidraw) vem depois da F8 e não tem passos aqui.

## Ponto de partida

Conferido em 2026-12-11:

- HEADs: carteira `a155cb9`, `litellm` `7dc585c`, `mcp-server-b3-finance` `643cbc1`, clone `f510281`, pipeline original `030a61c`. O `git ls-remote` deu `68bf314` no MCP e `2d0b8c8` no `litellm`.
- A carteira passa com 408 testes. A coleta deu 318 no MCP, 440 mais 7 evals no clone e 429 mais 7 evals no original.
- `uv run ruff check dashboard` passa.
- Nenhum vizinho tem `core.hooksPath`. Só a carteira roda hooks.
- O Docker estava desligado.

## Regras da execução

1. Antes de editar um arquivo local fora do git (`AGENTS.md` e `CLAUDE.md` dos vizinhos), copie o arquivo para o scratchpad da sessão. Ele não tem histórico e não volta de outro jeito.
2. Antes de cada fatia de vizinho, rode `git -C <repositório> status --short`. Se houver trabalho não commitado que não seja o `sh.exe.stackdump` do `litellm`, pare e avise o Igor.
3. Cada linha citada pela spec é relida antes da edição. Se a linha mudou de número ou de texto, vale o texto: edite pelo conteúdo e anote a diferença no relato da fatia.
4. Mensagens de commit em uma linha, no formato `tipo: descrição`, sem corpo e sem linha de coautoria. Merge com `git merge --no-ff` e a mensagem `merge: <ramo>`.
5. Ao fim de cada fatia, a seção "Registro" deste plano ganha uma linha, no formato `F<n> feita: merge <hash>, <conferência>, <arquivos locais>`.

## Fatia F1: ordem do histórico

Conferir que nenhum commit da `main` da carteira tem data de autor anterior à de um dos pais. O teste `test_nenhum_commit_anterior_ao_pai` (CA8), escrito na F6, faz essa conferência.

## Fatia F2: `litellm`

Ramo: `git switch -c docs/ajustes-da-revisao`. Os ajustes são os da seção "Ajustes no `litellm`" da spec, com estes textos:

1. `README.md`, linhas 9, 19 e 115: o Postgres fica na rede `default` e também na `agentes-net`, com o apelido `postgres-agentes`, sem porta publicada, e só o papel `carteira_memoria` entra nele de fora, no banco `agentes`. A linha 3 perde a menção aos notebooks. A linha 56 ganha o volume `./servidores.yaml:/app/servidores.yaml:ro` no serviço `litellm` do compose. A linha 125 cita também o `pipeline-b3-mcp`, o destino da carteira. A linha 130 diz que o alias `embedding` foi conferido no estudo de memória e é usado pela carteira com 1536 dimensões. A estrutura (linhas 28 a 39 e 50) lista `guardrails.yaml`, `servidores.yaml`, `bootstrap/` e o `Makefile`.
2. `docker-compose.yml`, linha 37: `# default: fala com o postgres e o redis. O postgres também está na agentes-net, para a memória da carteira.` Linha 64: `# Sem ports: o banco não abre porta no host. Para um cliente SQL, descomente:`.
3. `guardrails.yaml`, linhas 1 e 2: `# Guardrails do gateway, incluídos no config.yaml. Guardrail por chave exige LiteLLM Enterprise, então` e `# quem quer o juiz o pede no corpo da chamada (campo guardrails), como a carteira faz.` A linha 4 deixa de dizer "só na chave da carteira" e passa a "pedido pela carteira em cada chamada de modelo dela".
4. `litellm/docs/decisoes.md`: um parágrafo novo, no fim da seção que fala da flag (perto da linha 45), na primeira pessoa como o resto do diário: a carteira e o clone não têm a flag que desliga o gateway, o gateway é o único caminho deles, e só o pipeline original chama o provedor direto. A seção "O que ainda não resolvi" é reescrita com cinco itens: o MCP sem autenticação, o servidor do RAG, o papel por projeto no Postgres, a migração para o `servidores.yaml` (texto atual da linha 100) e o juiz que só registra (linha 101). O fallback para o `claude-sonnet` vira uma frase: configurado e desligado por escolha, sem `ANTHROPIC_API_KEY`.
5. `bootstrap/inventario.md`: linha 41, o juiz mora em `guardrails.yaml` e é pedido no corpo da chamada pela carteira. Linhas 67, 75 e 76, a ligação à chave sai e entra a observação da licença Enterprise. Linhas 19, 26 e 27, o `servidores.yaml` e o `pipeline-b3` deixam de ser decisão aberta da G5: os dois estão no `servidores.yaml`. Linhas 55 a 57, as lacunas resolvidas saem, e as variáveis opcionais de LangSmith e de sanitização dos `.env.example` dos dois clientes entram.
6. `AGENTS.md` (local), linha 18: `- O pipeline original funciona sem o gateway (LITELLM_ENABLED=false). A carteira e o pipeline-b3-mcp não têm essa flag: o gateway é o único caminho deles.` As linhas 7, 41 a 45 e 56 perdem os notebooks. A estrutura (linhas 47 a 59 e 68) ganha `guardrails.yaml`, `servidores.yaml`, `bootstrap/` e o `Makefile`. Linha 75: `- No gateway em uso, MCP e A2A ainda vêm do cadastro da interface (Postgres). O servidores.yaml descreve os dois em arquivo e entra no include depois da migração.`
7. `rm sh.exe.stackdump`.
8. `git add` dos arquivos rastreados, commit `docs: rede do postgres, juiz pedido na chamada e pendências do diário atualizadas`, merge `merge: docs/ajustes-da-revisao`.
9. Apagar os sete ramos mergeados com `git branch -d chore/comentarios-sem-referencia chore/logs-detalhe-da-chamada chore/makefile docs/decisoes-a2a docs/readme-desenho-a2a feat/a2a-host-permitido feat/a2a-host-pipeline-mcp`. O `backup/antes-da-reescrita` fica.
10. Conferir: `docker compose config -q` sem saída, e `grep -n "fora da \`agentes-net\`\|notebooks" README.md` sem resultado.

## Fatia F3: `mcp-server-b3-finance`

Ramo: `git switch -c docs/ajustes-da-revisao`.

1. `AGENTS.md` (local), linha 11: `docker-compose.yml (streamable-http na porta 8000, na agentes-net com o apelido mcp-b3)`. Linha 220: a linha sai. Linha 225: `- Pipeline original passar a consumir este servidor. O pipeline-b3-mcp e a carteira já consomem pelo gateway; o original ainda calcula risco e Piotroski localmente.`
2. Linha 241: se o Docker estiver ligado, rodar `docker image ls mcp-server-b3` e `docker ps --filter name=mcp-server-b3-finance`. Com a imagem e o container de pé, a linha sai. Com o Docker desligado, a linha fica e o Registro anota a pendência.
3. `README.md`, linha 227: `- Autenticação no transporte HTTP (hoje ele só deve ficar no localhost ou atrás de um proxy, como o LiteLLM) e o pipeline original consumindo este servidor (o pipeline-b3-mcp e a carteira já consomem pelo gateway).`
4. A legenda da linha 114 do README fica para a etapa das imagens.
5. Conferir: `uv run --frozen pytest -q` com 318 passando. Commit `docs: roteiro separa quem já consome o servidor do pipeline original`, merge `merge: docs/ajustes-da-revisao`.

## Fatia F4: `pipeline-inteligencia-financeira-b3-mcp`

Ramo: `git switch -c docs/ajustes-da-revisao`.

1. Rodar `uv run --frozen pytest -q` e guardar a contagem que passa (esperado: 440).
2. `README.md`, linha 7: a frase da prova contra o gateway fica com "Estado em 19/11/2026", e a contagem vira uma frase própria: `Na última contagem, a suíte unitária tem <contagem> testes, mais 7 evals.` Linha 110: a contagem. Linha 177: `get_company_profile` e `search_web` estão na `main` do MCP desde o merge `68bf314`. Linha 178 sai, porque a chave do bootstrap já tem o `gemini-pro` (linha 49).
3. `AGENTS.md` (local), linha 9: a contagem nova e a chave com `gemini-flash` e `gemini-pro`, com a data da conferência.
4. Commit `docs: contagem de testes e chave virtual com gemini-pro no README`, merge `merge: docs/ajustes-da-revisao`.

## Fatia F5: `pipeline-inteligencia-financeira-b3`

Ramo: `git switch -c docs/ajustes-da-revisao`.

1. Em `pipeline-inteligencia-financeira-b3/tests/shared/test_utils.py`, acrescentar os casos do commit `d0ad69a` do clone: `("Como está a B3SA3?", "B3SA3")` em `test_extrair_ticker`, `("b3sa3", "B3SA3")` e `("3SAB3", None)` em `test_validar_ticker`, e `("Compare B3SA3 e VALE3", ["B3SA3", "VALE3"])` em `test_extrair_tickers`.
2. `uv run --frozen pytest -q tests/shared/test_utils.py` falha nos três casos com B3SA3.
3. Em `fluxo_financeiro/shared/utils.py`, a mesma troca do `d0ad69a`: `_CODIGO_B3 = r"[A-Z][A-Z0-9]{3}[0-9]{1,2}"`, usado no `_PADRAO_TICKER_B3` (linha 21) e no `re.fullmatch` da linha 55, com o comentário do clone.
4. `uv run --frozen pytest -q` passa inteiro. Commit `fix: ticker com dígito no meio do código, como B3SA3`.
5. `grep -rn "4 letras" README.md fluxo_financeiro` e corrigir o que descrever o formato antigo. `README.md`, linha 160: a contagem que o passo 4 mostrou. Commit `docs: contagem de testes e formato do ticker no README`.
6. `CLAUDE.md` (local): ler o aviso de `snake_case` e então ajustar as linhas 270 (`feat/busca-tavily`: conferir com `git branch --merged main` antes de escrever se entrou ou não), 289 e 290 (MCP e A2A deixam o roteiro futuro, com o merge `030a61c` do agente A2A) e 318 e 319 (ficam com o que o aviso de `snake_case` disser).
7. Merge `merge: docs/ajustes-da-revisao`.

## Fatia F6: documentação da carteira

Ramo: `git switch -c docs/ajustes-da-revisao`. O teste vem antes do texto.

1. Criar o arquivo test_ajustes_da_revisao.py em `tests/harness/`, com estes testes, cada um com o comentário `# cobre: 2026-12-11-ajustes-da-revisao CA<n>`:
   - `test_agents_md_descreve_o_codigo_de_hoje` (CA1): o `AGENTS.md` contém `` `get_cdi_history` e `get_fundamental_data` ``, `comandos analisar, diagnosticar e conversar` e `serviços carteira e painel`, e não contém `decisão final na fase 5`.
   - `test_lint_cobre_o_painel` (CA2): em `AGENTS.md`, `README.md`, `.githooks/pre-commit` e `.githooks/pre-merge-commit`, toda linha com `ruff check` contém `dashboard`, e cada arquivo tem pelo menos uma.
   - `test_readme_descreve_o_codigo_de_hoje` (CA3): sem `O fluxo previsto`; a seção `## Como rodar` contém `conversar` e `up -d --build painel`; a seção `## Projetos vizinhos` contém `get_cdi_history` e `get_fundamental_data`.
   - `test_plano_das_fases_fecha_o_que_estava_aberto` (CA4): o plano das fases contém `get_fundamental_data`, e a seção `## Em aberto` contém os caminhos das três decisões do passo 6.
   - `test_decisao_das_tools_de_memoria` (CA5): o arquivo da decisão existe e a linha `Status:` começa com `vigente`.
   - `test_nenhum_commit_anterior_ao_pai` (CA8): `git log --format=%H %at %P main` pelo `subprocess`, com `cwd=raiz`; para cada commit e cada pai, a data do commit é maior ou igual à do pai.
2. `uv run pytest -q tests/harness/test_ajustes_da_revisao.py`: CA1 a CA5 falham, e CA8 passa (a F1 já rodou).
3. `AGENTS.md`:
   - Linha 9, depois da primeira frase: `Depois delas vieram o detector ampliado (docs/specs/2026-12-10-detector-ampliado.md), o painel em Streamlit (docs/specs/2026-12-10-painel-da-carteira.md) e o juiz de recomendação do gateway, pedido no corpo de cada chamada de modelo (docs/specs/2026-12-10-guardrail-no-gateway.md).`, com os caminhos entre crases.
   - Linha 21: `cotação, setor e um ano de fechamentos das posições, do IBOV e do CDI diário, e os múltiplos que as teses acompanham, com a chave virtual liberando só get_stock_quote, get_company_profile, get_historical_prices, get_cdi_history e get_fundamental_data`, com cada tool entre crases.
   - Linha 43, a frase `O Igor prefere acrescentá-la ao MCP B3 e manter um servidor MCP só, com a decisão final na fase 5 (ver o plano).` passa a `O Igor prefere acrescentá-la ao MCP B3 e manter um servidor MCP só. A memória não tem tools: o código lê e grava o store direto (docs/decisoes/2026-12-11-sem-tools-de-memoria-no-mcp.md).`, com o caminho entre crases.
   - Linhas 55 e 131: `uv run ruff check src tests scripts dashboard`.
   - Linha 81: `# metadados, dependências de execução e grupo dev`. Linha 86: `# LITELLM_BASE_URL, LITELLM_API_KEY, LangSmith (opcional) e CARTEIRA_MEMORIA_URL`. Linha 88: `# serviços carteira e painel na agentes-net, apelido carteira-b3`. Linha 91: `# comandos analisar, diagnosticar e conversar`.
4. `README.md`: linha 5, `O fluxo previsto recebe` passa a `O fluxo recebe`. Linha 42: `uv run ruff check src tests scripts dashboard`. No parágrafo do Docker em "Como rodar", acrescentar: `O painel sobe com docker compose up -d --build painel, em http://localhost:8502, e a conversa sobre o último diagnóstico roda com docker compose run --rm -T carteira python -m fluxo_carteira conversar carteiras/exemplo.yaml < perguntas.txt, uma pergunta por linha.`, com os comandos entre crases. Em "Projetos vizinhos", o MCP passa a: `o servidor MCP com cotação, histórico de preços (com o IBOV), perfil da empresa (incluindo o setor), o CDI diário (get_cdi_history) e os múltiplos que as teses acompanham (get_fundamental_data).`, com as tools entre crases.
5. `.githooks/pre-commit` e `.githooks/pre-merge-commit`: `uv run ruff check src tests scripts dashboard`.
6. Criar 2026-12-11-sem-tools-de-memoria-no-mcp.md em `docs/decisoes/`, pelo modelo, com `Status: vigente`, `Data: 2026-12-11` e `Decidido por: Igor`, e sem a seção de tentativas, que não houve. Decisão: a memória da carteira não tem tools, nem no MCP B3 nem locais; o código lê e grava o store do LangGraph no Postgres do gateway. Motivo: `src/fluxo_carteira/memoria.py` abre o `PostgresStore`; `src/fluxo_carteira/conversa.py` registra as teses com o `create_memory_manager` do LangMem, que roda como função e não dá tool ao modelo; o recálculo do "e se eu tirar" é código (`src/fluxo_carteira/simulacao.py`). Alternativas descartadas: tools de memória no MCP B3, que exigiriam Postgres, usuário próprio e autenticação no HTTP de um servidor que hoje só lê dados públicos (plano das fases, linhas 203 a 206); um segundo servidor MCP só para estado e dado pessoal; e as tools prontas do LangMem, que seriam tool local, contra a regra do `AGENTS.md`. Quando reabrir: o modelo da conversa precisar decidir sozinho quando ler ou gravar memória.
7. `docs/planos/2026-11-16-fases-da-carteira.md`:
   - Linha 3: `Status: em andamento (aval do Igor em 2026-12-08; fases 1 e 2 feitas em 2026-12-08, fase 3 em 2026-12-09, fases 4 e 5 e o painel da fase 6 em 2026-12-10)`.
   - Linha 11, ao fim: `Desde 2026-12-10 a chave tem também get_cdi_history e get_fundamental_data.` Linha 15, ao fim: `Desde 2026-12-10 são 12, com get_cdi_history.` Linha 17, ao fim: `Desde 2026-12-10 ele também está na agentes-net, com o apelido postgres-agentes.` Linha 27, a coluna de estado: `servidor cadastrado com as 11 tools, a chave enxerga 3 (o servidor tem 12 e a chave enxerga 5 desde 2026-12-10)`. Tools e apelidos entre crases.
   - Linha 194, ao fim: `Desde a memória, get_fundamental_data traz os indicadores das teses.`
   - "Em aberto": o item 1 termina com `Resolvido em 2026-12-10: docs/decisoes/2026-12-10-memoria-langgraph-e-langmem.md.`; o item 2 com `Resolvido em 2026-12-11: docs/decisoes/2026-12-11-sem-tools-de-memoria-no-mcp.md.`; o item 3 com `Confirmado com o cache frio em 2026-12-09: docs/decisoes/2026-12-09-janela-4-e-timeout-180.md.` Caminhos entre crases.
8. Na spec, CA1 a CA5 e CA8 perdem o `Pendente.`
9. `uv run pytest -q` e `uv run ruff check src tests scripts dashboard` passam. Skill `humanizer` em modo arquivo na decisão nova. Commit `docs: agents, readme e plano das fases alinhados ao código e decisão das tools de memória`, merge `merge: docs/ajustes-da-revisao`.

## Fatia F7: memória da carteira

Ramo: `git switch -c docs/memoria-da-revisao`.

1. Releituras da regra 3 da spec, nos HEADs depois da F2 a F5: `mcp-server-b3-finance/src/mcp_server_b3/clients/brapi_client.py` (setor e subsetor), `litellm/config.yaml` (fallback, cache e `user_url_allowed_hosts`), `pipeline-inteligencia-financeira-b3-mcp/fluxo_financeiro/mcp_b3/cliente.py` (uma sessão por chamada) e `pipeline-inteligencia-financeira-b3-mcp/servidor_a2a/executor.py` (cancelamento). Repetir o `git ls-remote` dos três remotos.
2. Montar o diff de `docs/memoria/` com os textos da seção "Memória da carteira" da spec, trocando `<data>` e `<HEAD do ...>` pelos valores do passo 1. A entrada do pipeline original é a do conserto, com o merge da F5. Um fato que a releitura não confirmar fica fora, e o diff diz por quê.
3. Mostrar o diff ao Igor (skill `curar-memoria`, passo 5) e só gravar depois do aval.
4. Acrescentar no test_ajustes_da_revisao.py o `test_memoria_sem_o_que_a_revisao_achou` (CA6): `estado.md` sem `Conferido em 2026-12-09`; `vizinhos.md` sem `mesmo commit` nem `último 8ea709c`; a linha do verbete Perfil de `glossario.md` com `horizonte_anos`.
5. Na spec, CA6 perde o `Pendente.` `uv run pytest -q` passa. Commit `docs: memória alinhada à revisão de 2026-12-10`, merge `merge: docs/memoria-da-revisao`.

## Fatia F8: fechamento

Ramo: `git switch -c docs/fecha-ajustes-da-revisao`.

1. Acrescentar o `test_rascunhos_da_revisao_removidos` (CA7): nenhum arquivo de `docs/specs/` com o nome `2026-12-10-achados-*.md` nem `2026-12-10-revisao-memorias-e-incongruencias.md`. E o `test_fatias_dos_vizinhos_registradas` (CA9): a seção "Registro" deste plano contém `F2 feita: merge`, `F3 feita: merge`, `F4 feita: merge` e `F5 feita: merge`.
2. Conferir que os quatro rascunhos de 2026-12-10 continuam fora de `docs/specs/`. Eles saíram do disco em 2026-12-11, fora desta sessão, e nunca entraram no git.
3. Na spec, CA7 e CA9 perdem o `Pendente.`, e o status passa a `implementada (2026-12-11, sem as imagens)`. Este plano passa a `implementado (2026-12-11, sem as imagens)`.
4. `uv run pytest -q` passa. Commit `docs: fecha os ajustes da revisão de 2026-12-10`, merge `merge: docs/fecha-ajustes-da-revisao`.
5. Relato ao Igor: o que mudou em cada repositório, os hashes novos, as pendências (linha 241 do MCP se o Docker seguir desligado, a etapa das imagens).

## Registro

- F1 feita: nenhum commit da `main` da carteira ficou com data anterior à de um pai, e o teste de CA8 confere isso.
- F2 feita: merge `b879b8a` no `litellm` (commit `24ade8d`), `docker compose config -q` sem saída. `AGENTS.md` local ajustado sem commit. `sh.exe.stackdump` removido, e os sete ramos mergeados apagados com `git branch -d`.
- F3 feita: merge `e0f3eeb` no MCP (commit `53ebc64`), 318 testes passando. `AGENTS.md` local ajustado sem commit, com a linha 241 mantida: o Docker estava desligado em 2026-12-11. Com o Docker ligado, ainda em 2026-12-11, a imagem `mcp-server-b3` (criada em 2026-12-09, com as 12 tools) e o container `healthy` confirmaram que ela foi buildada, e a linha passou a dizer isso.
- F4 feita: merge `818b455` no clone (commit `0ec86a5`), 440 testes passando mais 7 evals fora da suíte. `AGENTS.md` local ajustado sem commit.
- F5 feita: merge `75e47c7` no pipeline original (`9b34752` com o conserto e `be06808` com o README), 433 testes passando. O teste falhou antes do conserto nos três casos da B3SA3. `CLAUDE.md` local ajustado sem commit.
- F6 feita: merge `ea79fee` na carteira (commit `10d1cf3`), 414 testes passando e `uv run ruff check src tests scripts dashboard` limpo. Os testes de CA1 a CA5 falharam antes do texto, e o de CA8 já passava depois da F1.
- F7 feita: memória gravada com o diff aprovado pelo Igor em 2026-12-11, depois de reler os fatos no `e0f3eeb`, no `b879b8a` e no `818b455`. O teste de CA6 falhou contra a memória antiga e passou com a nova. Fora da spec, a linha 16 de `vizinhos.md` também perdeu o "mesmo commit", e a citação do diário do `litellm` na linha 20 ganhou o prefixo `litellm/`, que o teste de caminhos exige.
- F8 feita: os quatro rascunhos de 2026-12-10 já tinham saído do disco fora desta sessão, então os testes de CA7 e CA9 passaram na primeira execução, sem fase vermelha. A spec e este plano passaram a implementados, com a etapa das imagens pendente (CA10).
- Imagens, primeira parte (2026-12-11): os quatro desenhos saíram do desenho do ecossistema no Excalidraw, depois de editados os rótulos que a spec lista, recortados por região e exportados em escala 2 com o filtro do tema escuro do Excalidraw. `litellm/docs/img/litellm-arquitetura.png` entrou no merge `bfb1368` do `litellm` (commit `6c89725`), com 12 tools, as chaves virtuais pelo bootstrap, o `guardrails.yaml`, o juiz e o Postgres na `agentes-net`. `mcp-server-b3-finance/docs/imagens/arquitetura-mcp.png` entrou no merge `2d701f0` (commit `63c99c3`), com as 12 tools em três grupos e só o cache na faixa do que falta. `pipeline-inteligencia-financeira-b3-mcp/docs/img/arquitetura.png` entrou no merge `438be44` (commit `4f61e51`), com 12 tools e o `gemini-pro` já na chave. `docs/imagens/mapa-carteira.png` foi trocado junto com esta linha, com 1536 dimensões e a etiqueta "ainda sem repositório no GitHub". Continuam pendentes as capturas `litellm/docs/img/litellm-ui-agents.png` e `mcp-server-b3-finance/docs/imagens/litellm-mcp-tools.png`, com a legenda da linha 114 do README do MCP, porque a UI do gateway pede login e a master key fica com o Igor.
- Imagens, segunda parte (2026-12-11): com o login feito pelo Igor, as duas capturas saíram da UI do gateway no ar, na resolução da tela. `litellm/docs/img/litellm-ui-agents.png` entrou no merge `91143e8` do `litellm` (commit `ccb8b62`), com o `pipeline-b3-mcp` em `Active` e o `pipeline-b3` em `Needs Setup`, e a legenda e o parágrafo do README passaram a descrever os dois. `mcp-server-b3-finance/docs/imagens/litellm-mcp-tools.png` entrou no merge `343dd93` do MCP (commit `aef2035`), com "Available Tools 12", e a legenda da linha 114 do README deixou de falar em 9 tools. Nenhuma imagem desta spec ficou pendente. Os GIFs do painel e do trace, de `16a80a6`, já mostram o painel de hoje e não foram refeitos.
