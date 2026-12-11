"""Fechamentos de cada ativo, do IBOV e taxas diárias do CDI, lidos do MCP B3 pelo gateway.

Um ativo sem histórico vira aviso e fica de fora da série, e a busca segue. O IBOV e o CDI indisponíveis
viram `None` com aviso, e quem usa a série decide o que sai como "sem dado".
"""

from dataclasses import dataclass
from typing import Any

from fluxo_carteira.mcp_b3 import ErroMCP, SessaoMCP

PERIODO = "1y"
INDICE = "IBOV"


@dataclass(frozen=True)
class HistoricosDoMercado:
    fechamentos: dict[str, dict[str, float]]
    ibov: dict[str, float] | None
    cdi: dict[str, float] | None
    avisos: list[str]


def _serie(dados: Any, campo: str, so_positivos: bool) -> dict[str, float]:
    """Linhas com `data` texto e `campo` número, indexadas pela data. Linha fora disso é pulada."""
    if not isinstance(dados, list):
        return {}
    achados: dict[str, float] = {}
    for linha in dados:
        if not isinstance(linha, dict):
            continue
        data = linha.get("data")
        valor = linha.get(campo)
        # bool é subclasse de int em Python, então `True` passaria como 1.0 sem esta barreira.
        if not isinstance(data, str) or isinstance(valor, bool) or not isinstance(valor, (int, float)):
            continue
        if so_positivos and not valor > 0:
            continue
        achados[data] = float(valor)
    return achados


def _fechamentos(dados: Any) -> dict[str, float]:
    return _serie(dados, "fechamento", so_positivos=True)


def _taxas(dados: Any) -> dict[str, float]:
    # Taxa de zero ou negativa é dado real do CDI, por isso só o tipo é conferido.
    return _serie(dados, "taxa_dia_pct", so_positivos=False)


async def _buscar_ibov(sessao: SessaoMCP, avisos: list[str]) -> dict[str, float] | None:
    try:
        resposta = await sessao.chamar("get_historical_prices", {"ticker": INDICE, "periodo": PERIODO})
    except ErroMCP as erro:
        avisos.append(f"IBOV: sem histórico: {erro.mensagem}")
        return None
    except TimeoutError:
        avisos.append("IBOV: o MCP não respondeu a tempo")
        return None
    avisos.extend(resposta.avisos)
    serie = _fechamentos(resposta.dados)
    if not serie:
        avisos.append("IBOV: histórico vazio")
        return None
    return serie


async def _buscar_cdi(sessao: SessaoMCP, avisos: list[str]) -> dict[str, float] | None:
    try:
        resposta = await sessao.chamar("get_cdi_history", {"periodo": PERIODO})
    except ErroMCP as erro:
        avisos.append(f"CDI: sem série: {erro.mensagem}")
        return None
    except TimeoutError:
        avisos.append("CDI: o MCP não respondeu a tempo")
        return None
    avisos.extend(resposta.avisos)
    serie = _taxas(resposta.dados)
    if not serie:
        avisos.append("CDI: série vazia")
        return None
    return serie


async def buscar_historicos(sessao: SessaoMCP, tickers: list[str]) -> HistoricosDoMercado:
    """Busca em sequência o histórico de cada ticker, o IBOV e o CDI, na mesma sessão."""
    avisos: list[str] = []
    fechamentos: dict[str, dict[str, float]] = {}
    for ticker in tickers:
        try:
            resposta = await sessao.chamar("get_historical_prices", {"ticker": ticker, "periodo": PERIODO})
        except ErroMCP as erro:
            avisos.append(f"{ticker}: sem histórico de preços: {erro.mensagem}")
            continue
        except TimeoutError:
            avisos.append(f"{ticker}: o MCP não respondeu a tempo no histórico de preços")
            continue
        fechamentos[ticker] = _fechamentos(resposta.dados)
        avisos.extend(resposta.avisos)
    ibov = await _buscar_ibov(sessao, avisos)
    cdi = await _buscar_cdi(sessao, avisos)
    return HistoricosDoMercado(fechamentos, ibov, cdi, avisos)
