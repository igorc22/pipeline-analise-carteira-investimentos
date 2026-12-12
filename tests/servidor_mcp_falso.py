"""Servidor MCP falso no loopback, em thread, para testar o cliente sem rede externa.

Guarda os cabeçalhos de cada requisição e os ids de sessão que viu, e expõe tools com os nomes que o
gateway daria (prefixo b3_finance-).
"""

import asyncio
import socket
import threading
import time
from datetime import date, timedelta
from typing import Self

import uvicorn
from mcp.server.fastmcp import FastMCP

# Os retornos diários de cada ativo saem deste padrão, deslocado pela soma dos códigos do ticker. Assim
# ativos diferentes ficam com séries diferentes, e a correlação entre eles não é trivialmente 1.
PADRAO_DE_RETORNOS = [0.01, -0.02, -0.015, 0.005, 0.0, 0.03]
DATA_INICIAL = date(2026, 1, 1)
QUANTIDADE_DE_DATAS = 40


def _datas_1y() -> list[str]:
    return [(DATA_INICIAL + timedelta(days=i)).isoformat() for i in range(QUANTIDADE_DE_DATAS)]


def _fechamentos_1y(ticker: str) -> list[dict]:
    deslocamento = sum(map(ord, ticker)) % len(PADRAO_DE_RETORNOS)
    fechamento = 10.0
    linhas = []
    for i, data in enumerate(_datas_1y()):
        if i:
            fechamento = round(fechamento * (1 + PADRAO_DE_RETORNOS[(i + deslocamento) % len(PADRAO_DE_RETORNOS)]), 4)
        linhas.append({"data": data, "fechamento": fechamento})
    return linhas


def _porta_livre() -> int:
    with socket.socket() as soquete:
        soquete.bind(("127.0.0.1", 0))
        return soquete.getsockname()[1]


class _Espiao:
    """Middleware ASGI que anota os cabeçalhos e o id de sessão de cada requisição HTTP."""

    def __init__(self, app, servidor: "ServidorMCPFalso"):
        self.app = app
        self.servidor = servidor

    async def __call__(self, escopo, receber, enviar):
        if escopo["type"] == "http":
            cabecalhos = {k.decode().lower(): v.decode() for k, v in escopo["headers"]}
            self.servidor.cabecalhos.append(cabecalhos)
            if "mcp-session-id" in cabecalhos:
                self.servidor.sessoes.add(cabecalhos["mcp-session-id"])
        await self.app(escopo, receber, enviar)


class ServidorMCPFalso:
    def __init__(self):
        self.cabecalhos: list[dict[str, str]] = []
        self.sessoes: set[str] = set()
        self.porta = _porta_livre()
        self.url = f"http://127.0.0.1:{self.porta}/mcp/"
        self._mcp = FastMCP("falso")
        self._registrar_tools()
        config = uvicorn.Config(
            _Espiao(self._mcp.streamable_http_app(), self), host="127.0.0.1", port=self.porta, log_level="error"
        )
        self._servidor = uvicorn.Server(config)
        self._thread = threading.Thread(target=self._servidor.run, daemon=True)

    def _registrar_tools(self) -> None:
        mcp = self._mcp

        @mcp.tool(name="b3_finance-get_stock_quote")
        def cotacao(ticker: str) -> dict:
            if ticker == "ERRO3":
                raise ValueError("Ticker ERRO3 não encontrado. Tentar de novo não adianta.")
            return {"ticker": ticker, "preco_atual": 10.5}

        @mcp.tool(name="b3_finance-get_historical_prices")
        def historico(ticker: str, periodo: str = "1mo") -> list[dict]:
            if periodo != "1y":
                return [{"data": "2026-12-01", "fechamento": 10.0}, {"data": "2026-12-02", "fechamento": 10.5}]
            if ticker == "SEMH3":
                raise ValueError("Ticker SEMH3 não encontrado. Tentar de novo não adianta.")
            return _fechamentos_1y(ticker)

        @mcp.tool(name="b3_finance-get_cdi_history")
        def cdi(periodo: str = "1y") -> dict:
            return {"dados": [{"data": data, "taxa_dia_pct": 0.05} for data in _datas_1y()], "avisos": []}

        @mcp.tool(name="b3_finance-get_company_profile")
        def perfil(ticker: str) -> dict:
            return {
                "dados": {"ticker": ticker, "setor": "Mineração", "subsetor": "Metais"},
                "avisos": [{"fonte": "Brapi", "causa": "timeout", "retryable": True, "detalhe": "setor"}],
            }

        @mcp.tool(name="b3_finance-get_fundamental_data")
        def fundamental(ticker: str) -> dict:
            if ticker == "SEMH3":
                raise ValueError("Ticker SEMH3 não encontrado. Tentar de novo não adianta.")
            return {"dividend_yield_pct": 6.5, "preco_sobre_lucro": 12.0, "roe_pct": 15.0}

        @mcp.tool(name="b3_finance-ticker_inexistente")
        def inexistente(ticker: str) -> dict:
            raise ValueError(f"Ticker {ticker} não encontrado. Tentar de novo não adianta.")

        @mcp.tool(name="b3_finance-fonte_fora")
        def fonte_fora(ticker: str) -> dict:
            raise ValueError("Fonte indisponível. Vale tentar de novo.")

        @mcp.tool(name="b3_finance-lenta")
        async def lenta(ticker: str) -> dict:
            await asyncio.sleep(10)
            return {}

    def __enter__(self) -> Self:
        self._thread.start()
        for _ in range(100):
            if self._servidor.started:
                return self
            time.sleep(0.05)
        raise RuntimeError("o servidor MCP falso não subiu")

    def __exit__(self, *_) -> None:
        self._servidor.should_exit = True
        self._thread.join(timeout=5)
