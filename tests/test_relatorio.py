"""Testes do relatório da carteira: função pura, sem rede, sem relógio e sem LLM."""

from dataclasses import replace

from fluxo_carteira.a2a_b3 import ResultadoAnalise
from fluxo_carteira.comparacao import diferenca_de_pesos, restricoes_violadas
from fluxo_carteira.linguagem import achar_recomendacao
from fluxo_carteira.memoria import ContextoDeMemoria, RegistroDiagnostico
from fluxo_carteira.metricas import Concentracao, ParCorrelacao, RiscoDaCarteira
from fluxo_carteira.modelos import Carteira, PerfilInvestidor, Posicao, Restricao, Tese
from fluxo_carteira.pesos import peso_por_ativo, peso_por_setor
from fluxo_carteira.relatorio import (
    AVISO_FIXO,
    AVISO_HISTORICO,
    OMITIDO,
    montar_relatorio,
)

COTACOES = {"VALE3": 65.0, "ITUB4": 35.0}
SETORES = {"VALE3": "Materiais Básicos", "ITUB4": "Serviços Financeiros"}

PESOS_ANTERIORES = {"VALE3": 59.5, "ITUB4": 40.5, "CMIG4": 2.0}
PESOS_SETORES_ANTERIORES = {"Materiais Básicos": 59.5, "Serviços Financeiros": 40.5}

BLOCO_DIFERENCA = """## Desde o último diagnóstico

Comparado com o diagnóstico de 03/12/2026.

| Ativo | Antes | Agora | Diferença |
| :--- | ---: | ---: | ---: |
| CMIG4 | 2,0% | - | - |
| ITUB4 | 40,5% | 35,0% | -5,5 p.p. |
| VALE3 | 59,5% | 65,0% | +5,5 p.p. |

| Setor | Antes | Agora | Diferença |
| :--- | ---: | ---: | ---: |
| Materiais Básicos | 59,5% | 65,0% | +5,5 p.p. |
| Serviços Financeiros | 40,5% | 35,0% | -5,5 p.p. |"""

BLOCO_RESTRICOES = """## Restrições declaradas

- sem estatais: VALE3 na carteira.
- sem bancos: nenhuma posição da carteira."""

BLOCO_TESES = """## Teses declaradas

- VALE3: "Minério em alta."
- ITUB4: "Dividend pagador." Dividend yield: 4,1% no diagnóstico anterior, 4,3% agora."""

BLOCO_PRIMEIRO_DIAGNOSTICO = """## Desde o último diagnóstico

Este é o primeiro diagnóstico gravado para este investidor."""

CONCENTRACAO = Concentracao(0.0837, 11.946, 44.21)

SECAO_RISCO_ESPERADA = """## Concentração e risco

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

Período: 30 pregões, de 01/01/2026 a 31/01/2026, com 2 ativos."""

SAIDA_ESPERADA = """[Diagnóstico da Carteira]

Este texto é um diagnóstico dos pesos e dos limites declarados pelo investidor e das análises de cada ação, geradas por um pipeline automatizado. A comparação com os limites descreve a carteira e não indica operação. Não é recomendação de compra, venda ou manutenção de valor mobiliário.

## Pesos por ativo

| Ativo | Quantidade | Valor | Peso | Situação |
| :--- | ---: | ---: | ---: | :--- |
| VALE3 | 100 | R$ 6.500,00 | 65,0% | acima do limite em 50,0 p.p. |
| ITUB4 | 100 | R$ 3.500,00 | 35,0% | acima do limite em 20,0 p.p. |

Valor total considerado: R$ 10.000,00. Limite declarado por ativo: 15,0%.

## Pesos por setor

| Setor | Ativos | Valor | Peso | Situação |
| :--- | :--- | ---: | ---: | :--- |
| Materiais Básicos | VALE3 | R$ 6.500,00 | 65,0% | acima do limite em 35,0 p.p. |
| Serviços Financeiros | ITUB4 | R$ 3.500,00 | 35,0% | acima do limite em 5,0 p.p. |

Limite declarado por setor: 30,0%.

## Análise por ação

### VALE3

Resumo: Resumo

Riscos:
- liquidez

### ITUB4

análise indisponível: falhou

## Avisos

- ITUB4: análise falhou: Erro ao analisar ITUB4: RuntimeError
"""


def _carteira(limite_ativo_pct=15.0, limite_setor_pct=30.0) -> Carteira:
    return Carteira(
        perfil=PerfilInvestidor(
            investidor_id="teste",
            limite_ativo_pct=limite_ativo_pct,
            limite_setor_pct=limite_setor_pct,
        ),
        posicoes=[Posicao(ticker="VALE3", quantidade=100), Posicao(ticker="ITUB4", quantidade=100)],
    )


def _analises_base() -> dict[str, ResultadoAnalise]:
    return {
        "VALE3": ResultadoAnalise("VALE3", "concluida", "# Análise", {"resumo": "Resumo", "riscos": ["liquidez"]}, None),
        "ITUB4": ResultadoAnalise("ITUB4", "falhou", "", None, "Erro ao analisar ITUB4: RuntimeError"),
    }


def _risco(**mudancas) -> RiscoDaCarteira:
    base = RiscoDaCarteira(
        tickers=["VALE3", "ITUB4"],
        pesos_pct={"VALE3": 65.0, "ITUB4": 35.0},
        peso_excluido_pct=0.0,
        pregoes=30,
        data_inicial="2026-01-01",
        data_final="2026-01-31",
        volatilidade_anual_pct=26.639354,
        var95_dia_pct=-2.0,
        var95_dia_valor=200.0,
        drawdown_max_pct=-3.47,
        correlacao_media=0.4333,
        pares_mais_correlacionados=[ParCorrelacao("VALE3", "ITUB4", 0.4333)],
        contribuicao_pct={"VALE3": 66.666667, "ITUB4": 33.333333},
        beta=0.75,
        retorno_carteira_pct=4.697143,
        retorno_ibov_pct=4.1,
        retorno_cdi_pct=1.510926,
        avisos=[],
    )
    return replace(base, **mudancas)


def _relatorio(
    carteira: Carteira | None = None,
    cotacoes: dict[str, float | None] = COTACOES,
    analises: dict[str, ResultadoAnalise] | None = None,
    avisos: list[str] | None = None,
    concentracao: Concentracao | None = None,
    risco: RiscoDaCarteira | None = None,
    memoria: ContextoDeMemoria | None = None,
) -> str:
    carteira = carteira or _carteira()
    limite_ativo = carteira.perfil.limite_ativo_pct
    limite_setor = carteira.perfil.limite_setor_pct
    ativos = peso_por_ativo(carteira.posicoes, cotacoes, limite_ativo)
    setores = peso_por_setor(carteira.posicoes, cotacoes, SETORES, limite_setor)
    if analises is None:
        analises = _analises_base()
    if avisos is None:
        avisos = ["ITUB4: análise falhou: Erro ao analisar ITUB4: RuntimeError"]
    return montar_relatorio(
        carteira,
        ativos,
        setores,
        analises,
        avisos,
        concentracao=concentracao,
        risco=risco,
        memoria=memoria,
    )


def _memoria() -> ContextoDeMemoria:
    restricoes = [
        Restricao(nome="sem estatais", tickers=["BBAS3", "VALE3"]),
        Restricao(nome="sem bancos", tickers=["BBDC4"]),
    ]
    teses = [
        Tese(ticker="VALE3", texto="Minério em alta."),
        Tese(ticker="ITUB4", texto="Dividend pagador.", indicador="dividend_yield"),
    ]
    anterior = RegistroDiagnostico(
        data="2026-12-03",
        sessao=None,
        pesos_ativos=PESOS_ANTERIORES,
        pesos_setores=PESOS_SETORES_ANTERIORES,
        indicadores={"ITUB4": {"dividend_yield": 4.1}},
    )
    return ContextoDeMemoria(
        anterior=anterior,
        diferencas_ativos=diferenca_de_pesos(PESOS_ANTERIORES, {"VALE3": 65.0, "ITUB4": 35.0}),
        diferencas_setores=diferenca_de_pesos(
            PESOS_SETORES_ANTERIORES, {"Materiais Básicos": 65.0, "Serviços Financeiros": 35.0}
        ),
        violacoes=restricoes_violadas(["VALE3", "ITUB4"], restricoes),
        teses=teses,
        indicadores_agora={"ITUB4": {"dividend_yield": 4.3}},
    )


SAIDA_COM_MEMORIA = SAIDA_ESPERADA.replace(
    "## Análise por ação",
    BLOCO_DIFERENCA + "\n\n" + BLOCO_RESTRICOES + "\n\n" + BLOCO_TESES + "\n\n## Análise por ação",
)


# cobre: 2026-12-10-memoria-da-carteira CA1
def test_saida_com_memoria_exata():
    assert _relatorio(memoria=_memoria()) == SAIDA_COM_MEMORIA


# cobre: 2026-12-10-memoria-da-carteira CA1
def test_diferenca_desde_o_ultimo_diagnostico_exata():
    texto = _relatorio(memoria=_memoria())
    assert BLOCO_DIFERENCA + "\n\n## Restrições declaradas" in texto


# cobre: 2026-12-10-memoria-da-carteira CA2
def test_restricoes_declaradas_exatas():
    texto = _relatorio(memoria=_memoria())
    assert BLOCO_RESTRICOES + "\n\n## Teses declaradas" in texto


# cobre: 2026-12-10-memoria-da-carteira CA3
def test_teses_declaradas_exatas():
    texto = _relatorio(memoria=_memoria())
    assert BLOCO_TESES + "\n\n## Análise por ação" in texto


def test_primeiro_diagnostico_gravado():
    sem_anterior = ContextoDeMemoria(
        anterior=None,
        diferencas_ativos=[],
        diferencas_setores=[],
        violacoes=[],
        teses=[],
        indicadores_agora={},
    )
    texto = _relatorio(memoria=sem_anterior)
    assert BLOCO_PRIMEIRO_DIAGNOSTICO + "\n\n## Análise por ação" in texto
    assert "## Restrições declaradas" not in texto
    assert "## Teses declaradas" not in texto


def test_secoes_de_memoria_nao_tem_linguagem_de_recomendacao():
    assert achar_recomendacao(_relatorio(memoria=_memoria())) == []


# cobre: 2026-11-16-carteira-diagnostico CA5
def test_saida_exata_do_relatorio():
    assert _relatorio() == SAIDA_ESPERADA


# cobre: 2026-11-16-carteira-diagnostico CA5
def test_limites_nao_declarados_aparecem_como_nao_declarado():
    texto = _relatorio(carteira=_carteira(limite_ativo_pct=None, limite_setor_pct=None))
    assert "limite não declarado" in texto
    assert "Limite declarado por ativo: não declarado." in texto
    assert "Limite declarado por setor: não declarado." in texto
    assert "acima do limite" not in texto
    assert "abaixo do limite" not in texto


# cobre: 2026-11-16-carteira-diagnostico CA5
def test_posicao_sem_cotacao_mostra_sem_dado_e_aviso():
    texto = _relatorio(cotacoes={"VALE3": 65.0})
    assert "| ITUB4 | 100 | sem dado | sem dado | sem cotação |" in texto
    secao_avisos = texto.split("## Avisos")[1]
    assert "ITUB4: sem cotação, fora do cálculo dos pesos" in secao_avisos


# cobre: 2026-11-16-carteira-diagnostico CA7
def test_ativo_sem_analise_fica_indisponivel_e_os_outros_saem_completos():
    analises = {"VALE3": _analises_base()["VALE3"]}
    texto = _relatorio(analises=analises)
    assert "### ITUB4\n\nanálise indisponível: sem resultado" in texto
    assert "### VALE3\n\nResumo: Resumo\n\nRiscos:\n- liquidez" in texto


# cobre: 2026-11-16-carteira-diagnostico CA6
def test_linguagem_de_recomendacao_nas_analises_e_omitida():
    analises = {
        "VALE3": ResultadoAnalise("VALE3", "concluida", "", {"resumo": "Recomendo comprar no próximo trimestre."}, None),
        "ITUB4": ResultadoAnalise("ITUB4", "concluida", "", {"diagnostico": "Projeção com preço-alvo de R$ 80."}, None),
    }
    texto = _relatorio(analises=analises, avisos=[])
    assert texto.count(OMITIDO) == 2
    assert "Recomendo comprar" not in texto
    assert "preço-alvo de R$ 80" not in texto
    secao_avisos = texto.split("## Avisos")[1]
    assert "- VALE3: texto da análise omitido por linguagem de recomendação" in secao_avisos
    assert "- ITUB4: texto da análise omitido por linguagem de recomendação" in secao_avisos
    assert achar_recomendacao(texto) == []
    assert achar_recomendacao(AVISO_FIXO) == []


# cobre: 2026-11-16-carteira-diagnostico CA6
def test_aviso_de_fora_com_recomendacao_sai_omitido():
    texto = _relatorio(avisos=["FALH3: análise falhou: recomendo vender"])
    secao_avisos = texto.split("## Avisos")[1]
    assert "- FALH3: aviso omitido por linguagem de recomendação" in secao_avisos
    assert "recomendo vender" not in texto
    assert achar_recomendacao(texto) == []


# cobre: 2026-11-16-carteira-diagnostico CA6
def test_avisos_omitidos_mantem_o_ticker_e_o_limpo_fica():
    avisos = [
        "VALE3: compre já",
        "ITUB4: recomendo vender",
        "Fonte parcial: recomendo comprar",
        "PETR4: sem cotação, fora do cálculo dos pesos",
    ]
    texto = _relatorio(avisos=avisos)
    secao_avisos = texto.split("## Avisos")[1]
    assert "- VALE3: aviso omitido por linguagem de recomendação" in secao_avisos
    assert "- ITUB4: aviso omitido por linguagem de recomendação" in secao_avisos
    assert "\n- aviso omitido por linguagem de recomendação" in secao_avisos
    assert "- PETR4: sem cotação, fora do cálculo dos pesos" in secao_avisos
    assert "compre já" not in texto
    assert achar_recomendacao(texto) == []


# cobre: 2026-11-16-carteira-diagnostico CA7
def test_concluida_sem_relatorio_ou_com_dict_vazio_mostra_o_markdown():
    analises = {
        "VALE3": ResultadoAnalise("VALE3", "concluida", "  # Análise do VALE3  ", None, None),
        "ITUB4": ResultadoAnalise("ITUB4", "concluida", "# Análise do ITUB4", {}, None),
    }
    texto = _relatorio(analises=analises, avisos=[])
    assert "### VALE3\n\n# Análise do VALE3\n" in texto
    assert "### ITUB4\n\n# Análise do ITUB4\n" in texto


def test_consolidacao_que_falhou_no_pipeline_nao_vaza_o_erro_bruto():
    markdown = (
        "# TOTS3\n\n> Não foi possível consolidar o relatório; seguem as respostas dos agentes.\n\n"
        "## YFinance\nErro: OpenAIRateLimitError: Error code: 429 - Passed model=gemini-flash. "
        "cooldown_list=['eb43951acf22ab76']\n"
    )
    analises = {"VALE3": ResultadoAnalise("VALE3", "concluida", markdown, None, None)}
    texto = _relatorio(analises=analises, avisos=[])
    assert "### VALE3\n\nanálise indisponível: o pipeline não consolidou o relatório\n" in texto
    assert "cooldown_list" not in texto
    assert "gemini-flash" not in texto


# cobre: 2026-11-16-carteira-diagnostico CA7
def test_concluida_sem_blocos_e_sem_markdown_fica_indisponivel():
    analises = {"VALE3": ResultadoAnalise("VALE3", "concluida", "   ", {"resumo": ""}, None)}
    texto = _relatorio(analises=analises, avisos=[])
    assert "### VALE3\n\nanálise indisponível: resposta vazia\n" in texto


# cobre: 2026-12-09-metricas-da-carteira CA8
def test_secao_de_concentracao_e_risco_exata():
    texto = _relatorio(concentracao=CONCENTRACAO, risco=_risco())
    assert "Limite declarado por setor: 30,0%.\n\n" + SECAO_RISCO_ESPERADA + "\n\n## Análise por ação" in texto
    assert texto.index("## Pesos por setor") < texto.index("## Concentração e risco") < texto.index("## Análise por ação")


# cobre: 2026-12-09-metricas-da-carteira CA8
def test_secao_sem_risco_diz_sem_dado():
    aviso = "VALE3: histórico insuficiente (5 fechamentos, mínimo de 31), fora do cálculo de risco"
    texto = _relatorio(concentracao=CONCENTRACAO, risco=_risco(pregoes=0, avisos=[aviso]))
    assert "Risco, correlação, IBOV e CDI do período: sem dado (ver os avisos).\n\n## Análise por ação" in texto
    secao_avisos = texto.split("## Avisos")[1]
    assert f"- {aviso}" in secao_avisos


# cobre: 2026-12-09-metricas-da-carteira CA7
def test_beta_e_cdi_none_viram_sem_dado():
    texto = _relatorio(
        concentracao=CONCENTRACAO,
        risco=_risco(beta=None, retorno_ibov_pct=None, retorno_cdi_pct=None),
    )
    assert "| Beta contra o IBOV | sem dado |" in texto
    assert "No mesmo período, o IBOV ficou sem dado e o CDI ficou sem dado." in texto
    assert "| Volatilidade anual | 26,6% |" in texto
    assert "| Retorno hipotético com os pesos de hoje, com proventos | 4,7% |" in texto


# cobre: 2026-12-09-metricas-da-carteira CA6
def test_peso_excluido_aparece_no_periodo():
    texto = _relatorio(concentracao=CONCENTRACAO, risco=_risco(peso_excluido_pct=12.5))
    assert (
        "com 2 ativos. Os ativos fora do cálculo somam 12,5% da carteira, e os pesos dos outros "
        "foram reescalados para somar 100%." in texto
    )
    assert "Os ativos fora do cálculo" not in _relatorio(concentracao=CONCENTRACAO, risco=_risco())


# cobre: 2026-12-09-metricas-da-carteira CA8
def test_secao_nova_nao_tem_linguagem_de_recomendacao():
    texto = _relatorio(concentracao=CONCENTRACAO, risco=_risco())
    assert achar_recomendacao(texto) == []
    assert achar_recomendacao(AVISO_HISTORICO) == []


def test_duas_chamadas_com_a_mesma_entrada_devolvem_o_mesmo_texto():
    primeira = _relatorio()
    segunda = _relatorio()
    assert primeira == segunda
    for proibido in (chr(0x2014), chr(0x2013), chr(0x2713), chr(0x2717)):
        assert proibido not in primeira


def test_tese_de_conversa_sai_depois_das_declaradas_no_yaml():
    memoria = replace(
        _memoria(),
        teses_conversa=[{"texto": "Vou manter a EGIE3 pelos dividendos.", "data": "2026-12-10"}],
    )

    texto = _relatorio(memoria=memoria)

    assert (
        '## Teses declaradas\n\n- VALE3: "Minério em alta."\n'
        '- ITUB4: "Dividend pagador." Dividend yield: 4,1% no diagnóstico anterior, 4,3% agora.\n'
        '- registrada a partir da conversa de 10/12/2026: Vou manter a EGIE3 pelos dividendos.\n\n## Análise por ação'
    ) in texto


def test_so_tese_de_conversa_abre_a_secao_de_teses():
    memoria = ContextoDeMemoria(
        anterior=None,
        diferencas_ativos=[],
        diferencas_setores=[],
        violacoes=[],
        teses=[],
        indicadores_agora={},
        teses_conversa=[{"texto": "Vou manter a EGIE3 pelos dividendos.", "data": "2026-12-10"}],
    )

    texto = _relatorio(memoria=memoria)

    assert (
        '## Teses declaradas\n\n- registrada a partir da conversa de 10/12/2026: Vou manter a EGIE3 pelos dividendos.'
        "\n\n## Análise por ação"
    ) in texto


def test_tese_de_conversa_com_recomendacao_sai_omitida():
    from fluxo_carteira.relatorio import TESE_DE_CONVERSA_OMITIDA, _linha_de_conversa

    linha = _linha_de_conversa({"texto": "Recomendo vender VALE3 se cair.", "data": "2026-12-10"})
    assert linha == f"- registrada a partir da conversa de 10/12/2026: {TESE_DE_CONVERSA_OMITIDA}"

