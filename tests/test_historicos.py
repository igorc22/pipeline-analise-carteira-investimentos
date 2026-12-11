import pytest
from servidor_mcp_falso import ServidorMCPFalso

from fluxo_carteira.historicos import _fechamentos, _taxas, buscar_historicos
from fluxo_carteira.mcp_b3 import ClienteMCP, ErroMCP, RespostaMCP

PREFIXO = "b3_finance-"


class SessaoFalsa:
    """Responde por ticker, e a série do CDI fica na chave CDI (a tool não recebe ticker)."""

    def __init__(self, respostas: dict):
        self.respostas = respostas
        self.chamadas: list[tuple[str, dict]] = []

    async def chamar(self, ferramenta: str, argumentos: dict | None = None):
        self.chamadas.append((ferramenta, argumentos))
        resposta = self.respostas[(argumentos or {}).get("ticker", "CDI")]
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
async def test_historicos_le_fechamentos_ibov_e_cdi():
    linhas_vale = [
        {"data": "2026-01-02", "fechamento": 10.0},
        {"data": "2026-01-05", "fechamento": None},
        {"data": "2026-01-06", "fechamento": 11.0},
    ]
    linhas_ibov = [
        {"data": "2026-01-02", "fechamento": 120000.0},
        {"data": "2026-01-05", "fechamento": 121000.0},
        {"data": "2026-01-06", "fechamento": 119500.0},
    ]
    sessao = SessaoFalsa(
        {
            "VALE3": RespostaMCP(linhas_vale, []),
            "IBOV": RespostaMCP(linhas_ibov, []),
            "CDI": RespostaMCP([{"data": "2026-01-02", "taxa_dia_pct": 0.05}], []),
        }
    )
    historicos = await buscar_historicos(sessao, ["VALE3"])
    assert historicos.fechamentos == {"VALE3": {"2026-01-02": 10.0, "2026-01-06": 11.0}}
    assert historicos.ibov == {"2026-01-02": 120000.0, "2026-01-05": 121000.0, "2026-01-06": 119500.0}
    assert historicos.cdi == {"2026-01-02": 0.05}
    assert historicos.avisos == []
    assert sessao.chamadas == [
        ("get_historical_prices", {"ticker": "VALE3", "periodo": "1y"}),
        ("get_historical_prices", {"ticker": "IBOV", "periodo": "1y"}),
        ("get_cdi_history", {"periodo": "1y"}),
    ]


@pytest.mark.asyncio
# cobre: 2026-12-09-metricas-da-carteira CA6
async def test_ticker_sem_historico_vira_aviso_e_os_outros_seguem():
    sessao = SessaoFalsa(
        {
            "SEMH3": ErroMCP("Ticker SEMH3 não encontrado.", retryable=False, ticker_nao_encontrado=True, ferramenta="x"),
            "VALE3": RespostaMCP([{"data": "2026-01-02", "fechamento": 10.0}], []),
            "IBOV": RespostaMCP([{"data": "2026-01-02", "fechamento": 120000.0}], []),
            "CDI": RespostaMCP([{"data": "2026-01-02", "taxa_dia_pct": 0.05}], []),
        }
    )
    historicos = await buscar_historicos(sessao, ["SEMH3", "VALE3"])
    assert "SEMH3" not in historicos.fechamentos
    assert historicos.fechamentos["VALE3"] == {"2026-01-02": 10.0}
    assert len(historicos.avisos) == 1
    assert historicos.avisos[0].startswith("SEMH3: sem histórico de preços:")


@pytest.mark.asyncio
# cobre: 2026-12-09-metricas-da-carteira CA7
async def test_ibov_e_cdi_fora_viram_aviso():
    sessao = SessaoFalsa(
        {
            "IBOV": ErroMCP("Ticker IBOV não encontrado.", retryable=False, ticker_nao_encontrado=True, ferramenta="x"),
            "CDI": TimeoutError(),
        }
    )
    historicos = await buscar_historicos(sessao, [])
    assert historicos.ibov is None
    assert historicos.cdi is None
    assert historicos.avisos == [
        "IBOV: sem histórico: Ticker IBOV não encontrado.",
        "CDI: o MCP não respondeu a tempo",
    ]


def test_linhas_invalidas_sao_puladas():
    dados = [
        {"data": "2026-01-02", "fechamento": 10.0},
        {"data": "2026-01-05", "fechamento": True},
        {"data": "2026-01-06", "fechamento": -1},
        {"data": "2026-01-07", "fechamento": "11,0"},
        {"fechamento": 12.0},
        {"data": "2026-01-08", "fechamento": 0},
    ]
    assert _fechamentos(dados) == {"2026-01-02": 10.0}
    assert _fechamentos("x") == {}
    assert _taxas([{"data": "2026-01-02", "taxa_dia_pct": 0}, {"data": "2026-01-05", "taxa_dia_pct": -0.01}]) == {
        "2026-01-02": 0.0,
        "2026-01-05": -0.01,
    }
    assert _taxas([{"data": "2026-01-02", "taxa_dia_pct": True}]) == {}


@pytest.mark.asyncio
async def test_servidor_falso_da_40_fechamentos_em_1y(servidor):
    async with ClienteMCP(servidor.url, "sk-teste", PREFIXO, 5.0).sessao() as sessao:
        historico = await sessao.chamar("get_historical_prices", {"ticker": "VALE3", "periodo": "1y"})
        cdi = await sessao.chamar("get_cdi_history", {"periodo": "1y"})
    assert len(historico.dados) == 40
    assert historico.dados[0] == {"data": "2026-01-01", "fechamento": 10.0}
    assert len(cdi.dados) == 40
    assert cdi.dados[0] == {"data": "2026-01-01", "taxa_dia_pct": 0.05}
