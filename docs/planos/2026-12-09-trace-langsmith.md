# Plano: trace da carteira no LangSmith, com as análises do pipeline como filhas

Status: implementada (2026-12-09)
Data: 2026-12-09
Spec de origem: `docs/specs/2026-11-16-carteira-diagnostico.md` (regra do AGENTS de que toda chamada A2A propaga o trace)

Este plano executa `docs/decisoes/2026-12-09-trace-da-carteira-no-langsmith.md`. A fatia 1 vai para o agente `implementador`, que roda em haiku, e está escrita para ele executar sem decidir desenho. Se faltar informação, ele devolve `BLOQUEADO:` com a pergunta e não adivinha. A fatia 2 (configuração e execução real, que gasta) e a 3 (documentos) são do principal.

## Como executar

1. O principal chama o `implementador` com um briefing que traz, copiados deste plano, a seção "Ponto de partida" e a seção inteira da fatia 1.
2. Quando ele devolve, o principal lê o `git diff`, roda `uv run pytest -q` e `uv run ruff check src tests scripts` e faz o commit.
3. O briefing e o resultado vão para `docs/registro/prompts.md`.

## Ponto de partida

Já existem, nos commits da `main`:

- `src/fluxo_carteira/rastreio.py`: `sessao_da_execucao(id)`, `agente_ativo(nome)` e `metadados_da_execucao(**campos)` (todos `with`), guardados em `ContextVar`; `cabecalhos_de_rastreio()`; e `cabecalhos_langsmith()`, que devolve `dict(execucao.to_headers())` do `get_current_run_tree()` importado de `langsmith.run_helpers` dentro da função, ou `{}` fora de uma execução.
- `src/fluxo_carteira/a2a_b3.py`: a função solta `async def _aplicar_rastreio(requisicao)`, que faz `requisicao.headers.update({**cabecalhos_de_rastreio(), **cabecalhos_langsmith()})`, e a classe `ClienteA2A(url_base, agente, chave, timeout_s)`, que monta `self.endereco = f"{url_base.rstrip('/')}/a2a/{agente}"` e passa `event_hooks={"request": [_aplicar_rastreio]}` ao `httpx.AsyncClient` no `__aenter__`.
- `src/fluxo_carteira/grafo.py`: `async def diagnosticar(carteira, mcp, a2a, analises_simultaneas=JANELA_PADRAO) -> str`, que chama `construir_grafo(mcp, a2a).ainvoke({"carteira": carteira}, config={"max_concurrency": analises_simultaneas})` e devolve `final["relatorio"]`.
- `src/fluxo_carteira/cli.py`: `async def analisar(ticker) -> int`, que abre `cliente_a2a_do_ambiente()` dentro de `sessao_da_execucao` e `metadados_da_execucao` e chama `cliente.analisar(ticker)`.
- `tests/test_a2a_b3.py`: `test_trace_do_langsmith_atravessa_so_dentro_de_uma_execucao`, que troca `langsmith.run_helpers.get_current_run_tree` por um objeto `_ExecucaoFalsa` com `to_headers()` e confere `langsmith-trace` e `baggage` nos cabeçalhos que o servidor falso guardou (`servidor.cabecalhos`, nomes em minúsculas). A constante `AGENTE` do servidor falso vale `pipeline-b3-mcp`.
- `tests/test_rastreio.py`, `tests/test_grafo.py` e `tests/test_cli.py` existem. Só `tests/harness/` tem `conftest.py`.

Conferido em 2026-12-09, com `langsmith` 0.16.10 e `langgraph` 1.3.0 do `uv.lock`:

- Com `LANGSMITH_TRACING` desligado, `get_current_run_tree()` devolve `None` dentro de um nó do LangGraph e dentro de uma função `@traceable`. Ligado, devolve o run do nó (`name == "analisar_ativo"`) em cada ramo do `Send`, com `to_headers()` trazendo `langsmith-trace`.
- `from langsmith import traceable` e `from langsmith.run_helpers import is_traceable_function` existem.
- O gateway repassa ao agente o cabeçalho `x-a2a-<agente>-<nome>` como `<nome>`, comparando o agente em minúsculas.

## Fatia 1: prefixo do gateway, run raiz e conftest

Arquivos alterados: `src/fluxo_carteira/rastreio.py`, `src/fluxo_carteira/a2a_b3.py`, `src/fluxo_carteira/grafo.py`, `src/fluxo_carteira/cli.py`, `tests/test_a2a_b3.py`, `tests/test_rastreio.py`, `tests/test_grafo.py` e `tests/test_cli.py`. Arquivo novo: `conftest.py` em `tests/` (a raiz dos testes, não a pasta `harness`).

Regras:

1. `cabecalhos_langsmith(agente: str | None = None) -> dict[str, str]`. Sem agente (ou com texto vazio), devolve como hoje. Com agente, cada nome vira `f"x-a2a-{agente.strip().lower()}-{nome}"`, e o valor não muda. Fora de uma execução, continua `{}`.
2. Nova função em `rastreio.py`: `sessao_atual() -> str | None`, que devolve o valor de `_sessao_atual`.
3. `ClienteA2A.__init__` guarda `self.agente = agente`. A função solta `_aplicar_rastreio` sai, e entra o método `async def _aplicar_rastreio(self, requisicao: httpx.Request) -> None`, que faz `requisicao.headers.update({**cabecalhos_de_rastreio(), **cabecalhos_langsmith(self.agente)})`. O `__aenter__` passa `event_hooks={"request": [self._aplicar_rastreio]}`. Com isso, o `langsmith-trace` sem prefixo deixa de ir na requisição, porque o gateway o descarta.
4. Em `grafo.py`, constante `NOME_DO_RUN = "diagnosticar_carteira"`. `diagnosticar` monta `metadados = {"investidor": carteira.perfil.investidor_id}`, acrescenta `metadados["sessao_gateway"] = sessao` quando `sessao_atual()` devolve texto, e chama `ainvoke` com `config={"max_concurrency": analises_simultaneas, "run_name": NOME_DO_RUN, "metadata": metadados}`.
5. Em `cli.py`, nova função de módulo decorada com `@traceable(name="analisar_acao")` (de `langsmith`): `async def _pedir_analise(ticker: str) -> ResultadoAnalise`, que abre `cliente_a2a_do_ambiente()` com `async with` e devolve `await cliente.analisar(ticker)`. `analisar` passa a chamar `resultado = await _pedir_analise(ticker)` dentro dos mesmos `with` de sessão e metadados. O resto de `analisar` não muda.
6. `conftest.py` na raiz de `tests/`: uma docstring dizendo que desliga o envio ao LangSmith antes de qualquer import do projeto, porque com `LANGSMITH_TRACING=true` no ambiente os testes tentariam falar com a API e o `pytest-socket` barraria; depois `import os` e `os.environ["LANGSMITH_TRACING"] = "false"`. Nada mais.

Testes (um por regra, teste antes do código):

1. `tests/test_rastreio.py`, `test_cabecalhos_langsmith_ganham_o_prefixo_do_agente`: com `monkeypatch.setattr(langsmith.run_helpers, "get_current_run_tree", lambda: _Falsa())`, onde `_Falsa.to_headers()` devolve `{"langsmith-trace": "t", "baggage": "b"}`, `cabecalhos_langsmith("Pipeline-B3-MCP")` é igual a `{"x-a2a-pipeline-b3-mcp-langsmith-trace": "t", "x-a2a-pipeline-b3-mcp-baggage": "b"}`, e `cabecalhos_langsmith()` é igual a `{"langsmith-trace": "t", "baggage": "b"}`. Sem o monkeypatch, `cabecalhos_langsmith("pipeline-b3-mcp") == {}`.
2. `tests/test_rastreio.py`, `test_sessao_atual_segue_o_contexto`: `sessao_atual()` é `None` fora; dentro de `with sessao_da_execucao("s-1")` é `"s-1"`; depois do `with`, volta a `None`.
3. `tests/test_a2a_b3.py`: reescrever `test_trace_do_langsmith_atravessa_so_dentro_de_uma_execucao`. A primeira metade (fora de execução) passa a conferir que nenhum cabeçalho guardado tem nome começando por `x-a2a-` nem é `langsmith-trace`. A segunda metade (com `_ExecucaoFalsa`) confere em cada cabeçalho guardado `c["x-a2a-pipeline-b3-mcp-langsmith-trace"].startswith("20261208")`, `"x-a2a-pipeline-b3-mcp-baggage" in c` e `"langsmith-trace" not in c`. A última linha, `assert rastreio.cabecalhos_langsmith()["langsmith-trace"]`, fica.
4. `tests/test_grafo.py`, `test_diagnosticar_da_nome_e_metadados_ao_run`: um `_GrafoFalso` com `async def ainvoke(self, entrada, config)` que guarda `config` e devolve `{"relatorio": "ok"}`; `monkeypatch.setattr(grafo, "construir_grafo", lambda mcp, a2a: falso)`. Chamar `await grafo.diagnosticar(carteira, None, None, 3)` dentro de `with sessao_da_execucao("s-9")` e conferir `config == {"max_concurrency": 3, "run_name": "diagnosticar_carteira", "metadata": {"investidor": <id da carteira>, "sessao_gateway": "s-9"}}`. Uma segunda chamada fora do `with` confere que `"sessao_gateway"` não está em `config["metadata"]`. Use a carteira que o arquivo de teste já monta (ou uma `Carteira` com uma `Posicao`).
5. `tests/test_cli.py`, `test_analisar_abre_um_run_no_langsmith`: `assert is_traceable_function(cli._pedir_analise)`. Os testes de `analisar` que já existem continuam passando sem mudança; se algum fizer monkeypatch de `cliente_a2a_do_ambiente` em `cli`, ele segue valendo porque `_pedir_analise` usa o nome do módulo `cli`.
6. Sem teste próprio para o `conftest.py`: a suíte inteira roda com ele.

Portão: `uv run pytest -q` e `uv run ruff check src tests scripts`, sem falha.

## Fatia 2: configuração e execução real (principal)

1. No `.env` da carteira (fora do git), entram `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY` (a mesma chave dos outros projetos, copiada sem passar pela tela), `LANGSMITH_WORKSPACE_ID` e `LANGSMITH_PROJECT=carteira-b3-local`. O compose já lê o `.env` inteiro pelo `env_file`.
2. No `.env.example`, um bloco comentado com as mesmas variáveis e as duas linhas de `LANGSMITH_HIDE_INPUTS` e `LANGSMITH_HIDE_OUTPUTS`, com o comentário de que no uso real elas ficam ligadas.
3. Rodar `docker compose run --rm --build carteira python -m fluxo_carteira diagnosticar carteiras/exemplo.yaml` e conferir no LangSmith, filtrando só o projeto `carteira-b3-local`, que o run `diagnosticar_carteira` tem 12 nós `analisar_ativo` e que cada um tem a árvore do pipeline embaixo. Conferir também se os filhos aparecem no projeto da carteira ou só no `pipeline-b3-mcp-local`, e se o processo, que é curto, chega a enviar os runs antes de sair.

Feito em 2026-12-09 (sessão `carteira-exemplo-6403dd62`, 188 segundos, 12 análises concluídas): o run `diagnosticar_carteira` chegou ao LangSmith com 12 nós `analisar_ativo`, e cada nó tem um único filho, o `LangGraph` do pipeline. Os 624 runs do trace ficaram em `carteira-b3-local`, e nenhum se perdeu na saída do processo.

## Fatia 3: documentos (principal)

A regra 7 da fase 1 no plano das fases ganha a nota de que foi substituída pela decisão. O AGENTS deixa de dizer que não se sabe quais cabeçalhos o gateway repassa. A memória de vizinhos muda pela `curar-memoria`, com aval.
