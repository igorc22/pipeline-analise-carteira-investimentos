import pytest
from servidor_mcp_falso import ServidorMCPFalso

from fluxo_carteira.cotacoes import CotacaoDoAtivo, buscar_cotacoes
from fluxo_carteira.mcp_b3 import ClienteMCP, ErroMCP, RespostaMCP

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
async def test_preco_atual_vira_preco_do_ativo():
    sessao = SessaoFalsa({"VALE3": RespostaMCP({"preco_atual": 65.0}, [])})
    cotacao = (await buscar_cotacoes(sessao, ["VALE3"]))["VALE3"]
    assert cotacao == CotacaoDoAtivo("VALE3", 65.0, [])


@pytest.mark.asyncio
async def test_inteiro_vira_float():
    sessao = SessaoFalsa({"VALE3": RespostaMCP({"preco_atual": 65}, [])})
    cotacao = (await buscar_cotacoes(sessao, ["VALE3"]))["VALE3"]
    assert isinstance(cotacao.preco, float)
    assert cotacao.preco == 65.0


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "dados",
    [
        {},
        {"preco_atual": None},
        {"preco_atual": "65,00"},
        {"preco_atual": True},
        {"preco_atual": 0},
        {"preco_atual": -1.5},
        [65.0],
        65.0,
    ],
)
async def test_preco_invalido_vira_none_com_aviso(dados):
    sessao = SessaoFalsa({"VALE3": RespostaMCP(dados, [])})
    cotacao = (await buscar_cotacoes(sessao, ["VALE3"]))["VALE3"]
    assert cotacao.preco is None
    assert cotacao.avisos == ["VALE3: preço inválido na resposta do MCP"]


@pytest.mark.asyncio
async def test_erro_do_mcp_vira_none_e_a_busca_segue():
    erro = ErroMCP("Ticker XXXX3 não encontrado.", retryable=False, ticker_nao_encontrado=True, ferramenta="get_stock_quote")
    sessao = SessaoFalsa({"XXXX3": erro, "VALE3": RespostaMCP({"preco_atual": 65.0}, [])})
    cotacoes = await buscar_cotacoes(sessao, ["XXXX3", "VALE3"])
    assert cotacoes["XXXX3"].preco is None
    assert cotacoes["XXXX3"].avisos == ["XXXX3: Ticker XXXX3 não encontrado."]
    assert cotacoes["VALE3"].preco == 65.0


@pytest.mark.asyncio
async def test_timeout_vira_none_com_aviso_de_tempo():
    sessao = SessaoFalsa({"LENT3": TimeoutError()})
    cotacao = (await buscar_cotacoes(sessao, ["LENT3"]))["LENT3"]
    assert cotacao.preco is None
    assert cotacao.avisos == ["LENT3: o MCP não respondeu a tempo"]


@pytest.mark.asyncio
async def test_avisos_da_resposta_entram_antes_do_aviso_de_preco():
    aviso = "Fonte parcial: Brapi (timeout)."
    sessao = SessaoFalsa({"VALE3": RespostaMCP({"preco_atual": "x"}, [aviso])})
    cotacao = (await buscar_cotacoes(sessao, ["VALE3"]))["VALE3"]
    assert cotacao.avisos == [aviso, "VALE3: preço inválido na resposta do MCP"]


@pytest.mark.asyncio
async def test_varias_cotacoes_numa_sessao_so(servidor):
    cliente = ClienteMCP(servidor.url, "sk-teste", PREFIXO, 5.0)
    async with cliente.sessao() as sessao:
        cotacoes = await buscar_cotacoes(sessao, ["VALE3", "ITUB4", "ERRO3"])
    assert cotacoes["VALE3"].preco == 10.5
    assert cotacoes["ITUB4"].preco == 10.5
    assert cotacoes["ERRO3"].preco is None
    assert len(cotacoes["ERRO3"].avisos) == 1
    assert "ERRO3" in cotacoes["ERRO3"].avisos[0]
    assert len(servidor.sessoes) == 1
