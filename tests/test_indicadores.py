import pytest
from servidor_mcp_falso import ServidorMCPFalso

from fluxo_carteira.indicadores import buscar_indicadores
from fluxo_carteira.mcp_b3 import ClienteMCP, ErroMCP, RespostaMCP
from fluxo_carteira.modelos import Tese

PREFIXO = "b3_finance-"


class SessaoFalsa:
    def __init__(self, respostas: dict):
        self.respostas = respostas
        self.chamadas: list[tuple[str, dict]] = []

    async def chamar(self, ferramenta: str, argumentos: dict | None = None):
        self.chamadas.append((ferramenta, argumentos))
        resposta = self.respostas[argumentos["ticker"]]
        if isinstance(resposta, Exception):
            raise resposta
        return resposta


@pytest.fixture(scope="module")
def servidor():
    with ServidorMCPFalso() as falso:
        yield falso


@pytest.fixture(autouse=True)
def _limpar(servidor):
    servidor.sessoes.clear()


@pytest.mark.asyncio
async def test_indicador_da_tese_vem_do_campo_do_mcp():
    teses = [
        Tese(ticker="EGIE3", texto="Pelos dividendos.", indicador="dividend_yield"),
        Tese(ticker="WEGE3", texto="Exportação."),
        Tese(ticker="VALE3", texto="Barata.", indicador="pl"),
    ]
    sessao = SessaoFalsa(
        {
            "EGIE3": RespostaMCP({"dividend_yield_pct": 6.5, "preco_sobre_lucro": 12.0, "roe_pct": 15.0}, []),
            "VALE3": RespostaMCP({"preco_sobre_lucro": 9.0}, []),
        }
    )
    valores, avisos = await buscar_indicadores(sessao, teses)
    assert valores == {"EGIE3": {"dividend_yield": 6.5}, "VALE3": {"pl": 9.0}}
    assert avisos == []
    assert sessao.chamadas == [
        ("get_fundamental_data", {"ticker": "EGIE3"}),
        ("get_fundamental_data", {"ticker": "VALE3"}),
    ]


@pytest.mark.asyncio
async def test_erro_e_timeout_viram_aviso_e_os_outros_seguem():
    teses = [
        Tese(ticker="SEMH3", texto="Sem dado.", indicador="roe"),
        Tese(ticker="LENT3", texto="Lenta.", indicador="pl"),
        Tese(ticker="EGIE3", texto="Pelos dividendos.", indicador="dividend_yield"),
    ]
    sessao = SessaoFalsa(
        {
            "SEMH3": ErroMCP("Ticker SEMH3 não encontrado.", retryable=False, ticker_nao_encontrado=True, ferramenta="x"),
            "LENT3": TimeoutError(),
            "EGIE3": RespostaMCP({"dividend_yield_pct": 6.5}, []),
        }
    )
    valores, avisos = await buscar_indicadores(sessao, teses)
    assert valores == {"EGIE3": {"dividend_yield": 6.5}}
    assert avisos == [
        "SEMH3: sem indicador da tese: Ticker SEMH3 não encontrado.",
        "LENT3: o MCP não respondeu a tempo no indicador da tese",
    ]


@pytest.mark.asyncio
async def test_bool_nulo_e_campo_ausente_nao_entram():
    teses = [Tese(ticker="EGIE3", texto="Pelos dividendos.", indicador="dividend_yield")]
    sessao = SessaoFalsa({"EGIE3": RespostaMCP({"dividend_yield_pct": True}, [])})
    valores, avisos = await buscar_indicadores(sessao, teses)
    assert valores == {}
    assert avisos == []

    sessao = SessaoFalsa({"EGIE3": RespostaMCP({"dividend_yield_pct": None}, [])})
    valores, _ = await buscar_indicadores(sessao, teses)
    assert valores == {}


@pytest.mark.asyncio
async def test_dois_indicadores_do_mesmo_ticker_usam_uma_chamada():
    teses = [
        Tese(ticker="EGIE3", texto="Dividendos.", indicador="dividend_yield"),
        Tese(ticker="EGIE3", texto="Retorno.", indicador="roe"),
    ]
    sessao = SessaoFalsa({"EGIE3": RespostaMCP({"dividend_yield_pct": 6.5, "roe_pct": 15.0}, [])})
    valores, _ = await buscar_indicadores(sessao, teses)
    assert valores == {"EGIE3": {"dividend_yield": 6.5, "roe": 15.0}}
    assert len(sessao.chamadas) == 1


@pytest.mark.asyncio
async def test_servidor_falso_devolve_os_indicadores_e_erro_para_semh3(servidor):
    teses = [
        Tese(ticker="EGIE3", texto="Dividendos.", indicador="dividend_yield"),
        Tese(ticker="SEMH3", texto="Sem dado.", indicador="pl"),
    ]
    async with ClienteMCP(servidor.url, "sk-teste", PREFIXO, 5.0).sessao() as sessao:
        valores, avisos = await buscar_indicadores(sessao, teses)
    assert valores == {"EGIE3": {"dividend_yield": 6.5}}
    assert len(avisos) == 1
    assert avisos[0].startswith("SEMH3: sem indicador da tese:")
