# Plano: memória do diagnóstico (entrega 1 da memória)

Status: aprovada (aval do Igor em 2026-12-10)
Data: 2026-12-10
Spec de origem: `docs/specs/2026-12-10-memoria-da-carteira.md` (entrega 1: regras 1 a 5, 8 e 9; critérios 1, 2, 3, 6 e 7)

As fatias C1 a C6 vão para o agente `implementador`, em haiku, no nível de execução sem decisão de desenho. G1 e C7 são do principal. O ramo deste repositório é `feat/memoria-do-diagnostico`, e o do gateway é `feat/postgres-na-agentes-net`, criado na `main` dele.

## Ponto de partida

Conferido em 2026-12-10:

- Gateway (`litellm`, commit `2d0b8c8`, só um `sh.exe.stackdump` solto fora do git): o serviço `postgres` usa a imagem `pgvector/pgvector:pg17` e só está na rede `default` do compose. O banco `agentes` existe, com a extensão `vector` 0.8.7 no schema `public`, criada por `postgres/init/01-bancos-e-extensoes.sql`. O único usuário é o superusuário `litellm`. O `init` só roda com o volume vazio, e recriar o volume apaga chaves, gastos e cadastros, então mudança de usuário e de schema entra por script rodado à mão.
- `langgraph-checkpoint-postgres` 3.2.1 traz o `PostgresStore`, com `from_conn_string(conn, index=...)`, `setup()` e índice com `dims`, `embed`, `fields` e `ann_index_config.vector_type` (`vector` ou `halfvec`). Ele cria as tabelas `store`, `store_vectors` e as de migração sem schema fixo, no `search_path` da conexão. Somado ao `psycopg[binary]` 3.3.10, o `uv lock` só acrescenta pacotes, sem mudar nenhuma versão de produção.
- O `get_fundamental_data` do MCP B3 devolve `dividend_yield_pct`, `preco_sobre_lucro` e `roe_pct`. A chave `carteira_b3` ainda não libera essa tool.
- O alias `embedding` do gateway respeita `dimensions=1536`.
- Na carteira: `modelos.py` (`PerfilInvestidor` com `investidor_id`, `limite_ativo_pct` e `limite_setor_pct`), `leitor.py`, `pesos.py`, `metricas.py`, `relatorio.py` (`montar_relatorio(..., concentracao=None, risco=None)`), `grafo.py`, `cli.py` e `llm.py`. O estudo deixou em `estudos/memoria/` o molde de `gravar` com origem e de `diferenca_de_pesos`.

## Fatia G1: o Postgres na agentes-net (principal, no repositório `litellm`)

Autorizada pelo Igor em 2026-12-10.

1. `docker-compose.yml`: o serviço `postgres` entra também na `agentes-net`, com o apelido `postgres-agentes`, e continua na `default`.
2. `postgres/migracoes/02-carteira-memoria.sql`, idempotente, rodado com `docker compose exec -T postgres psql -U litellm -d postgres -v senha=...` lendo o arquivo pela entrada padrão: cria o papel `carteira_memoria` com login e a senha da variável, dá `CONNECT` só no banco `agentes`, tira o `CONNECT` público dos bancos `litellm` e `postgres`, cria o schema `carteira` com dono `carteira_memoria` e fixa o `search_path` do papel em `carteira, public`.
3. A senha nasce aleatória, vai para o `.env` do `litellm` como `CARTEIRA_MEMORIA_PASSWORD` e para o `.env` da carteira dentro de `CARTEIRA_MEMORIA_URL` (`postgresql://carteira_memoria:...@postgres-agentes:5432/agentes`). Nenhuma das duas é impressa.
4. Documentos do `litellm`: AGENTS.md (estrutura e o passo da migração) e uma entrada no diário de decisões dele. Merge `--no-ff` na `main` dele, sem push.
5. Conferência: de dentro do container da carteira, a URL conecta, `current_schemas(true)` traz `carteira`, e a conexão ao banco `litellm` com o mesmo papel é recusada.
6. No gateway, a chave `carteira_b3` passa a liberar também `get_fundamental_data` (o cadastro do servidor já tem essa tool).

## Fatia C1: perfil no YAML

Arquivos: `modelos.py` e `leitor.py` em `src/fluxo_carteira/`, `carteiras/exemplo.yaml`, `tests/test_leitor.py` (que já cobre os modelos).

Regras:

1. `class Restricao(BaseModel)`: `nome: str` (não vazio) e `tickers: list[str]` (pelo menos um, cada um no formato `TICKER_B3`, sem repetir).
2. `INDICADORES_DE_TESE = {"dividend_yield": "dividend_yield_pct", "pl": "preco_sobre_lucro", "roe": "roe_pct"}`. `class Tese(BaseModel)`: `ticker` (formato `TICKER_B3`), `texto` (não vazio) e `indicador: str | None = None`, que, quando vem, é uma chave de `INDICADORES_DE_TESE`.
3. `PerfilInvestidor` ganha `horizonte_anos: int | None = None` (positivo), `restricoes: list[Restricao] = []`, `acompanhamento: list[str] = []` (formato `TICKER_B3`) e `teses: list[Tese] = []`. Campo novo ausente no YAML não quebra carteira antiga.
4. `Carteira` recusa tese de ticker que não está nas posições, com a mensagem `"<ticker>: tese de um ativo fora da carteira"`.
5. O leitor passa os campos novos de `perfil` como já passa os limites.
6. `exemplo.yaml` ganha, no `perfil`, `horizonte_anos: 10`, a restrição `sem estatais` com BBAS3, PETR4 e CMIG4, `acompanhamento: [PRIO3]` e duas teses: EGIE3 "Comprei pelos dividendos." com `dividend_yield`, e WEGE3 "Exportação e motores elétricos." sem indicador. Continua fictícia, com o comentário dizendo isso.

Testes: os campos novos lidos do exemplo; carteira sem os campos novos continua válida; ticker fora do formato numa restrição, tese fora da carteira e indicador desconhecido viram `CarteiraInvalida` com a mensagem.

## Fatia C2: comparações em função pura

Arquivo novo `comparacao.py` em `src/fluxo_carteira/`, com o teste `test_comparacao.py`.

Regras:

1. `@dataclass(frozen=True) class Diferenca`: `nome: str`, `antes_pct: float | None`, `agora_pct: float | None` e `diferenca_pp: float | None` (agora menos antes, `None` quando falta um lado).
2. `diferenca_de_pesos(antes: dict[str, float], agora: dict[str, float]) -> list[Diferenca]`, com a união dos nomes, ordenada pelo nome.
3. `@dataclass(frozen=True) class Violacao`: `restricao: str` e `tickers: list[str]`.
4. `restricoes_violadas(tickers_da_carteira: list[str], restricoes: list[Restricao]) -> list[Violacao]`: uma `Violacao` por restrição, na ordem declarada, com os tickers da carteira que ela exclui, na ordem da carteira (lista vazia quando nenhum).

Testes (`# cobre: 2026-12-10-memoria-da-carteira CA1` e `CA2`): `{"A": 10.0, "B": 20.0}` contra `{"B": 25.5, "C": 5.0}` dá `A` (10,0, `None`, `None`), `B` (20,0, 25,5, 5,5) e `C` (`None`, 5,0, `None`); a restrição `sem estatais` contra o exemplo dá `["PETR4"]`; uma restrição sem ticker na carteira dá lista vazia.

## Fatia C3: memória no store

Arquivo novo `memoria.py` em `src/fluxo_carteira/`, com o teste `test_memoria.py`, e `criar_embeddings` em `llm.py`. Dependências novas no `pyproject.toml`: `langgraph-checkpoint-postgres>=3.2` e `psycopg[binary]>=3.2` (o principal confere o lock antes, como em G1).

Regras:

1. `ORIGENS = frozenset({"investidor", "codigo"})`. `namespace(investidor_id, parte)` devolve `("investidor", investidor_id, parte)`, com `parte` em `perfil`, `diagnosticos` ou `teses`.
2. `gravar(store, ns, chave, valor, origem, index=False) -> bool`: só grava com origem em `ORIGENS`; sem isso devolve `False` e não chama o `put`. Com `index=False`, o `put` vai sem embedding.
3. `gravar_perfil(store, perfil: PerfilInvestidor)`: o perfil inteiro (`model_dump`) na chave `atual` de `perfil`, origem `investidor`.
4. `@dataclass(frozen=True) class RegistroDiagnostico`: `data: str` (AAAA-MM-DD), `sessao: str | None`, `pesos_ativos: dict[str, float]`, `pesos_setores: dict[str, float]`, `indicadores: dict[str, dict[str, float]]` (ticker → indicador → valor) e `metricas: dict[str, float | None]` (os números de `RiscoDaCarteira` e de `Concentracao`). `ler_ultimo_diagnostico(store, investidor_id) -> RegistroDiagnostico | None` lê a chave `ultimo`. `gravar_diagnostico(store, investidor_id, registro)` grava na chave `ultimo` e numa chave com a data e a sessão (histórico), origem `codigo`.
5. `gravar_teses(store, investidor_id, teses)`: cada tese na chave do ticker, com `{"ticker", "texto", "indicador", "origem": "yaml"}`, origem `investidor`, com `index=["texto"]`. `buscar_teses(store, investidor_id, consulta, limite=5)` busca por semelhança só no namespace do investidor e devolve os valores.
6. `abrir_store(url, embeddings)`: gerenciador de contexto com `PostgresStore.from_conn_string(url, index={"dims": 1536, "embed": embeddings, "fields": ["texto"]})`, chamando `setup()` ao abrir.
7. Em `llm.py`, `criar_embeddings(dimensoes: int = 1536) -> OpenAIEmbeddings`: `model="embedding"`, `dimensions=dimensoes`, URL e chave do gateway como em `criar_llm`, `max_retries=0`, `check_embedding_ctx_length=False` e os mesmos clientes httpx com o rastreio da sessão.

Testes, com `InMemoryStore(index={"dims": 8, "embed": <embedding falso puro Python>, "fields": ["texto"]})` e sem rede: origem externa não grava; perfil e diagnóstico gravados e lidos de volta; `ler_ultimo_diagnostico` sem nada gravado dá `None`; a busca de teses de um investidor não devolve tese de outro nem item gravado em `("cvm_docs",)` (`# cobre: 2026-12-10-memoria-da-carteira CA6`); `criar_embeddings` com `dimensions == 1536` e `max_retries == 0`.

## Fatia C4: indicadores das teses pelo MCP

Arquivo novo `indicadores.py` em `src/fluxo_carteira/`, com o teste `test_indicadores.py`, e a tool `b3_finance-get_fundamental_data` no `tests/servidor_mcp_falso.py`.

Regras:

1. `async def buscar_indicadores(sessao, teses) -> tuple[dict[str, dict[str, float]], list[str]]`: só para as teses com `indicador`, chama `get_fundamental_data` com `{"ticker": t}` uma vez por ticker e lê o campo de `INDICADORES_DE_TESE`. Número (não bool) entra; `None` ou ausente não entra. `ErroMCP` vira o aviso `"<ticker>: sem indicador da tese: <mensagem>"`, e `TimeoutError` vira `"<ticker>: o MCP não respondeu a tempo no indicador da tese"`.
2. No servidor falso: `dividend_yield_pct` 6,5, `preco_sobre_lucro` 12,0 e `roe_pct` 15,0 para qualquer ticker, e erro para `SEMH3`.

Testes: com uma sessão falsa, os valores lidos, o erro vira aviso e o ticker sem indicador não é consultado.

## Fatia C5: as seções do relatório

Arquivos: `relatorio.py` e `test_relatorio.py`.

Regras:

1. `montar_relatorio` ganha `memoria: ContextoDeMemoria | None = None` no fim. `@dataclass(frozen=True) class ContextoDeMemoria` (em `memoria.py`): `anterior: RegistroDiagnostico | None`, `diferencas_ativos: list[Diferenca]`, `diferencas_setores: list[Diferenca]`, `violacoes: list[Violacao]`, `teses: list[Tese]` e `indicadores_agora: dict[str, dict[str, float]]`. Com `memoria=None`, a saída não muda.
2. Com memória, depois da seção de concentração e risco (ou da de setores, se ela não vier) e antes da de análises, entram:
   - `## Desde o último diagnóstico`: sem anterior, "Este é o primeiro diagnóstico gravado para este investidor." Com anterior, "Comparado com o diagnóstico de <dd/mm/aaaa>." e duas tabelas, `["Ativo", "Antes", "Agora", "Diferença"]` e `["Setor", "Antes", "Agora", "Diferença"]`, alinhamento `[":---", "---:", "---:", "---:"]`, com `_peso` nos pesos, `-` onde falta um lado e a diferença com sinal e uma casa seguida de ` p.p.` (`+5,5 p.p.`, `-2,0 p.p.`, `0,0 p.p.`).
   - `## Restrições declaradas`, só quando o perfil tem restrição: uma linha por restrição, "<nome>: <tickers separados por vírgula> na carteira." ou "<nome>: nenhuma posição da carteira."
   - `## Teses declaradas`, só quando há tese: uma linha por tese, `- <ticker>: "<texto>"`, e, com indicador, " <rótulo>: <antes> no diagnóstico anterior, <agora> agora." Rótulos: `Dividend yield` e `ROE` em percentual (`_peso`), `P/L` com duas casas. Valor ausente vira `sem dado`.
3. Nenhuma frase avalia a tese, a restrição ou a diferença.
4. Revisado pelo `revisor-regulatorio` em 2026-12-10, sem achado. O texto da tese aparece entre aspas como o investidor declarou e não passa pelo detector, porque é dele e não do projeto; se ele escrever "vou vender se cair", o relatório mostra a frase dele, citada.

Testes de saída exata para os três blocos, com os números de um caso pequeno escrito no teste (`# cobre: 2026-12-10-memoria-da-carteira CA1`, `CA2` e `CA3`), e `achar_recomendacao` sobre o texto dando `[]`. O principal chama o `revisor-regulatorio` antes do commit.

## Fatia C6: grafo e CLI

Arquivos: `grafo.py`, `cli.py`, `docker-compose.yml` e os testes do grafo e da CLI.

Regras:

1. `construir_grafo(mcp, a2a, store=None)`. Com `store`, um nó `ler_memoria` (antes de `calcular_pesos`) lê o último diagnóstico e grava o perfil e as teses; `coletar_mercado` busca também os indicadores das teses; `calcular_pesos` monta o `ContextoDeMemoria`; e um nó `gravar_memoria`, depois de `montar_relatorio`, grava o `RegistroDiagnostico` de agora. Sem `store`, o grafo é o de hoje.
2. A CLI lê `CARTEIRA_MEMORIA_URL`. Com ela, abre `abrir_store(url, criar_embeddings())` e passa o store ao grafo. Sem ela, roda sem memória e o relatório ganha o aviso "memória desligada: CARTEIRA_MEMORIA_URL não definida".
3. O compose da carteira não muda a URL: ela vem do `.env`, que já entra por `env_file`.
4. `ler_memoria` e `gravar_memoria` são nós `def`, síncronos. O `PostgresStore` é síncrono e o `put` de tese chama o embedding por HTTP; com nó síncrono, o LangGraph o roda numa thread e não trava o laço assíncrono das análises A2A.
5. `gravar_memoria` só grava se o relatório foi montado, com a data de hoje (`date.today().isoformat()`) e a sessão de `sessao_atual()`.

Testes: o grafo com os dois servidores falsos e um `InMemoryStore`, rodado duas vezes com cotações diferentes, traz no segundo relatório a seção de diferença e grava dois registros no histórico (`# cobre: 2026-12-10-memoria-da-carteira CA1`); sem store, a saída é a de hoje.

## Fatia C7: execução real e documentos (principal)

1. Dois `diagnosticar` seguidos da carteira de exemplo dentro do container, com a memória ligada: o segundo traz a diferença, a restrição com PETR4 e a tese da EGIE3 com o dividend yield antes e agora (`# cobre: 2026-12-10-memoria-da-carteira CA7`, no teste de evidência).
2. Isolamento no Postgres: uma linha em `("cvm_docs",)` gravada à mão e uma busca de teses do investidor que não a devolve, e a conexão com o papel `carteira_memoria` ao banco `litellm` recusada.
3. `revisor-regulatorio` sobre o relatório real; documentos (spec, plano, fases, AGENTS, README) e a memória pela `curar-memoria`.

## Riscos

- Pôr o Postgres na `agentes-net` deixa o banco ao alcance de todo container da rede, protegido só pela senha. É aceitável num projeto de estudo e fica escrito no diário do `litellm`.
- O `setup()` do `PostgresStore` cria tabelas no primeiro uso. Se o papel não tiver permissão no schema, a CLI falha na abertura e o erro aparece antes de qualquer análise.
- Recriar o container do Postgres para entrar na rede derruba o gateway por alguns segundos.
