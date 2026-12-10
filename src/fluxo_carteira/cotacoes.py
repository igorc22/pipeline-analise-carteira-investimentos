"""Cotação de cada ativo, lida de `get_stock_quote` do MCP B3 pelo gateway. O preço vem em `preco_atual`.

Ativo cuja cotação não chega ou não faz sentido vem com preço `None` e um aviso, e a carteira segue.
"""

from dataclasses import dataclass, field
from typing import Any

from fluxo_carteira.mcp_b3 import ErroMCP, SessaoMCP


@dataclass(frozen=True)
class CotacaoDoAtivo:
    ticker: str
    preco: float | None
    avisos: list[str] = field(default_factory=list)


def _preco_valido(dados: Any) -> float | None:
    """O `preco_atual` como float, ou None se faltar, não for número positivo ou a resposta não for dicionário."""
    if not isinstance(dados, dict):
        return None
    valor = dados.get("preco_atual")
    # bool é subclasse de int em Python, então `True` passaria como preço 1.0 sem esta barreira.
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not valor > 0:
        return None
    return float(valor)


async def buscar_cotacoes(sessao: SessaoMCP, tickers: list[str]) -> dict[str, CotacaoDoAtivo]:
    """Chama `get_stock_quote` de cada ticker, em sequência, na sessão recebida."""
    achados: dict[str, CotacaoDoAtivo] = {}
    for ticker in tickers:
        try:
            resposta = await sessao.chamar("get_stock_quote", {"ticker": ticker})
        except ErroMCP as erro:
            achados[ticker] = CotacaoDoAtivo(ticker, None, [f"{ticker}: {erro.mensagem}"])
            continue
        except TimeoutError:
            achados[ticker] = CotacaoDoAtivo(ticker, None, [f"{ticker}: o MCP não respondeu a tempo"])
            continue
        preco = _preco_valido(resposta.dados)
        avisos = list(resposta.avisos)
        if preco is None:
            avisos.append(f"{ticker}: preço inválido na resposta do MCP")
        achados[ticker] = CotacaoDoAtivo(ticker, preco, avisos)
    return achados
