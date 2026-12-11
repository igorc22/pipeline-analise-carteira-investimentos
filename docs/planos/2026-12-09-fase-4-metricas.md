# Plano: fase 4, métricas de concentração e risco da carteira

Status: aprovada (aval do Igor em 2026-12-09)
Data: 2026-12-09
Spec de origem: `docs/specs/2026-12-09-metricas-da-carteira.md` (critérios 1 a 9)

Este plano detalha a fase 4 do plano das fases (`docs/planos/2026-11-16-fases-da-carteira.md`). As fatias M1, M2 e C1 a C5 vão para o agente `implementador`, que roda em haiku, e cada uma está escrita para ele executar sem decidir desenho: arquivos, assinaturas, regras numeradas, testes e os valores esperados, já calculados. Se faltar informação, ele devolve `BLOQUEADO:` com a pergunta e não adivinha. M3 e C6 são do agente principal.

## Como executar

1. As fatias M1 e M2 rodam no repositório `mcp-server-b3-finance`, num ramo `feat/ibov-e-cdi` criado pelo principal a partir da `main` dele. O portão lá é `uv run pytest -q` e `uv run ruff check src tests`. O resto roda neste repositório, no ramo `feat/metricas-da-carteira`, que leva junto as mudanças de `docs/memoria/` ainda sem commit.
2. Para cada fatia, o principal chama o `implementador` com um briefing que traz, copiados deste plano, o "Ponto de partida" do repositório da fatia e a seção inteira da fatia, mais o caminho do repositório.
3. Uma fatia por vez, nesta ordem: M1, M2, M3, C1, C2, C3, C4, C5, C6. C3 depende da M2 (formato do CDI), e C5 depende de todas as anteriores.
4. Quando o `implementador` devolve, o principal lê o `git diff`, roda o portão e faz o commit da fatia. Na carteira, tira a marca "Pendente" dos critérios que a fatia cobriu. Depois da C4, que escreve texto de relatório, chama o `revisor-regulatorio` antes do commit.
5. O briefing e o resultado de cada chamada vão para `docs/registro/prompts.md`.

## Ponto de partida no MCP B3

No commit `68bf314` da `main` do `mcp-server-b3-finance`, sem mudanças locais:

- `mcp-server-b3-finance/src/mcp_server_b3/services/market_service.py`: `MarketService.obter_historico(ticker, periodo="1mo")` chama `self._validar_ticker(ticker)`, que passa por `sanitizar_ticker` (maiúsculas, sem `.SA`, só `[A-Z0-9]`), confere o período em `PERIODOS_VALIDOS` e chama `self.yfinance.buscar_historico(s_ticker, periodo=periodo)`. Lista vazia vira `TickerNaoEncontradoError`. Como o `sanitizar_ticker` tira o `^`, o `^BVSP` vira `BVSP` e não acha nada.
- `mcp-server-b3-finance/src/mcp_server_b3/clients/yfinance_client.py`: `_format_ticker` não põe `.SA` em símbolo que começa com `^`. `buscar_historico` devolve linhas `{"data": "AAAA-MM-DD", "abertura", "maxima", "minima", "fechamento", "volume"}`. O `history` do yfinance 1.8.0 usa `auto_adjust=True` por padrão, então o fechamento já vem ajustado por proventos e desdobramentos.
- `mcp-server-b3-finance/src/mcp_server_b3/clients/bcb_client.py`: `BCBClient` com `base_url` do SGS (`.../bcdata.sgs.{codigo}/dados?formato=json&dataInicial={inicio}&dataFinal={fim}`, datas em `dd/mm/aaaa`), `requests.get(url, timeout=self.timeout)` e o padrão de erro `raise falha_de_fonte(FONTE_BCB, "<operacao>", exc, indicador=...) from exc` dentro de um `try` que cobre a chamada e a leitura.
- `mcp-server-b3-finance/src/mcp_server_b3/services/macro_service.py`: `MacroService(bcb_client=None)`, com `self.bcb`.
- `mcp-server-b3-finance/src/mcp_server_b3/tools/macro_tools.py`: `register_macro_tools(mcp, service)` com a tool `get_economic_indicators`.
- `mcp-server-b3-finance/src/mcp_server_b3/core/models.py`: modelos Pydantic com `Field(description=...)`, entre eles `IndicadorMacro` e `Aviso`.
- Testes: `mcp-server-b3-finance/tests/clients/test_bcb_client.py` (`RespostaFake` e `_substituir_get(monkeypatch, funcao)`), `mcp-server-b3-finance/tests/services/test_macro_service.py` (`FakeBCB`), `mcp-server-b3-finance/tests/services/test_market_service.py` (`FakeYFinance`, que anota `("buscar_historico", ticker, periodo)` em `chamadas`, e `_servico(...)`), `mcp-server-b3-finance/tests/tools/test_tools.py` (`test_create_server_registra_as_11_tools`, `MacroServiceFalso` e `_corpo_da_tool(mcp, nome, argumentos)`) e `mcp-server-b3-finance/tests/test_contrato_cliente.py` (`test_servidor_registra_as_11_tools`, com a lista de nomes).

Conferido em 2026-12-09: a série 12 do SGS é o CDI diário em % ao dia (`{"data": "08/12/2026", "valor": "0.050788"}`, com ponto), e um mês tem uma observação por dia útil (22 em dezembro de 2025). As outras séries do cliente vêm com vírgula (`"13,45"`).

## Ponto de partida na carteira

Na `main` deste repositório (merge `3bc27d7`):

- `src/fluxo_carteira/pesos.py`: `PesoAtivo(ticker, valor, peso_pct, folga_pct, acima_do_limite)` e `ResultadoAtivos(itens, total, avisos)`, dataclasses congeladas. `peso_pct` é `None` para posição sem cotação.
- `src/fluxo_carteira/cotacoes.py`: o molde de busca pelo MCP. `await sessao.chamar("get_stock_quote", {"ticker": t})` devolve `RespostaMCP(dados, avisos)`. Ela levanta `ErroMCP` (com `.mensagem`) e `TimeoutError`, e uma lista no retorno da tool chega em `dados` como lista.
- `src/fluxo_carteira/grafo.py`: `EstadoCarteira` (TypedDict `total=False`), `construir_grafo(mcp, a2a)` com os nós `coletar_mercado` (abre `async with mcp.sessao() as sessao` e busca cotações e setores), `analisar_ativo`, `calcular_pesos` e `montar_relatorio`, este chamando `relatorio.montar_relatorio(carteira, ativos, pesos_setor, analises, avisos)` pelo módulo.
- `src/fluxo_carteira/relatorio.py`: `montar_relatorio(carteira, ativos, setores, analises, avisos) -> str`, com os auxiliares `_numero(valor, casas)` (milhar com ponto e decimal com vírgula), `_valor` (`R$ 1.234,50`), `_peso` (`12,3%`) e `_tabela(cabecalho, alinhamento, linhas)`. Os parágrafos se juntam com uma linha em branco, e a lista de avisos passa cada aviso por `_aviso_limpo`.
- `tests/servidor_mcp_falso.py`: a tool `b3_finance-get_historical_prices(ticker)` devolve sempre dois fechamentos (`10.0` e `10.5`), e `tests/test_mcp_b3.py` confere esses dois.
- `tests/dados.py`: `COTACOES` e `cotacoes_concentradas()` da carteira de exemplo.
- Cada teste que cobre um critério leva o comentário `# cobre: 2026-12-09-metricas-da-carteira CA<n>`.

Valores conferidos com uma implementação de referência em 2026-12-09:

- Carteira de exemplo com `COTACOES` e limite 15: Herfindahl 0,083710, 11,946025 posições efetivas, cinco maiores somando 44,212635%. Com `cotacoes_concentradas()`: 0,101434, 9,858605 e 55,441069%.
- Série A: fechamento inicial 100 e 30 retornos, o retorno `i` (de 0 a 29) igual a `PADRAO[i % 6]`, com `PADRAO = [0.01, -0.02, -0.015, 0.005, 0.0, 0.03]`. Os quatro primeiros fechamentos são 100, 101, 98,98 e 97,4953, e o último é 104,697143. Sozinha: volatilidade anual 26,639354%, VaR 95% -2,0%, drawdown -3,47%, retorno 4,697143%. Com valor de R$ 10.000, o VaR vale R$ 200,00.
- Série B: os retornos de A divididos por 2. Correlação de A com B é 1. Carteira 50% A e 50% B: contribuições de 66,666667% (A) e 33,333333% (B), e beta 0,75 contra a série A no papel de IBOV.
- Série C: os retornos de A com o sinal trocado. Correlação de A com C é -1.
- CDI de 0,05% ao dia em 30 datas: 1,510926% acumulado.

### Fatia M1: o IBOV no histórico de preços (MCP B3)

Arquivos alterados: `mcp-server-b3-finance/src/mcp_server_b3/services/market_service.py`, `mcp-server-b3-finance/src/mcp_server_b3/tools/market_tools.py` e `mcp-server-b3-finance/tests/services/test_market_service.py` daquele repositório.

Regras:

1. Constantes de módulo em `market_service.py`: `INDICE_IBOV = "^BVSP"` e `APELIDOS_DO_IBOV = ("IBOV", "^BVSP")`.
2. Em `obter_historico`, antes de validar: se `ticker` não for vazio e `ticker.strip().upper()` estiver em `APELIDOS_DO_IBOV`, o símbolo é `INDICE_IBOV`. Senão, segue `self._validar_ticker(ticker)` como hoje. A conferência do período e o resto não mudam.
3. A docstring da tool `get_historical_prices` ganha, depois da frase dos períodos: "Para o índice Ibovespa, use IBOV (ou ^BVSP)."

Testes, em `mcp-server-b3-finance/tests/services/test_market_service.py`:

1. `test_historico_do_ibov_usa_o_simbolo_do_indice`: com `FakeYFinance(historico=[{"data": "2026-12-01", "fechamento": 1.0, "volume": 1}])`, `obter_historico("ibov", periodo="1y")` e `obter_historico(" ^BVSP ", periodo="1y")` devolvem a lista, e `chamadas` fica `[("buscar_historico", "^BVSP", "1y"), ("buscar_historico", "^BVSP", "1y")]`.
2. `test_historico_de_acao_continua_sanitizado`: `obter_historico("petr4.sa", periodo="1mo")` chama `("buscar_historico", "PETR4", "1mo")`.

### Fatia M2: a tool `get_cdi_history` (MCP B3)

Arquivos alterados: `mcp-server-b3-finance/src/mcp_server_b3/core/models.py`, `mcp-server-b3-finance/src/mcp_server_b3/clients/bcb_client.py`, `mcp-server-b3-finance/src/mcp_server_b3/services/macro_service.py`, `mcp-server-b3-finance/src/mcp_server_b3/tools/macro_tools.py` e, daquele repositório, `mcp-server-b3-finance/tests/clients/test_bcb_client.py`, `mcp-server-b3-finance/tests/services/test_macro_service.py`, `mcp-server-b3-finance/tests/tools/test_tools.py` e `mcp-server-b3-finance/tests/test_contrato_cliente.py`. Não mexa em README, AGENTS nem `docs/`.

Regras:

1. Modelo novo em `core/models.py`: `TaxaDiaria(BaseModel)` com `data: str = Field(description="Dia útil, no formato AAAA-MM-DD")` e `taxa_dia_pct: float = Field(description="Taxa do CDI no dia, em % ao dia")`.
2. Em `BCBClient`, a constante de classe `CODIGO_CDI_DIARIO: ClassVar[int] = 12` e o método `consultar_cdi_diario(self, inicio: date, fim: date) -> list[TaxaDiaria]`. Ele monta a URL com `self.base_url.format(codigo=12, inicio=inicio.strftime("%d/%m/%Y"), fim=fim.strftime("%d/%m/%Y"))` e chama `requests.get(url, timeout=self.timeout)`. Dentro do `try`, no padrão de `consultar_indicador`: `raise_for_status()`, `json()`. Se a resposta não for lista, levanta `ValueError("resposta sem observações")`. Cada item com `valor` diferente de `None` e de `""` vira `TaxaDiaria(data=<dd/mm/aaaa convertido para aaaa-mm-dd>, taxa_dia_pct=float(str(valor).replace(",", ".")))`, e os outros itens são pulados. Lista final vazia levanta `ValueError("resposta sem observações")`. O `except Exception as exc` faz `raise falha_de_fonte(FONTE_BCB, "consultar_cdi_diario", exc, indicador="CDI_DIARIO") from exc`.
3. Em `macro_service.py`, a constante de módulo `DIAS_POR_PERIODO = {"5d": 7, "1mo": 31, "3mo": 92, "6mo": 183, "1y": 366, "2y": 731, "5y": 1827}` e o método `obter_cdi_diario(self, periodo: str = "1y", hoje: date | None = None) -> list[TaxaDiaria]`. Período fora da tabela levanta `ParametroInvalidoError("periodo", f"use um destes: {', '.join(DIAS_POR_PERIODO)}")`. Com período válido, `fim = hoje or date.today()` e `inicio = fim - timedelta(days=DIAS_POR_PERIODO[periodo])`, e devolve `self.bcb.consultar_cdi_diario(inicio, fim)`.
4. Em `macro_tools.py`, dentro de `register_macro_tools`, a tool `get_cdi_history(periodo: str = "1y") -> dict[str, Any]`, com esta docstring: "Taxa diária do CDI (série 12 do SGS do Banco Central), em % ao dia, em cada dia útil do período, da mais antiga para a mais recente. O CDI acumulado de um período é o produto de (1 + taxa_dia_pct / 100). Períodos aceitos: 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y. A resposta traz `dados` (lista com `data` no formato AAAA-MM-DD e `taxa_dia_pct`) e `avisos` (sempre vazio: falha do Banco Central vira erro)." O corpo devolve `{"dados": [t.model_dump() for t in service.obter_cdi_diario(periodo)], "avisos": []}`.
5. Os dois testes que contam as tools passam a esperar 12, com `get_cdi_history` na lista de nomes, e o nome e a docstring de cada um trocam 11 por 12.

Testes (antes do código):

1. `mcp-server-b3-finance/tests/clients/test_bcb_client.py`, `test_cdi_diario_converte_data_e_aceita_ponto_e_virgula`: o `get` falso guarda a URL e devolve `[{"data": "05/12/2026", "valor": "0.050788"}, {"data": "08/12/2026", "valor": "0,050788"}, {"data": "09/12/2026", "valor": ""}]`. `consultar_cdi_diario(date(2026, 12, 1), date(2026, 12, 9))` devolve duas taxas, com datas `2026-12-05` e `2026-12-08` e as duas com 0,050788. A URL guardada contém `bcdata.sgs.12`, `dataInicial=01/12/2026` e `dataFinal=09/12/2026`.
2. `mcp-server-b3-finance/tests/clients/test_bcb_client.py`, `test_cdi_diario_vazio_vira_fonte_indisponivel`: com `RespostaFake([])`, levanta `FonteIndisponivelError` com `fonte == "Banco Central (SGS)"`.
3. `mcp-server-b3-finance/tests/clients/test_bcb_client.py`, `test_cdi_diario_com_timeout_e_retryable`: o `get` levanta `requests.exceptions.ReadTimeout`, e o erro sai com `causa == "timeout"` e `retryable is True`.
4. `mcp-server-b3-finance/tests/services/test_macro_service.py`, `test_cdi_diario_calcula_a_janela_do_periodo`: um fake com `consultar_cdi_diario(inicio, fim)` que guarda os dois e devolve `[]`. `obter_cdi_diario("1y", hoje=date(2026, 12, 9))` passa `inicio == date(2025, 12, 8)` e `fim == date(2026, 12, 9)`.
5. `mcp-server-b3-finance/tests/services/test_macro_service.py`, `test_cdi_diario_com_periodo_invalido`: `obter_cdi_diario("2w")` levanta `ParametroInvalidoError`, e a mensagem cita `1y`.
6. `mcp-server-b3-finance/tests/tools/test_tools.py`, `test_cdi_history_devolve_dados_e_avisos`: no molde de `test_indicadores_devolvem_dados_e_avisos`, com um serviço falso cujo `obter_cdi_diario(periodo)` devolve `[TaxaDiaria(data="2026-12-08", taxa_dia_pct=0.05)]`. O corpo da tool `get_cdi_history` com `{"periodo": "1y"}` é `{"dados": [{"data": "2026-12-08", "taxa_dia_pct": 0.05}], "avisos": []}`.

### Fatia M3: documentos, container e gateway (principal)

1. No MCP B3, pelo fluxo dele: README (contagem de tools, tabela de ferramentas e limitações, no mesmo commit da tool), AGENTS.md (estado, seção de tickers com o IBOV, seção do contrato `dados` e `avisos` com a tool nova, estrutura) e uma entrada em `mcp-server-b3-finance/docs/decisoes.md`. Commits por fatia e merge `--no-ff` do `feat/ibov-e-cdi` na `main` dele, sem push.
2. Reconstruir o container do MCP, conferir no gateway que `b3_finance-get_cdi_history` aparece e chamar as duas mudanças pelo gateway (histórico do IBOV em `1y` e CDI em `1y`).
3. Pedir ao Igor que libere `get_cdi_history` na chave `carteira_b3` (o `get_historical_prices` já está liberado).

### Fatia C1: concentração

Arquivo novo: `metricas.py` em `src/fluxo_carteira/`, e `test_metricas.py` em `tests/`.

Regras:

1. `@dataclass(frozen=True) class Concentracao` com `herfindahl: float | None`, `posicoes_efetivas: float | None` e `cinco_maiores_pct: float | None`.
2. `def concentracao(ativos: ResultadoAtivos) -> Concentracao`. Pesos são os `peso_pct` não `None` de `ativos.itens`. Sem nenhum, tudo `None`. Com pesos, `herfindahl = sum((p / 100) ** 2)`, `posicoes_efetivas = 1 / herfindahl` e `cinco_maiores_pct` é a soma dos cinco maiores pesos (ou de todos, se forem menos de cinco).

Testes (`# cobre: 2026-12-09-metricas-da-carteira CA1`):

1. `test_concentracao_da_carteira_de_exemplo`: com `ler_carteira` de `carteiras/exemplo.yaml`, `peso_por_ativo(posicoes, COTACOES, 15.0)` dá `herfindahl` 0,083710, `posicoes_efetivas` 11,946025 e `cinco_maiores_pct` 44,212635, cada um com `pytest.approx(..., abs=1e-6)`. Com `cotacoes_concentradas()`, dá 0,101434, 9,858605 e 55,441069.
2. `test_concentracao_sem_peso_e_none`: um `ResultadoAtivos([PesoAtivo("VALE3", None, None, None, None)], 0.0)` dá os três campos `None`.
3. `test_concentracao_com_menos_de_cinco_posicoes`: pesos 60 e 40 dão `herfindahl` 0,52 e `cinco_maiores_pct` 100.

### Fatia C2: risco, correlação, contribuição e comparação

Arquivo alterado: `metricas.py` (criado na C1), com os testes em `test_metricas.py`.

Constantes: `MINIMO_FECHAMENTOS = 31`, `PREGOES_NO_ANO = 252` e `_RUIDO = 1e-24`.

Tipos:

```python
@dataclass(frozen=True)
class ParCorrelacao:
    primeiro: str
    segundo: str
    correlacao: float


@dataclass(frozen=True)
class RiscoDaCarteira:
    tickers: list[str]
    pesos_pct: dict[str, float]
    peso_excluido_pct: float
    pregoes: int
    data_inicial: str | None
    data_final: str | None
    volatilidade_anual_pct: float | None
    var95_dia_pct: float | None
    var95_dia_valor: float | None
    drawdown_max_pct: float | None
    correlacao_media: float | None
    pares_mais_correlacionados: list[ParCorrelacao]
    contribuicao_pct: dict[str, float]
    beta: float | None
    retorno_carteira_pct: float | None
    retorno_ibov_pct: float | None
    retorno_cdi_pct: float | None
    avisos: list[str]
```

Função: `def risco_da_carteira(ativos: ResultadoAtivos, fechamentos: dict[str, dict[str, float]], ibov: dict[str, float] | None, cdi: dict[str, float] | None) -> RiscoDaCarteira`. As chaves dos dicionários de fechamento e de CDI são datas `AAAA-MM-DD`, que se ordenam como texto.

Regras, nesta ordem:

1. Candidatos: os itens de `ativos.itens` com `peso_pct` não `None`, na ordem da carteira. Um candidato com menos de `MINIMO_FECHAMENTOS` fechamentos em `fechamentos.get(ticker, {})` sai, com o aviso `f"{ticker}: histórico insuficiente ({n} fechamentos, mínimo de 31), fora do cálculo de risco"`. `peso_excluido_pct` é a soma dos `peso_pct` que saíram.
2. O IBOV entra no cálculo se não for `None` e tiver pelo menos 31 fechamentos. Se não for `None` e tiver menos, não entra, com o aviso `f"IBOV: histórico insuficiente ({n} fechamentos, mínimo de 31), beta e retorno do IBOV fora do relatório"`. Se for `None`, não entra e não gera aviso aqui (a busca já avisou).
3. Datas em comum: a interseção das datas dos ativos que ficaram, e também das do IBOV se ele entrou, em ordem crescente.
4. Sem ativo que ficou, ou com menos de 31 datas em comum, o resultado tem `tickers` e `pesos_pct` vazios, `pregoes` 0, as datas, as métricas e o beta `None`, as listas e os dicionários vazios, e o aviso `"risco da carteira sem dado: nenhum ativo com histórico suficiente"` (sem ativo) ou `f"risco da carteira sem dado: {n} datas em comum, o mínimo é 31"`.
5. Pesos: `pesos_pct[t] = peso_pct[t] / soma dos peso_pct dos que ficaram * 100`. Na conta, `w[t] = pesos_pct[t] / 100`.
6. Retornos: para cada ativo, `r[t][k] = f[d_k] / f[d_{k-1}] - 1`, com `k` de 1 até o fim das datas em comum. Da carteira: `rp[k] = soma de w[t] * r[t][k]`. `pregoes = len(rp)`, `data_inicial` é a primeira data em comum e `data_final` a última.
7. `volatilidade_anual_pct = statistics.stdev(rp) * sqrt(252) * 100`.
8. `var95_dia_pct = statistics.quantiles(rp, n=20, method="inclusive")[0] * 100`, o mesmo método do `get_risk_metrics` do MCP. `var95_dia_valor = -var95_dia_pct / 100 * valor_considerado`, onde `valor_considerado` é a soma dos `valor` dos itens que ficaram.
9. Drawdown: `v = [1.0]` e `v.append(v[-1] * (1 + x))` para cada `x` de `rp`. Com `pico` começando em `v[0]`, para cada `y` de `v`: `pico = max(pico, y)` e `queda = min(queda, (y - pico) / pico)`, com `queda` começando em 0. `drawdown_max_pct = queda * 100`.
10. Correlação: para cada par `(i, j)` com `i` antes de `j` na ordem da carteira, `statistics.correlation(r[i], r[j])`. Um par que levanta `statistics.StatisticsError` (série constante) fica de fora. `correlacao_media` é a média dos pares que ficaram, ou `None` sem par. `pares_mais_correlacionados` são os até cinco maiores, em ordem decrescente, e empate fica na ordem em que o par apareceu.
11. Contribuição: `cov[i][j] = statistics.covariance(r[i], r[j])` (com um ativo só, `statistics.variance(r[i])`), `var_p = soma de w[i] * w[j] * cov[i][j]` e `contribuicao_pct[i] = w[i] * soma_j(w[j] * cov[i][j]) / var_p * 100`. Com `var_p <= _RUIDO`, `contribuicao_pct` fica vazio.
12. Beta: com o IBOV no cálculo, `ri[k] = ibov[d_k] / ibov[d_{k-1}] - 1` nas mesmas datas. Com `statistics.variance(ri) > _RUIDO`, `beta = statistics.covariance(rp, ri) / statistics.variance(ri)`, e senão `None`. `retorno_ibov_pct = (ibov[data_final] / ibov[data_inicial] - 1) * 100`. Sem o IBOV, os dois ficam `None`.
13. `retorno_carteira_pct = (v[-1] - 1) * 100`.
14. CDI: com `cdi` não `None`, as taxas das datas `d` com `data_inicial < d <= data_final`. Sem nenhuma, `retorno_cdi_pct = None` e o aviso `"CDI: sem taxa no período do histórico, retorno do CDI fora do relatório"`. Com taxas, `retorno_cdi_pct = (produto de (1 + taxa / 100) - 1) * 100`. Com `cdi` `None`, fica `None` sem aviso.

Funções auxiliares para os testes, no próprio `test_metricas.py`:

```python
PADRAO = [0.01, -0.02, -0.015, 0.005, 0.0, 0.03]
DATAS = [(date(2026, 1, 1) + timedelta(days=i)).isoformat() for i in range(40)]


def _serie(retornos, inicio=100.0, datas=DATAS):
    fechamentos = [inicio]
    for r in retornos:
        fechamentos.append(fechamentos[-1] * (1 + r))
    return dict(zip(datas, fechamentos))


RET_A = [PADRAO[i % 6] for i in range(30)]
SERIE_A = _serie(RET_A)
SERIE_B = _serie([r / 2 for r in RET_A])
SERIE_C = _serie([-r for r in RET_A])


def _ativos(**pesos):
    itens = [PesoAtivo(t, p * 100, p, None, None) for t, p in pesos.items()]
    return ResultadoAtivos(itens, sum(p * 100 for p in pesos.values()))
```

Com `_ativos(AAAA3=100.0)`, o valor considerado é 10.000, e as séries têm 31 fechamentos (as 31 primeiras datas).

Testes:

1. CA2, `test_risco_de_uma_serie_conhecida`: `risco_da_carteira(_ativos(AAAA3=100.0), {"AAAA3": SERIE_A}, None, None)` dá `pregoes` 30, `volatilidade_anual_pct` 26,639354, `var95_dia_pct` -2,0, `var95_dia_valor` 200,0, `drawdown_max_pct` -3,47 e `retorno_carteira_pct` 4,697143, com `abs=1e-6`. `data_inicial` é `"2026-01-01"` e `data_final` `"2026-01-31"`.
2. CA3, `test_contribuicao_soma_100`: com `_ativos(AAAA3=50.0, BBBB3=50.0)` e as séries A e B, `contribuicao_pct` é `{"AAAA3": 66.666667, "BBBB3": 33.333333}` (aproximado), e a soma dá 100. Com `_ativos(AAAA3=100.0)` e a série A, `{"AAAA3": 100.0}`. Com `_ativos(AAAA3=50.0, CCCC3=50.0)` e a série A nos dois tickers, 50 e 50.
3. CA4, `test_correlacao_de_serie_igual_e_invertida`: com `_ativos(AAAA3=40.0, BBBB3=30.0, CCCC3=30.0)` e as séries A, B e C, `pares_mais_correlacionados[0]` é `("AAAA3", "BBBB3", 1.0)`, e os dois pares com `CCCC3` vêm depois, com -1,0 (aproximado). `correlacao_media` é `(1 - 1 - 1) / 3`. Um segundo caso com sete ativos (A em `A0003` a `A0006`, B em `B0003`, C em `C0003` e `C0004`, pesos iguais) devolve só cinco pares, em ordem decrescente.
4. CA5, `test_beta_e_retornos_contra_o_ibov_e_o_cdi`: `_ativos(AAAA3=100.0)`, a série A como ativo e como IBOV, e `cdi = {d: 0.05 for d in DATAS}`. `beta` 1,0, `retorno_ibov_pct` igual a `retorno_carteira_pct` e `retorno_cdi_pct` 1,510926. Com `_ativos(AAAA3=50.0, BBBB3=50.0)`, as séries A e B e a série A como IBOV, `beta` 0,75.
5. CA6, `test_ativo_com_historico_curto_sai_com_aviso`: `_ativos(AAAA3=50.0, CURT3=50.0)`, com a série A e `CURT3` com só os 10 primeiros fechamentos da série B. `tickers == ["AAAA3"]`, `peso_excluido_pct` 50,0, `pesos_pct == {"AAAA3": 100.0}`, a volatilidade igual à do teste 1 e um aviso que começa com `"CURT3: histórico insuficiente (10 fechamentos"`.
6. CA6, `test_poucas_datas_em_comum_da_sem_dado`: dois ativos de 31 fechamentos cada, um com as datas 0 a 30 e outro com as datas 9 a 39 (22 em comum). `pregoes` 0, `volatilidade_anual_pct` `None` e o aviso `"risco da carteira sem dado: 22 datas em comum, o mínimo é 31"`. Sem nenhum ativo com histórico, o aviso de "nenhum ativo".
7. CA7, `test_ibov_curto_e_cdi_fora_do_periodo`: a série A como ativo, um IBOV com 10 fechamentos e um CDI só com a data `"2025-12-31"`. `beta` e `retorno_ibov_pct` `None`, `retorno_cdi_pct` `None`, a volatilidade calculada e os dois avisos, do IBOV e do CDI.

### Fatia C3: histórico pelo MCP e servidor falso

Arquivos novos: `historicos.py` em `src/fluxo_carteira/` e `test_historicos.py` em `tests/`. Arquivo alterado: `tests/servidor_mcp_falso.py`.

Regras:

1. Constantes `PERIODO = "1y"` e `INDICE = "IBOV"`. `@dataclass(frozen=True) class HistoricosDoMercado` com `fechamentos: dict[str, dict[str, float]]`, `ibov: dict[str, float] | None`, `cdi: dict[str, float] | None` e `avisos: list[str]`.
2. `_fechamentos(dados) -> dict[str, float]`: de uma lista de dicionários, cada linha com `data` texto e `fechamento` número positivo (bool não vale, como em `cotacoes.py`) entra como `{data: float(fechamento)}`. Linha fora disso é pulada. Se `dados` não for lista, devolve `{}`.
3. `_taxas(dados) -> dict[str, float]`: o mesmo, com o campo `taxa_dia_pct` (número, bool não vale, zero e negativo valem).
4. `async def buscar_historicos(sessao: SessaoMCP, tickers: list[str]) -> HistoricosDoMercado`. Para cada ticker, em sequência, `await sessao.chamar("get_historical_prices", {"ticker": t, "periodo": PERIODO})`. Com `ErroMCP`, o aviso é `f"{t}: sem histórico de preços: {erro.mensagem}"`, e o ticker não entra em `fechamentos`. Com `TimeoutError`, o aviso é `f"{t}: o MCP não respondeu a tempo no histórico de preços"`. Com resposta, `fechamentos[t] = _fechamentos(resposta.dados)` e os `resposta.avisos` vão para os avisos.
5. O IBOV usa a mesma tool com `{"ticker": INDICE, "periodo": PERIODO}`. Erro: `f"IBOV: sem histórico: {erro.mensagem}"` e `ibov = None`. Tempo esgotado: `"IBOV: o MCP não respondeu a tempo"` e `None`. Resposta sem fechamento válido: `"IBOV: histórico vazio"` e `None`.
6. O CDI usa `await sessao.chamar("get_cdi_history", {"periodo": PERIODO})`. Erro: `f"CDI: sem série: {erro.mensagem}"` e `cdi = None`. Tempo esgotado: `"CDI: o MCP não respondeu a tempo"` e `None`. Resposta: `cdi = _taxas(resposta.dados)`, e vazio vira `None` com `"CDI: série vazia"`. Os `resposta.avisos` vão para os avisos.
7. No servidor falso, a tool `b3_finance-get_historical_prices` passa a ser `historico(ticker: str, periodo: str = "1mo")`. Com `periodo` diferente de `"1y"`, devolve os mesmos dois fechamentos de hoje. Com `"1y"`: `SEMH3` levanta `ValueError("Ticker SEMH3 não encontrado. Tentar de novo não adianta.")`, e qualquer outro (o `IBOV` inclusive) devolve 40 linhas, com `data` de `2026-01-01` em diante, um dia por linha, e `fechamento` partindo de 10,0 com o retorno da linha `i` igual a `PADRAO[(i + k) % 6]`, onde `k = sum(map(ord, ticker)) % 6` e `PADRAO = [0.01, -0.02, -0.015, 0.005, 0.0, 0.03]`, arredondado em 4 casas.
8. Tool nova no servidor falso: `b3_finance-get_cdi_history(periodo: str = "1y") -> dict`, que devolve `{"dados": [{"data": <as mesmas 40 datas>, "taxa_dia_pct": 0.05}], "avisos": []}`.

Testes (os de `buscar_historicos` usam uma sessão falsa, uma classe com `async def chamar(self, nome, argumentos)` que devolve `RespostaMCP` ou levanta conforme o caso, sem servidor):

1. `test_historicos_le_fechamentos_ibov_e_cdi`: a sessão falsa devolve duas linhas válidas e uma com `fechamento` `None` para `VALE3`, três linhas para `IBOV` e `{"dados": [{"data": "2026-01-02", "taxa_dia_pct": 0.05}], "avisos": []}`. Desembrulhado pelo cliente, o `dados` da sessão falsa já é a lista. Confere os dicionários e `avisos == []`. Confere também os argumentos de cada chamada, com `"periodo": "1y"`.
2. `test_ticker_sem_historico_vira_aviso_e_os_outros_seguem` (CA6): `SEMH3` levanta `ErroMCP` e `VALE3` responde. `"SEMH3" not in fechamentos` e um aviso começando com `"SEMH3: sem histórico de preços:"`.
3. `test_ibov_e_cdi_fora_viram_aviso` (CA7): o IBOV levanta `ErroMCP` e o CDI levanta `TimeoutError`. `ibov is None`, `cdi is None` e os dois avisos.
4. `test_linhas_invalidas_sao_puladas`: `_fechamentos` com `True`, `-1`, texto e linha sem `data` devolve só as linhas válidas. `_fechamentos("x") == {}`.
5. `test_servidor_falso_da_40_fechamentos_em_1y`: com o `ServidorMCPFalso` e o `ClienteMCP`, `get_historical_prices` de `VALE3` com `periodo` `1y` devolve 40 linhas, e `get_cdi_history` devolve 40 taxas. O `test_mcp_b3.py` continua passando sem mudança.

### Fatia C4: a seção do relatório

Arquivos alterados: `src/fluxo_carteira/relatorio.py` e `tests/test_relatorio.py`.

Regras:

1. `montar_relatorio` ganha dois parâmetros nomeados no fim: `concentracao: Concentracao | None = None` e `risco: RiscoDaCarteira | None = None`. Com os dois `None`, a saída não muda (o `SAIDA_ESPERADA` atual continua valendo). Com algum deles, a seção nova entra entre a seção de setores e a de análises, e os `risco.avisos` entram na lista de avisos, logo depois de `setores.avisos`.
2. Constante `AVISO_HISTORICO = "Números históricos do último ano, calculados com os pesos de hoje mantidos constantes no período. Descrevem como a carteira se comportou e não indicam resultado futuro."`
3. A seção é a junção, com uma linha em branco entre as partes, de:
   - `## Concentração e risco`
   - `AVISO_HISTORICO`
   - a concentração: `f"Índice de Herfindahl: {_numero(h, 3)}, equivalente a {_numero(n, 1)} posições de mesmo peso. As cinco maiores posições somam {_peso(c)} da carteira."`, ou `"Índice de Herfindahl: sem dado."` com `concentracao` `None` ou `herfindahl` `None`.
   - Se `risco` for `None` ou tiver `pregoes == 0`: `"Risco, correlação e comparação: sem dado (ver os avisos)."` e a seção para aí.
   - Senão, a tabela de medidas, com cabeçalho `["Medida", "Valor"]` e alinhamento `[":---", "---:"]`, e estas linhas na ordem: `Volatilidade anual` (`_peso`), `VaR 95% de um dia` (`f"{_peso(var_pct)} (perda de {_valor(var_valor)})"`), `Maior queda no período` (`_peso`), `Beta contra o IBOV` (`_numero(beta, 2)`), `Retorno da carteira com os pesos de hoje` (`_peso`), `Retorno do IBOV` (`_peso`) e `CDI acumulado` (`_peso`). Qualquer valor `None` vira `sem dado`, e no VaR a célula inteira vira `sem dado`.
   - `f"Correlação média entre os pares: {_numero(media, 2)}."` (ou `sem dado`), seguida, se houver pares, da tabela `["Par", "Correlação"]`, alinhamento `[":---", "---:"]`, com linhas `[f"{p.primeiro} e {p.segundo}", _numero(p.correlacao, 2)]`.
   - Se `contribuicao_pct` não for vazio, a tabela `["Ativo", "Peso considerado", "Contribuição ao risco"]`, alinhamento `[":---", "---:", "---:"]`, uma linha por ticker de `risco.tickers`: `[t, _peso(pesos_pct[t]), _peso(contribuicao_pct[t])]`.
   - `f"Período: {pregoes} pregões, de {dd/mm/aaaa da data_inicial} a {dd/mm/aaaa da data_final}, com {len(tickers)} ativos."`
4. `_peso` de número negativo sai com o sinal: `-3,5%`.

Teste de saída exata (CA8), `test_secao_de_concentracao_e_risco_exata`: `Concentracao(0.0837, 11.946, 44.21)` e um `RiscoDaCarteira` com `tickers ["VALE3", "ITUB4"]`, `pesos_pct {"VALE3": 65.0, "ITUB4": 35.0}`, `peso_excluido_pct 0.0`, `pregoes 30`, datas `"2026-01-01"` e `"2026-01-31"`, volatilidade 26,639354, VaR -2,0 e 200,0, drawdown -3,47, correlação média 0,4333, um par `ParCorrelacao("VALE3", "ITUB4", 0.4333)`, contribuições `{"VALE3": 66.666667, "ITUB4": 33.333333}`, beta 0,75, retornos 4,697143, 4,1 e 1,510926 e `avisos []`. O texto entre `## Pesos por setor ...` e `## Análise por ação` é exatamente:

```
## Concentração e risco

Números históricos do último ano, calculados para uma carteira hipotética que manteve os pesos de hoje durante todo o período indicado abaixo. Não são o resultado que o investidor obteve e não indicam resultado futuro.

Índice de Herfindahl: 0,084, equivalente a 11,9 posições de mesmo peso. As cinco maiores posições somam 44,2% da carteira.

| Medida | Valor |
| :--- | ---: |
| Volatilidade anual | 26,6% |
| VaR 95% de um dia (histórico) | -2,0% (R$ 200,00 sobre o valor considerado) |
| Maior queda no período | -3,5% |
| Beta contra o IBOV | 0,75 |
| Retorno hipotético com os pesos de hoje, com proventos | 4,7% |

No mesmo período, o IBOV variou 4,1% e o CDI acumulou 1,5%.

Correlação média entre os pares: 0,43. Os pares de correlação mais alta:

| Par | Correlação |
| :--- | ---: |
| VALE3 e ITUB4 | 0,43 |

Contribuição ao risco: a parte da volatilidade da carteira hipotética que vem de cada ativo, considerando o peso e a correlação com os outros. As contribuições somam 100%.

| Ativo | Peso considerado | Contribuição ao risco |
| :--- | ---: | ---: |
| VALE3 | 65,0% | 66,7% |
| ITUB4 | 35,0% | 33,3% |

Período: 30 pregões, de 01/01/2026 a 31/01/2026, com 2 ativos.
```

Revisão do `revisor-regulatorio` em 2026-12-10, aplicada pelo principal depois da fatia: o aviso histórico passou a dizer que a carteira é hipotética e que os números não são o resultado obtido pelo investidor; o retorno virou "Retorno hipotético com os pesos de hoje"; o IBOV e o CDI saíram da tabela para uma frase própria ("No mesmo período, o IBOV variou ... e o CDI acumulou ...", ou "ficou sem dado"), para não virarem régua de desempenho; o VaR virou "VaR 95% de um dia (histórico)", com o valor "sobre o valor considerado" no lugar de "perda de"; a frase sem risco virou "Risco, correlação, IBOV e CDI do período: sem dado (ver os avisos)."; e, com `peso_excluido_pct > 0`, a linha do período ganha "Os ativos fora do cálculo somam X% da carteira, e os pesos dos outros foram reescalados para somar 100%." Na revisão do relatório real da C6, o revisor pediu mais três coisas, também aplicadas: "com proventos" no rótulo do retorno (o `history` do yfinance 1.8.0 usa `auto_adjust=True`, e o MCP não muda isso), a frase "Os pares de correlação mais alta:" antes da tabela de pares e a frase `CONTRIBUICAO_EXPLICADA` antes da tabela de contribuição, para uma contribuição maior que o peso não parecer excesso a corrigir. O bloco acima já está na forma revisada.

Outros testes:

1. CA8, `test_secao_sem_risco_diz_sem_dado`: com a concentração e um `RiscoDaCarteira` de `pregoes` 0 e um aviso, a seção termina em `"Risco, correlação e comparação: sem dado (ver os avisos)."`, e o aviso aparece em `## Avisos`.
2. CA7, `test_beta_e_cdi_none_viram_sem_dado`: `beta`, `retorno_ibov_pct` e `retorno_cdi_pct` `None` dão `| Beta contra o IBOV | sem dado |`, `| Retorno do IBOV | sem dado |` e `| CDI acumulado | sem dado |`, e as outras linhas saem com número.
3. CA8, `test_secao_nova_nao_tem_linguagem_de_recomendacao`: `achar_recomendacao` sobre o relatório do teste de saída exata devolve `[]`, e `achar_recomendacao(AVISO_HISTORICO) == []`.

### Fatia C5: o grafo

Arquivos alterados: `src/fluxo_carteira/grafo.py` e `tests/test_grafo.py`.

Regras:

1. `EstadoCarteira` ganha `historicos: HistoricosDoMercado`, `concentracao: Concentracao` e `risco: RiscoDaCarteira`.
2. `coletar_mercado` chama `historicos = await buscar_historicos(sessao, tickers)` dentro da mesma sessão, depois dos setores, e devolve `"historicos": historicos`, com `historicos.avisos` somados aos avisos que ele já devolve.
3. `calcular_pesos` devolve também `"concentracao": concentracao(ativos)` e `"risco": risco_da_carteira(ativos, h.fechamentos, h.ibov, h.cdi)`, com `ativos` o mesmo resultado de `peso_por_ativo` e `h = estado["historicos"]`.
4. `montar_relatorio` passa `concentracao=estado.get("concentracao")` e `risco=estado.get("risco")`.
5. Teste que troca `relatorio.montar_relatorio` por um falso passa a aceitar `**kwargs` nesse falso.

Testes:

1. CA6, `test_grafo_traz_a_secao_de_risco`: o grafo com os dois servidores falsos e uma carteira com `VALE3`, `ITUB4` e `SEMH3` devolve um relatório com `## Concentração e risco`, `com 2 ativos`, a linha `| Beta contra o IBOV |` com número e um aviso começando com `"SEMH3: sem histórico de preços"`. A seção de análises continua com os três ativos.
2. Os testes de grafo que já existem continuam passando. Se algum confere a quantidade de chamadas MCP, ele ganha as chamadas novas (um histórico por ticker, o IBOV e o CDI).

### Fatia C6: execução real e documentos (principal)

1. Rodar `docker compose run --rm --build carteira python -m fluxo_carteira diagnosticar carteiras/exemplo.yaml` e conferir a seção com os 12 ativos, o IBOV e o CDI (CA9). Um teste de evidência em `tests/test_execucao_real.py` cita a sessão, no molde do teste da fase 3.
2. `revisor-regulatorio` sobre a seção real.
3. Documentos: spec e plano como implementados, a nota "Feito em" na fase 4 do plano das fases, AGENTS (estado e estrutura), README e a memória pela `curar-memoria`.
