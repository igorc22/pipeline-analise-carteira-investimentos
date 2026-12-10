import socket

import httpx
import pytest
from servidor_mcp_falso import ServidorMCPFalso

from fluxo_carteira.mcp_b3 import ClienteMCP, ErroMCP, cliente_do_ambiente
from fluxo_carteira.rastreio import sessao_da_execucao

PREFIXO = "b3_finance-"


@pytest.fixture(scope="module")
def servidor():
    with ServidorMCPFalso() as falso:
        yield falso


@pytest.fixture(autouse=True)
def _limpar(servidor):
    servidor.cabecalhos.clear()
    servidor.sessoes.clear()


def _cliente(servidor, chave="sk-teste", timeout_s=10.0):
    return ClienteMCP(servidor.url, chave, PREFIXO, timeout_s)


@pytest.mark.asyncio
async def test_varias_chamadas_reaproveitam_uma_sessao(servidor):
    async with _cliente(servidor).sessao() as sessao:
        for ticker in ("VALE3", "PETR4", "ITUB4"):
            await sessao.chamar("get_stock_quote", {"ticker": ticker})
    assert len(servidor.sessoes) == 1


@pytest.mark.asyncio
async def test_chave_vai_como_bearer_e_o_rastreio_junto(servidor):
    with sessao_da_execucao("exec-mcp"):
        async with _cliente(servidor).sessao() as sessao:
            await sessao.chamar("get_stock_quote", {"ticker": "VALE3"})
    assert servidor.cabecalhos
    assert all(c["authorization"] == "Bearer sk-teste" for c in servidor.cabecalhos)
    assert all(c["x-litellm-session-id"] == "exec-mcp" for c in servidor.cabecalhos)


@pytest.mark.asyncio
async def test_sem_chave_nao_manda_authorization(servidor):
    async with _cliente(servidor, chave=None).sessao() as sessao:
        await sessao.chamar("get_stock_quote", {"ticker": "VALE3"})
    assert all("authorization" not in c for c in servidor.cabecalhos)


@pytest.mark.asyncio
async def test_resposta_estruturada_e_lista_desembrulhada(servidor):
    async with _cliente(servidor).sessao() as sessao:
        cotacao = await sessao.chamar("get_stock_quote", {"ticker": "VALE3"})
        historico = await sessao.chamar("get_historical_prices", {"ticker": "VALE3"})
    assert cotacao.dados == {"ticker": "VALE3", "preco_atual": 10.5}
    assert cotacao.avisos == []
    assert [linha["fechamento"] for linha in historico.dados] == [10.0, 10.5]


@pytest.mark.asyncio
async def test_envelope_separa_os_dados_dos_avisos(servidor):
    async with _cliente(servidor).sessao() as sessao:
        resposta = await sessao.chamar("get_company_profile", {"ticker": "VALE3"})
    assert resposta.dados["setor"] == "Mineração"
    assert resposta.avisos == ["Fonte parcial: Brapi (timeout, setor)."]


@pytest.mark.asyncio
async def test_ticker_inexistente_vira_erro_sem_o_prefixo_do_fastmcp(servidor):
    async with _cliente(servidor).sessao() as sessao:
        with pytest.raises(ErroMCP) as capturado:
            await sessao.chamar("ticker_inexistente", {"ticker": "XXXX3"})
    erro = capturado.value
    assert erro.ticker_nao_encontrado is True
    assert erro.retryable is False
    assert erro.ferramenta == "ticker_inexistente"
    assert not erro.mensagem.startswith("Error executing tool")
    assert "XXXX3" in erro.mensagem


@pytest.mark.asyncio
async def test_erro_com_vale_tentar_de_novo_e_retryable(servidor):
    async with _cliente(servidor).sessao() as sessao:
        with pytest.raises(ErroMCP) as capturado:
            await sessao.chamar("fonte_fora", {"ticker": "VALE3"})
    assert capturado.value.retryable is True
    assert capturado.value.ticker_nao_encontrado is False


@pytest.mark.asyncio
async def test_estourar_o_tempo_levanta_timeout(servidor):
    async with _cliente(servidor, timeout_s=0.5).sessao() as sessao:
        with pytest.raises(TimeoutError):
            await sessao.chamar("lenta", {"ticker": "VALE3"})


@pytest.mark.asyncio
async def test_conexao_recusada_sobe_como_erro_do_httpx():
    with socket.socket() as soquete:
        soquete.bind(("127.0.0.1", 0))
        porta = soquete.getsockname()[1]
    cliente = ClienteMCP(f"http://127.0.0.1:{porta}/mcp/", "sk", PREFIXO, 5.0)
    with pytest.raises(httpx.ConnectError):
        async with cliente.sessao():
            pass


def test_cliente_do_ambiente_le_url_chave_e_timeout(monkeypatch):
    monkeypatch.setenv("LITELLM_BASE_URL", "http://gateway.teste:4000/")
    monkeypatch.setenv("LITELLM_API_KEY", "sk-env")
    monkeypatch.setenv("CARTEIRA_MCP_TIMEOUT_S", "12")
    cliente = cliente_do_ambiente()
    assert cliente.url == "http://gateway.teste:4000/mcp/"
    assert cliente.chave == "sk-env"
    assert cliente.prefixo == "b3_finance-"
    assert cliente.timeout_s == 12.0
