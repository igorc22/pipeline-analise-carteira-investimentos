"""Métricas da carteira inteira em funções puras, sem rede: entram como argumento o resultado de pesos."""

import math
import statistics
from dataclasses import dataclass, field

from fluxo_carteira.pesos import ResultadoAtivos

MINIMO_FECHAMENTOS = 31
PREGOES_NO_ANO = 252
MAXIMO_PARES = 5
# Variância abaixo disso é ruído de ponto flutuante: a carteira não tem risco a repartir.
_RUIDO = 1e-24


@dataclass(frozen=True)
class Concentracao:
    herfindahl: float | None
    posicoes_efetivas: float | None
    cinco_maiores_pct: float | None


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
    avisos: list[str] = field(default_factory=list)


def concentracao(ativos: ResultadoAtivos) -> Concentracao:
    """Índice de Herfindahl, posições efetivas e peso das cinco maiores posições, todos com None sem peso."""
    pesos = sorted((i.peso_pct for i in ativos.itens if i.peso_pct is not None), reverse=True)
    if not pesos:
        return Concentracao(None, None, None)
    herfindahl = sum((p / 100) ** 2 for p in pesos)
    return Concentracao(herfindahl, 1 / herfindahl, sum(pesos[:5]))


def _retornos(serie: dict[str, float], datas: list[str]) -> list[float]:
    """Retorno simples de cada pregão entre as datas em comum, da segunda em diante."""
    return [serie[datas[k]] / serie[datas[k - 1]] - 1 for k in range(1, len(datas))]


def _curva(retornos: list[float]) -> list[float]:
    """Valor de uma unidade investida, começando em 1,0."""
    curva = [1.0]
    for x in retornos:
        curva.append(curva[-1] * (1 + x))
    return curva


def _drawdown_max_pct(curva: list[float]) -> float:
    """Maior queda do pico até o fundo, em percentual e negativa (0 se a curva só sobe)."""
    pico = curva[0]
    queda = 0.0
    for valor in curva:
        pico = max(pico, valor)
        queda = min(queda, (valor - pico) / pico)
    return queda * 100


def _contribuicao_pct(tickers: list[str], pesos: dict[str, float], retornos: dict[str, list[float]]) -> dict[str, float]:
    """Parcela de cada ativo na variância da carteira, em percentual e somando 100 quando há variância."""
    w = [pesos[t] for t in tickers]
    n = len(tickers)
    cov = [[statistics.covariance(retornos[tickers[i]], retornos[tickers[j]]) for j in range(n)] for i in range(n)]
    var_p = sum(w[i] * w[j] * cov[i][j] for i in range(n) for j in range(n))
    if var_p <= _RUIDO:
        return {}
    return {
        tickers[i]: w[i] * sum(w[j] * cov[i][j] for j in range(n)) / var_p * 100 for i in range(n)
    }


def _pares_correlacao(tickers: list[str], retornos: dict[str, list[float]]) -> list[ParCorrelacao]:
    """Correlação de cada par de ativos, deixando de fora o par com série constante."""
    pares = []
    for i, ti in enumerate(tickers):
        for tj in tickers[i + 1 :]:
            try:
                correlacao = statistics.correlation(retornos[ti], retornos[tj])
            except statistics.StatisticsError:
                continue
            pares.append(ParCorrelacao(ti, tj, correlacao))
    return pares


def _sem_dado(peso_excluido_pct: float, avisos: list[str]) -> RiscoDaCarteira:
    """Resultado de risco sem métrica, para quando não há histórico suficiente para calcular."""
    return RiscoDaCarteira(
        tickers=[],
        pesos_pct={},
        peso_excluido_pct=peso_excluido_pct,
        pregoes=0,
        data_inicial=None,
        data_final=None,
        volatilidade_anual_pct=None,
        var95_dia_pct=None,
        var95_dia_valor=None,
        drawdown_max_pct=None,
        correlacao_media=None,
        pares_mais_correlacionados=[],
        contribuicao_pct={},
        beta=None,
        retorno_carteira_pct=None,
        retorno_ibov_pct=None,
        retorno_cdi_pct=None,
        avisos=avisos,
    )


def risco_da_carteira(
    ativos: ResultadoAtivos,
    fechamentos: dict[str, dict[str, float]],
    ibov: dict[str, float] | None,
    cdi: dict[str, float] | None,
) -> RiscoDaCarteira:
    """Volatilidade, VaR, drawdown, correlação, contribuição e beta da carteira, com as datas em comum."""
    avisos: list[str] = []
    peso_excluido_pct = 0.0
    candidatos = []
    for item in ativos.itens:
        if item.peso_pct is None:
            continue
        n = len(fechamentos.get(item.ticker, {}))
        if n < MINIMO_FECHAMENTOS:
            avisos.append(
                f"{item.ticker}: histórico insuficiente ({n} fechamentos, mínimo de {MINIMO_FECHAMENTOS}), "
                "fora do cálculo de risco"
            )
            peso_excluido_pct += item.peso_pct
        else:
            candidatos.append(item)

    usa_ibov = False
    if ibov is not None:
        if len(ibov) >= MINIMO_FECHAMENTOS:
            usa_ibov = True
        else:
            avisos.append(
                f"IBOV: histórico insuficiente ({len(ibov)} fechamentos, mínimo de {MINIMO_FECHAMENTOS}), "
                "beta e retorno do IBOV fora do relatório"
            )

    if not candidatos:
        avisos.append("risco da carteira sem dado: nenhum ativo com histórico suficiente")
        return _sem_dado(peso_excluido_pct, avisos)

    conjuntos = [set(fechamentos[i.ticker]) for i in candidatos]
    if usa_ibov:
        conjuntos.append(set(ibov))
    datas = sorted(set.intersection(*conjuntos))
    if len(datas) < MINIMO_FECHAMENTOS:
        avisos.append(
            f"risco da carteira sem dado: {len(datas)} datas em comum, o mínimo é {MINIMO_FECHAMENTOS}"
        )
        return _sem_dado(peso_excluido_pct, avisos)

    tickers = [i.ticker for i in candidatos]
    total_pct = sum(i.peso_pct for i in candidatos)
    pesos_pct = {i.ticker: i.peso_pct / total_pct * 100 for i in candidatos}
    w = {t: p / 100 for t, p in pesos_pct.items()}
    retornos = {t: _retornos(fechamentos[t], datas) for t in tickers}
    rp = [sum(w[t] * retornos[t][k] for t in tickers) for k in range(len(datas) - 1)]

    volatilidade_anual_pct = statistics.stdev(rp) * math.sqrt(PREGOES_NO_ANO) * 100
    var95_dia_pct = statistics.quantiles(rp, n=20, method="inclusive")[0] * 100
    valor_considerado = sum(i.valor for i in candidatos if i.valor is not None)
    var95_dia_valor = -var95_dia_pct / 100 * valor_considerado

    curva = _curva(rp)
    pares = _pares_correlacao(tickers, retornos)
    correlacao_media = statistics.fmean(p.correlacao for p in pares) if pares else None
    mais_correlacionados = sorted(pares, key=lambda p: p.correlacao, reverse=True)[:MAXIMO_PARES]

    beta = None
    retorno_ibov_pct = None
    if usa_ibov:
        ri = _retornos(ibov, datas)
        if statistics.variance(ri) > _RUIDO:
            beta = statistics.covariance(rp, ri) / statistics.variance(ri)
        retorno_ibov_pct = (ibov[datas[-1]] / ibov[datas[0]] - 1) * 100

    retorno_cdi_pct = None
    if cdi is not None:
        taxas = [cdi[d] for d in sorted(cdi) if datas[0] < d <= datas[-1]]
        if taxas:
            produto = 1.0
            for taxa in taxas:
                produto *= 1 + taxa / 100
            retorno_cdi_pct = (produto - 1) * 100
        else:
            avisos.append("CDI: sem taxa no período do histórico, retorno do CDI fora do relatório")

    return RiscoDaCarteira(
        tickers=tickers,
        pesos_pct=pesos_pct,
        peso_excluido_pct=peso_excluido_pct,
        pregoes=len(rp),
        data_inicial=datas[0],
        data_final=datas[-1],
        volatilidade_anual_pct=volatilidade_anual_pct,
        var95_dia_pct=var95_dia_pct,
        var95_dia_valor=var95_dia_valor,
        drawdown_max_pct=_drawdown_max_pct(curva),
        correlacao_media=correlacao_media,
        pares_mais_correlacionados=mais_correlacionados,
        contribuicao_pct=_contribuicao_pct(tickers, w, retornos),
        beta=beta,
        retorno_carteira_pct=(curva[-1] - 1) * 100,
        retorno_ibov_pct=retorno_ibov_pct,
        retorno_cdi_pct=retorno_cdi_pct,
        avisos=avisos,
    )
