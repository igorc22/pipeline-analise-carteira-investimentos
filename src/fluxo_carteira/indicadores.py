"""Indicadores que as teses da carteira acompanham, lidos de `get_fundamental_data` do MCP B3 pelo gateway.

Um ticker com indicador indisponível vira aviso e fica sem valor, e a busca segue para os outros.
"""

from typing import Any

from fluxo_carteira.mcp_b3 import ErroMCP, SessaoMCP
from fluxo_carteira.modelos import INDICADORES_DE_TESE, Tese


def _numero(valor: Any) -> float | None:
    # bool é subclasse de int em Python, então `True` passaria como 1.0 sem esta barreira.
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    return float(valor)


async def buscar_indicadores(
    sessao: SessaoMCP, teses: list[Tese]
) -> tuple[dict[str, dict[str, float]], list[str]]:
    """Valores de ticker → indicador do YAML, e os avisos. Uma chamada por ticker, mesmo com dois indicadores."""
    valores: dict[str, dict[str, float]] = {}
    avisos: list[str] = []
    consultados: set[str] = set()
    for tese in teses:
        if tese.indicador is None or tese.ticker in consultados:
            continue
        consultados.add(tese.ticker)
        # Cada tese com indicador pede a sua chave, então a chamada pega todos os indicadores do ticker.
        indicadores_do_ticker = [t.indicador for t in teses if t.ticker == tese.ticker and t.indicador]
        try:
            resposta = await sessao.chamar("get_fundamental_data", {"ticker": tese.ticker})
        except ErroMCP as erro:
            avisos.append(f"{tese.ticker}: sem indicador da tese: {erro.mensagem}")
            continue
        except TimeoutError:
            avisos.append(f"{tese.ticker}: o MCP não respondeu a tempo no indicador da tese")
            continue
        avisos.extend(resposta.avisos)
        dados = resposta.dados if isinstance(resposta.dados, dict) else {}
        for indicador in indicadores_do_ticker:
            numero = _numero(dados.get(INDICADORES_DE_TESE[indicador]))
            if numero is not None:
                valores.setdefault(tese.ticker, {})[indicador] = numero
    return valores, avisos
