# Plano: fases da carteira

Status: em andamento (aval do Igor em 2026-12-08; fases 1 e 2 feitas em 2026-12-08, fase 3 em 2026-12-09, fases 4 e 5 e o painel da fase 6 em 2026-12-10)
Data: 2026-11-16 (revisto em 2026-11-19 e 2026-12-07)
Spec de origem: `docs/specs/2026-11-16-carteira-diagnostico.md`

Este plano é o mapa das fases. Cada fase ganha o próprio plano detalhado, com tarefas e testes, quando chegar a vez dela. As decisões que moldam o plano estão na spec e em `docs/decisoes/`.

## O que já existe

- O gateway responde em `http://localhost:4000` e, dentro da `agentes-net`, em `http://litellm:4000`. Ele tem os aliases `gemini-flash`, `gemini-pro`, `claude-sonnet` e `embedding`, o agente `pipeline-b3-mcp` e o servidor MCP B3 cadastrados. A chave virtual da carteira (`carteira_b3`) existe desde 2026-12-08, com os quatro aliases, o agente `pipeline-b3-mcp` e as tools `get_stock_quote`, `get_historical_prices` e `get_company_profile`. Desde 2026-12-10 a chave tem também `get_cdi_history` e `get_fundamental_data`.
- O `pipeline-b3-mcp` expõe a skill `analisar_acao`: um ticker por mensagem, artefato `relatorio` com markdown e JSON. Em 19/11, uma análise da VALE3 pelo A2A levou 22 s e fez 9 chamadas de LLM, 14 de tool e 13 `list_tools`.
- Pelo A2A, a sessão de custo do pipeline é o `x-litellm-trace-id` que o gateway manda, então a chamada A2A e todas as chamadas internas da análise caem no mesmo grupo de custo. Cada chamada leva também `x-litellm-tags` (o agente) e `x-litellm-spend-logs-metadata` (`ticker`, `loop`, `tentativa`). O padrão está em `fluxo_financeiro/shared/rastreio.py`, `shared/llm.py` e `shared/custo.py` daquele repositório.
- O JSON do relatório (`RelatorioFinal`) tem `resumo`, `indicadores` (lista de textos no formato `Nome: valor`), `contexto`, `riscos`, `limitacoes` e `diagnostico`. Não traz preço, setor nem métrica de risco como campo estruturado.
- O MCP B3 tem 11 tools na `main`, entre elas `get_stock_quote`, `get_historical_prices` e `get_company_profile` (`setor`, `subsetor`, pares e sugestão de ticker). Os campos vêm da Brapi, e o que cada ticker devolve ainda não foi conferido para os 12 da carteira de exemplo (ver a fase 2). Desde 2026-12-10 são 12, com `get_cdi_history`.
- O cliente MCP do `pipeline-b3-mcp` abre uma sessão por chamada de tool, e o `call_tool` do SDK faz um `list_tools` por sessão. Isso explica a quantidade de `list_tools` de cada análise, e o gateway não é a causa.
- O Postgres do gateway já nasce com o banco `agentes` e a extensão `vector`. Ele fica só na rede privada daquele compose, sem porta publicada. Desde 2026-12-10 ele também está na `agentes-net`, com o apelido `postgres-agentes`.
- Neste repositório: `pyproject.toml` com o grupo dev, o pacote `fluxo_carteira`, um `Dockerfile`, um `docker-compose.yml` na `agentes-net` com o apelido `carteira-b3` e um `.env.example`. O container hoje roda `python -m fluxo_carteira`, que só confere se o gateway responde em `/health/liveliness`. Havia o setup sem commit quando este plano foi escrito; hoje a `main` tem o histórico das fases.

## Por onde cada coisa passa

| O que a carteira precisa | Caminho | Estado |
| :--- | :--- | :--- |
| Texto de LLM | gateway, `/v1/chat/completions`, alias `gemini-flash`, `gemini-pro` ou `claude-sonnet` | alias existe, chave virtual criada |
| Embeddings da memória longa | gateway, alias `embedding` | alias existe |
| Análise de uma ação | gateway, A2A em `/a2a/pipeline-b3-mcp` | agente cadastrado e validado, chave virtual criada |
| Cotação, histórico e setor das posições | gateway, MCP em `/mcp/`, tools `b3_finance-*` | servidor cadastrado com as 11 tools, a chave enxerga 3 (o servidor tem 12 e a chave enxerga 5 desde 2026-12-10) |
| Tools da própria carteira | o mesmo MCP B3, pelo gateway | não existem, ver a seção abaixo |

## Fases

### Fase 0: dois experimentos no gateway

Sem código na carteira, com curl, um script curto e o agente que já existe. O resultado muda a configuração do gateway e a fase 3, então vem antes.

- Limite de requisições. O mapa de modelos do LiteLLM registra `rpm: 15` para o `gemini-3.5-flash-lite`, mas a análise de 19/11 fez cerca de 24 chamadas por minuto sem nenhum retry (`attempted_retries: 0`). O teste roda 3 análises ao mesmo tempo pelo A2A e procura 429, retries e fallbacks nas linhas do spend log. Vale conferir também o limite da chave no Google AI Studio.
- Trace do LangSmith através do gateway. Um script abre um run com `@traceable`, chama `/a2a/pipeline-b3-mcp` com o header `langsmith-trace` desse run e confere no LangSmith se a execução do pipeline aparece como filha. O servidor do pipeline já lê `langsmith-trace` e `baggage`. Falta saber se o gateway repassa esses headers. Se não repassar, o vínculo fica só pelo `x-litellm-trace-id`, que já funciona para o custo. Respondido em 2026-12-09: com o nome normal, não repassa; com o prefixo `x-a2a-pipeline-b3-mcp-`, repassa (`docs/decisoes/2026-12-09-trace-da-carteira-no-langsmith.md`).

Decisão que sai daqui, de configuração do Igor no gateway: hoje o fallback de `gemini-flash` vai para o `claude-sonnet`, e um pico de 429 mandaria o excedente para o modelo mais caro sem erro visível. As opções são trocar o destino por um modelo barato (outro Gemini leve ou o Haiku) ou pôr dois deployments sob o mesmo alias, cada um com o seu `rpm`, para o gateway repartir as chamadas antes do 429.

- Tempo por análise sob carga. As 3 análises simultâneas também medem a duração de cada uma no spend log do gateway e no LangSmith, para validar o timeout inicial de 120 segundos por ativo (`docs/decisoes/2026-12-07-timeout-por-ativo-inicial.md`). Se os dados mostrarem que não basta, ou que sobra muito, o valor muda.

Pronto quando os resultados estiverem anotados neste plano.

### Fase 1: a carteira fala com o gateway

- Chave virtual da carteira no gateway, com acesso aos aliases de modelo, ao agente `pipeline-b3-mcp` e às tools de leitura do MCP B3. É cadastro do Igor na UI.
- Cliente de LLM compatível com OpenAI, copiado de `shared/llm.py` do `pipeline-b3-mcp`: aponta para `LITELLM_BASE_URL`, usa `max_retries=0` e manda sessão, tag e metadata por hook do httpx.
- Rastreio copiado de `shared/rastreio.py`, com a sessão da execução da carteira e o id da carteira na metadata.
- Cliente MCP pelo gateway, adaptado de `mcp_b3/cliente.py`, com o prefixo `b3_finance-` e os avisos de fonte parcial preservados. Não copiar o desenho de uma sessão por chamada: a carteira lê cotação e perfil de 12 a 15 ativos, e reaproveitar uma sessão por execução evita um `list_tools` a cada chamada.
- Cliente A2A com o `a2a-sdk` na versão do servidor, apontado para `LITELLM_BASE_URL/a2a/pipeline-b3-mcp`. Ele manda um ticker, acompanha a tarefa e devolve o markdown e, se vier, o JSON. Recusa do agente, falha e timeout viram resultado tipado. Ele propaga o trace conforme o resultado da fase 0. Confere também se o cancelamento do A2A chega ao agente pelo gateway, porque estourar o timeout no cliente pode não parar o trabalho nem o gasto.
- Um script grava o `setor` e o `subsetor` dos 12 tickers da carteira de exemplo num fixture, e um teste de contrato confere que nenhum vem vazio (`docs/decisoes/2026-12-07-peso-por-setor-usa-setor.md`).

Pronto quando os testes cobrem sucesso, recusa, falha e timeout com um servidor falso no loopback, e `docker compose run --rm carteira` analisa `VALE3` pelo gateway, com o gasto agrupado pela sessão da carteira no gateway.

Feito em 2026-12-08, com `python -m fluxo_carteira analisar VALE3` (`src/fluxo_carteira/cli.py`): a imagem foi buildada pela primeira vez e a análise saiu pelo gateway, de dentro da `agentes-net`, com código de saída 0. O gateway registrou 37 linhas na sessão da carteira (10 chamadas de LLM, 13 de `list_tools`, 13 de tools do MCP e 1 envio A2A), num total de US$ 0,0143. O `x-litellm-session-id` da carteira chega às chamadas internas do agente, então o custo de cada análise se agrupa pela sessão. Mas essas chamadas são cobradas na chave do pipeline (`pipeline_inteligencia_b3`), e só o envio da mensagem cai na `carteira_b3`: o limite de US$ 2,00 da chave da carteira não limita o gasto das análises. Os 13 `list_tools` são o `list_tools` por chamada de tool do cliente MCP do pipeline, já conhecido.

#### Fase 1, fatia 2: cliente MCP

Escrita no nível do `implementador`. Feita pelo agente principal, por ora.

Arquivos: `src/fluxo_carteira/mcp_b3.py`, `tests/test_mcp_b3.py` e `tests/servidor_mcp_falso.py` (servidor FastMCP no loopback, em thread, que guarda os cabeçalhos e os ids de sessão que viu). Dependência: `mcp>=1.30,<2`. Código a adaptar: `fluxo_financeiro/mcp_b3/cliente.py` do `pipeline-b3-mcp`, sem a ponte síncrona.

Interface: `ErroMCP(Exception)` com `mensagem`, `retryable`, `ticker_nao_encontrado` e `ferramenta`. `RespostaMCP(dados, avisos)`, com `avisos` como lista de frases. `ClienteMCP(url, chave, prefixo, timeout_s)` com `async with cliente.sessao() as sessao` e `await sessao.chamar("get_stock_quote", {"ticker": "VALE3"})`. `cliente_do_ambiente()` lê `LITELLM_BASE_URL` (mais `/mcp/`), `LITELLM_API_KEY` e `CARTEIRA_MCP_TIMEOUT_S` (padrão 30), com o prefixo `b3_finance-`.

Regras, cada uma com um teste:
1. Uma sessão por `async with`: `initialize` uma vez, e várias chamadas reaproveitam. O servidor falso vê um só id de sessão para três chamadas.
2. A chave vai em `Authorization: Bearer` e, sem chave, o cabeçalho não existe. Os cabeçalhos de `cabecalhos_de_rastreio()` são lidos ao abrir a sessão.
3. A resposta usa `structuredContent`. Texto único vira JSON ou fica como texto, vários textos viram lista, e `{"result": [...]}` é desembrulhado.
4. O envelope `{"dados": ..., "avisos": [...]}` (o de `get_company_profile`, conferido no commit `68bf314` do MCP B3) devolve `dados` limpo e cada aviso como "Fonte parcial: <fonte> (<causa>[, <detalhe>])."
5. Resultado com `isError` e erro JSON-RPC viram `ErroMCP`. A frase perde o prefixo "Error executing tool ...: ", `retryable` vale verdadeiro quando o texto traz "Vale tentar de novo" e `ticker_nao_encontrado` quando traz "não encontrado" e "icker".
6. Estourar `timeout_s` numa chamada levanta `TimeoutError`.
7. Conexão recusada sobe como o erro do `httpx`, e não como `ExceptionGroup` do anyio.

#### Fase 1, fatia 3: cliente A2A

Escrita no nível do `implementador`. Feita pelo agente principal, por ora.

Arquivos: `src/fluxo_carteira/a2a_b3.py`, `tests/test_a2a_b3.py` e `tests/servidor_a2a_falso.py` (servidor com o próprio `a2a-sdk` no loopback, que responde conforme o texto recebido e guarda os cabeçalhos). Dependência: `a2a-sdk==1.3.0`, a versão do servidor. Uma função nova em `src/fluxo_carteira/rastreio.py`: `cabecalhos_langsmith()`.

Conferido em 2026-12-08, pelo gateway real e sem gasto (a recusa de dois tickers não chama modelo): o agente responde por `POST /a2a/pipeline-b3-mcp` em JSON-RPC do protocolo 1.0, e dois tickers voltam como tarefa em `TASK_STATE_REJECTED` com a frase "Envie um ticker por mensagem: encontrei VALE3, PETR4." O cartão do gateway traz `url` com `localhost:4000`, então o cliente não lê o cartão: monta um com `minimal_agent_card` apontado para `LITELLM_BASE_URL/a2a/<agente>`, para funcionar dentro e fora do Docker. O agente do vizinho não suporta cancelamento (`cancel` levanta `UnsupportedOperationError`, conferido em `servidor_a2a/executor.py`), então estourar o tempo no cliente não para o trabalho nem o gasto dele.

Interface: `ResultadoAnalise(ticker, estado, markdown, relatorio, mensagem)`, com `estado` em `concluida`, `recusada`, `falhou`, `tempo_esgotado`, `erro_de_comunicacao` e `resposta_invalida`. `ClienteA2A(url_base, agente, chave, timeout_s)` usado com `async with`, e `await cliente.analisar("VALE3") -> ResultadoAnalise`, que não levanta exceção por falha de análise. `cliente_a2a_do_ambiente()` lê `LITELLM_BASE_URL`, `LITELLM_API_KEY`, `CARTEIRA_AGENTE_A2A` (padrão `pipeline-b3-mcp`) e `CARTEIRA_TIMEOUT_ATIVO_S` (padrão 120).

Regras, cada uma com um teste:
1. Sucesso: tarefa concluída com o artefato `relatorio` devolve `markdown` (parte de texto) e `relatorio` (o campo `relatorio` da parte de dados), sem `mensagem`.
2. Sem a parte JSON (o consolidador do pipeline falhou), `concluida` com `relatorio` vazio e o markdown.
3. Recusa vira `recusada` com a frase do agente. Falha vira `falhou` com a frase. Tarefa concluída sem artefato, ou em estado que o cliente não trata, vira `resposta_invalida`.
4. Estourar `timeout_s` vira `tempo_esgotado`, sem exceção, com o tempo na mensagem.
5. Gateway fora do ar ou resposta HTTP de erro vira `erro_de_comunicacao`, com só o tipo do erro na mensagem, porque a mensagem de rede pode trazer a URL.
6. A chave vai como `Bearer` e os cabeçalhos de `cabecalhos_de_rastreio()` entram em cada requisição.
7. Dentro de uma execução do LangSmith, `langsmith-trace` e `baggage` seguem na requisição. Fora dela, não. Substituída em 2026-12-09 por `docs/decisoes/2026-12-09-trace-da-carteira-no-langsmith.md`: os dois vão com o prefixo `x-a2a-<agente>-`, porque sem ele o gateway os descarta.

#### Fase 1, fatia 4: setor dos ativos e fixture

Escrita no nível do `implementador`. Feita pelo agente principal, por ora.

Arquivos: `src/fluxo_carteira/setores.py` (busca, que o grafo da fase 3 reaproveita), `scripts/gravar_setores.py` (grava o fixture), `tests/fixtures/setores_exemplo.json` (gerado pelo script), `tests/test_setores.py` e `tests/test_setores_fixture.py`. Nenhuma dependência nova.

Conferido em 2026-12-08, no commit `68bf314` do MCP B3: `get_company_profile` devolve `{"dados": {..., "setor", "subsetor"}, "avisos": [...]}`, com `setor` e `subsetor` da B3 em português e `None` quando a Brapi não trouxe. Chamar essa tool pelo gateway não gasta chamada de LLM, mas usa a Brapi.

Interface: `SetorDoAtivo(ticker, setor, subsetor, avisos)`. `await buscar_setores(sessao, tickers) -> dict[str, SetorDoAtivo]`, em sequência numa sessão MCP só. `fixture_de(setores, gerado_em) -> dict` monta o JSON do fixture e levanta `ValueError` listando os tickers sem setor ou sem subsetor.

Regras, cada uma com um teste:
1. `buscar_setores` lê `setor` e `subsetor` de `dados`, e texto vazio vira `None`.
2. Os avisos de fonte parcial da resposta vão para `avisos` do ativo.
3. Ticker que o MCP recusa (`ErroMCP`) ou que estoura o tempo não derruba a busca: o ativo vem com `setor` `None` e um aviso com o ticker e a causa.
4. `fixture_de` recusa a busca com algum ativo sem setor ou subsetor, e o script não grava arquivo nesse caso.
5. O fixture gravado tem os 12 tickers de `carteiras/exemplo.yaml`, cada um com `setor` e `subsetor` não vazios (teste de contrato da decisão `docs/decisoes/2026-12-07-peso-por-setor-usa-setor.md`).

### Fase 2: posições e as duas primeiras regras

Modelos Pydantic para posição (ticker, quantidade, preço médio), carteira e perfil do investidor, e um leitor de `carteiras/*.yaml` com validação de ticker no formato da B3.

A carteira de exemplo (`carteiras/exemplo.yaml`, o único arquivo de carteira que o `.gitignore` deixa passar) tem 12 ações de empresas de setores diferentes, com pesos parecidos: ITUB4 (bancos), VALE3 (mineração), PETR4 (petróleo), WEGE3 (bens de capital), ABEV3 (bebidas), EGIE3 (energia elétrica), SBSP3 (saneamento), RADL3 (farmácias), VIVT3 (telecom), SUZB3 (papel e celulose), B3SA3 (bolsa) e TOTS3 (tecnologia). As ações foram escolhidas por atividade e liquidez, para servir de fixture, e o arquivo diz isso. Os setores entre parênteses acima são o que se esperava. O que o MCP devolveu em 2026-12-08 está em `tests/fixtures/setores_exemplo.json`: oito setores, com quatro pares (Energia, Serviços Financeiros, Materiais Básicos e Consumo Não Cíclico). A regra 2 agrupa pelo campo `setor`, como decidido em `docs/decisoes/2026-12-07-peso-por-setor-usa-setor.md`. PETR4 e SBSP3 também servem para testar uma restrição futura do tipo "sem estatais".

- Regra 1, peso por ativo: valor de mercado da posição (quantidade vezes `get_stock_quote`) dividido pelo valor total, comparado com o limite por ativo do perfil.
- Regra 2, peso por setor: a mesma conta agrupada pelo setor de `get_company_profile`, comparada com o limite por setor do perfil.

As duas são funções puras que recebem cotações e setores como entrada, testadas sem rede. O relatório mostra a distância até o limite declarado e não diz o que comprar ou vender. Posição sem cotação vira aviso e fica fora da soma, com `None` no peso.

Pronto quando `uv run pytest -q` cobre o leitor e as duas regras com a carteira de exemplo e com a variante concentrada, sem abrir socket.

Feito em 2026-12-08: `src/fluxo_carteira/modelos.py`, `leitor.py` e `pesos.py`, `carteiras/exemplo.yaml` e os testes `tests/test_leitor.py` e `tests/test_pesos.py`, que cobrem os critérios 1 a 4 da spec. O formato do ticker aceita letra ou dígito nas quatro primeiras posições (B3SA3 é válido). As cotações e os setores dos testes são inventados.

### Fase 3: o grafo, com a análise por ativo

Grafo LangGraph com estado tipado: posições, cotações e setores, pesos, análise de cada ação e relatório. As análises rodam numa janela deslizante de no máximo N ao mesmo tempo (`CARTEIRA_ANALISES_SIMULTANEAS`). A primeira opção é o `max_concurrency` do `config` da execução, a conferir na documentação do LangGraph antes do plano detalhado. Com análises de uns 25 s, 15 ativos levam cerca de 2 minutos com N igual a 3. Cada ativo tem timeout próprio, começando em 120 segundos (`CARTEIRA_TIMEOUT_ATIVO_S`), e um ativo que falha vira aviso com ticker e causa. O cache do gateway já atende chamadas repetidas dentro de 1 hora, então repetir a carteira logo em seguida custa menos.

O relatório desta fase mostra a tabela de posições com os pesos por ativo e por setor e, por ação, o `resumo`, os `riscos`, as `limitacoes` e o `diagnostico` do Investigator quando ele rodou, sob o rótulo `[Diagnóstico da Carteira]` e com o aviso fixo de que o texto não é recomendação. O relatório do pipeline entra no prompt dentro de `<conteudo_externo>`, porque traz trecho de notícia e de página web.

Pronto quando o grafo roda de ponta a ponta nos testes com gateway falso, e uma execução real da carteira de exemplo sai por uma CLI dentro do container, com o custo da carteira e o de cada análise agrupados no gateway.

Feito em 2026-12-09 (`docs/planos/2026-12-09-fase-3-grafo.md`), com o código escrito pelo agente `implementador` em haiku, fatia a fatia, e revisado pelo agente principal. `python -m fluxo_carteira diagnosticar carteiras/exemplo.yaml` roda o grafo e escreve o relatório, montado em código e sem LLM. A primeira execução real, dentro do container (sessão `carteira-exemplo-7636f1dd`), levou 145 segundos e custou US$ 0,1618 em 392 chamadas, todas agrupadas pela sessão da carteira no gateway, sem nenhum 429, retry ou fallback. Com 11 análises ao mesmo tempo, o pipeline levou de 96 a 165 segundos em cada uma, contra cerca de 22 sozinha, e só a VALE3 voltou antes dos 120 segundos. Daí a decisão de 4 análises por vez e 180 segundos por ativo (`docs/decisoes/2026-12-09-janela-4-e-timeout-180.md`). Uma segunda execução, minutos depois, levou 54 segundos e saiu com tudo menos a B3SA3, mas metade das chamadas veio do cache do gateway, então ela não mede a nova janela. A B3SA3 é recusada pelo próprio pipeline, cujo padrão de ticker não aceita dígito no meio do código (`docs/memoria/vizinhos.md`).

### Fase 4: análise no nível da carteira

O conteúdo desta fase sai do estudo do Igor. A concentração por ativo e por setor já entrou na fase 2. Ficam como roteiro de leitura, sem compromisso de implementar nenhum:

- índice de Herfindahl e peso das cinco maiores posições
- correlação entre os ativos e o quanto a carteira diversifica de fato
- risco da carteira: volatilidade, VaR, drawdown e beta contra o IBOV, que não são a média dos números de cada ação
- quanto cada posição contribui para o risco total
- retorno da carteira contra CDI e IBOV
- distância entre a alocação atual e uma alocação-alvo declarada pelo investidor

Uma restrição já vale para qualquer escolha: o cálculo fica em função pura testada e o LLM redige em cima do número pronto. A outra é regulatória: o bloco de alocação mostra a distância para o alvo que o investidor declarou e não diz o que comprar ou vender.

O histórico de preços para correlação e VaR vem de `get_historical_prices` do MCP B3, pelo gateway.

Feito em 2026-12-10 (`docs/specs/2026-12-09-metricas-da-carteira.md` e `docs/planos/2026-12-09-fase-4-metricas.md`), com os cinco primeiros itens do roteiro; a alocação-alvo ficou de fora. O MCP B3 ganhou o IBOV no `get_historical_prices` e a tool `get_cdi_history` (merge `643cbc1` daquele repositório), e o gateway passou a liberar a tool nova em dois lugares: na chave `carteira_b3` e na lista de tools do cadastro do servidor `b3_finance`. A execução real dentro do container (sessão `carteira-exemplo-cf7a14a3`) trouxe a seção com os 12 ativos, o IBOV e o CDI, em 246 pregões de 09/12/2025 a 08/12/2026, e nenhum aviso. Ela levou 3 minutos e 46 segundos e custou US$ 0,177 em 450 chamadas, todas com sucesso e nenhuma do cache. 51 dessas chamadas saíram da chave da carteira, e o resto caiu na chave do pipeline. O número saiu do `/spend/logs/v2` filtrado pela sessão. O `/spend/logs` com `start_date` devolve só um resumo por dia nesse LiteLLM. O `revisor-regulatorio` leu o texto duas vezes, no teste e no relatório real, e as oito sugestões de clareza dele entraram no código.

### Fase 5: memória

O Igor vai levantar frameworks antes de qualquer decisão, então esta fase não tem desenho técnico ainda. Fica o que já está assumido e um roteiro para o estudo.

O desenho original separa três camadas, com papéis diferentes:

- Curta: o contexto da conversa em andamento. Serve para o investidor perguntar sobre o diagnóstico que acabou de sair sem pagar as análises de novo. O LangGraph resolve isso com um checkpointer por `thread_id`.
- Factual: perfil de risco, horizonte, restrições, lista de acompanhamento, limites de concentração e alocação-alvo. É dado estruturado, e as restrições são checadas em código contra as posições.
- Longa: histórico de diagnósticos, teses e decisões, com busca por semelhança.

Para estudar: Mem0, Letta e LangMem (os três do desenho original), o store do próprio LangGraph e as opções de checkpointer. Perguntas que o estudo precisa responder para cada um:

- Ele funciona atrás do gateway? Os modelos de LLM e de embedding têm de sair pelos aliases, e alguns frameworks trazem o cliente do provedor embutido, sem opção de trocar a URL base.
- Onde ele guarda o estado, e aceita o Postgres do gateway num schema próprio?
- Dá para impedir que texto de fonte externa entre na memória?
- Ele cobre as três camadas ou só uma, e o que sobra para escrever à mão?

Restrições que valem seja qual for a escolha:

- Texto de notícia e de página web não entra na memória longa, para ela não carregar instrução plantada em conteúdo externo. Entram o que o investidor declarou e os números que o código calculou.
- A memória longa fica separada da coleção `cvm_docs` do RAG.
- Nada vai para o `/memory` do proxy.
- Embeddings saem pelo alias `embedding`. Se o armazenamento for pgvector, há uma conta a fazer: o `gemini-embedding-001` devolve 3072 dimensões por padrão, e o índice HNSW do pgvector aceita até 2000 no tipo `vector`. Confiro os dois números na documentação antes de criar a tabela.
- Se a escolha pedir banco, as mudanças no repositório do gateway (serviço na `agentes-net`, usuário só do banco `agentes`, schema) são do Igor.

O estudo terminou em 2026-12-10 (`docs/specs/2026-12-08-estudo-de-memoria.md` e `estudos/memoria/resultados.md`), com US$ 0,0123 de gasto. A decisão (`docs/decisoes/2026-12-10-memoria-langgraph-e-langmem.md`) é o checkpointer do LangGraph na camada curta, o store do LangGraph na factual, gravado só pelo código, e o mesmo store com índice de embedding e o LangMem na longa. Mem0 e Letta ficaram de fora. O alvo de aceite desta fase vai para uma spec da memória do produto, que é o próximo passo, junto do segundo ciclo com o pgvector e o teste de isolamento.

Entrega 1 feita em 2026-12-10 (`docs/planos/2026-12-10-memoria-do-diagnostico.md`): o Postgres do gateway entrou na `agentes-net`, com um papel e um schema só da carteira, e o diagnóstico passou a ler e gravar o perfil, o último diagnóstico e as teses no store do LangGraph. Duas execuções reais seguidas dentro do container (sessões `carteira-exemplo-da95f071` e `carteira-exemplo-126105bf`, US$ 0,298 somadas) trouxeram, na segunda, a comparação com a primeira, a restrição "sem estatais" com a PETR4 e a tese da EGIE3 com o dividend yield antes e agora. No Postgres real, a busca de teses do investidor não devolveu o mesmo texto gravado em `cvm_docs` nem no espaço de outro investidor. A entrega 2 é a conversa, com o checkpointer e o LangMem.

Entrega 2 feita em 2026-12-10 (`docs/planos/2026-12-10-conversa-da-carteira.md`): o comando `conversar` recalcula a carteira sem ativos em código, a partir do último diagnóstico, guarda a conversa no checkpointer do Postgres e, no fim, extrai as teses ditas com o LangMem. A execução real retomou a mesma thread num processo novo (sessão `conversa-exemplo-cd2584ca`), e nenhuma tabela da memória guardou a frase plantada na notícia. Com isso, as três camadas rodam no Postgres do gateway.

### Fase 6: evals e outras entradas

Fixtures de carteiras gravadas e métricas com LLM-juiz, como no pipeline: fidelidade do relatório aos números calculados e ausência de linguagem de recomendação. Formato de cada caso do eval: a carteira de entrada, o resultado esperado (pesos, avisos e grupos), os avisos obrigatórios, os avisos proibidos (por exemplo, qualquer construção de recomendação) e, quando o texto tiver nível de confiança, a faixa aceitável. O relatório do eval conta quantas vezes o código corrigiu a saída do modelo (peso recalculado, aviso acrescentado, trecho de recomendação removido), porque essa é a medida de que o guardrail determinístico está trabalhando. Um caso é gravado a partir de uma execução real e depois revisado à mão. Teste com gateway falso valida a lógica do código, e não o comportamento do modelo, então o eval real continua manual (`docs/decisoes/2026-12-07-sem-eval-no-merge.md`).

A interface além da CLI (dashboard, servidor A2A da própria carteira) fica para decidir aqui.

Painel feito em 2026-12-10 (`docs/planos/2026-12-10-painel-da-carteira.md`): Streamlit no molde do painel do pipeline, com diagnóstico, conversa e memória, lendo a carteira do YAML. A entrada da carteira pela tela fica para depois e vai montar o mesmo objeto `Carteira` que o leitor monta hoje.

## Tools da carteira no MCP B3

As fases 1 a 4 não precisam de tool própria. Peso, concentração e o resto da análise são cálculo determinístico no grafo, e uma tool só se justifica quando o modelo decide chamá-la. Nessas fases a carteira só lê o MCP B3 pelo gateway: `get_stock_quote`, `get_historical_prices`, `get_company_profile` e, desde a fase 4, `get_cdi_history`. Desde a memória, `get_fundamental_data` traz os indicadores das teses.

A primeira necessidade de tool própria aparece quando a carteira ficar conversacional, na fase 5. Candidatas:

- consultar o perfil e as restrições do investidor
- buscar no histórico de diagnósticos e teses (`investor_memory`)
- registrar uma tese ou decisão que o investidor declarou
- consultar as métricas já calculadas de uma carteira, depois do estudo da fase 4

O Igor prefere um servidor MCP só, então elas entrariam no MCP B3. O servidor hoje só lê dados públicos, sem banco e sem autenticação, e por isso há dois pontos a conferir antes de escrever a primeira tool:

- Granularidade da chave virtual. Se o gateway libera MCP por servidor e não por tool, a chave do pipeline passaria a enxergar também as tools de memória e de perfil da carteira. Preciso confirmar na documentação do LiteLLM se dá para liberar tool a tool.
- Dado pessoal e escrita. Perfil, restrições e teses são dados pessoais, e as tools de registro gravam. O MCP B3 passaria a precisar de conexão com o Postgres, de usuário próprio e de autenticação no HTTP, que hoje ele não tem (pendência já listada no repositório dele).

Se um dos dois pesar demais, a saída é um segundo servidor só para o que tem estado e dado pessoal, no desenho do MCP B3, com porta e apelido próprios na `agentes-net`. A decisão fica para a fase 5.

## Em aberto

1. Memória e checkpointer: o estudo de frameworks (`docs/planos/2026-12-08-estudo-de-memoria.md`). Bloqueia a fase 5 e as eventuais mudanças no repositório do gateway. Até lá o grafo roda sem checkpointer persistente, o que não atrapalha as fases 1 a 4. Resolvido em 2026-12-10: `docs/decisoes/2026-12-10-memoria-langgraph-e-langmem.md`.
2. Onde moram as tools de memória: no MCP B3 ou num segundo servidor (seção acima), depois de conferir a permissão por tool no gateway e de saber qual framework de memória foi escolhido, porque alguns trazem as próprias tools. Resolvido em 2026-12-11: `docs/decisoes/2026-12-11-sem-tools-de-memoria-no-mcp.md`.
3. O valor de N da janela deslizante: 4, decidido em 2026-12-09 com a primeira execução real, a confirmar numa execução com o cache frio. A origem das posições (YAML à mão), os vários investidores sem login, o modelo `gemini-flash` com fallback no gateway, o timeout por ativo e o campo do setor já estão decididos. Confirmado com o cache frio em 2026-12-09: `docs/decisoes/2026-12-09-janela-4-e-timeout-180.md`.
