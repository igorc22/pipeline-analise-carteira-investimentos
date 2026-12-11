import socket

import pytest
from servidor_a2a_falso import AGENTE, ServidorA2AFalso

from fluxo_carteira import rastreio
from fluxo_carteira.a2a_b3 import ClienteA2A, cliente_a2a_do_ambiente
from fluxo_carteira.rastreio import sessao_da_execucao


@pytest.fixture(scope="module")
def servidor():
    with ServidorA2AFalso() as falso:
        yield falso


@pytest.fixture(autouse=True)
def _limpar(servidor):
    servidor.cabecalhos.clear()


def _cliente(servidor, chave="sk-teste", timeout_s=20.0):
    return ClienteA2A(servidor.url_base, AGENTE, chave, timeout_s)


@pytest.mark.asyncio
async def test_sucesso_devolve_markdown_e_o_relatorio_em_json(servidor):
    async with _cliente(servidor) as cliente:
        resultado = await cliente.analisar("VALE3")
    assert resultado.estado == "concluida"
    assert "Análise de VALE3" in resultado.markdown
    assert resultado.relatorio == {"resumo": "Resumo", "riscos": ["liquidez"]}
    assert resultado.mensagem is None


@pytest.mark.asyncio
async def test_sem_parte_json_fica_so_o_markdown(servidor):
    async with _cliente(servidor) as cliente:
        resultado = await cliente.analisar("SEMJSON3")
    assert resultado.estado == "concluida"
    assert resultado.relatorio is None
    assert resultado.markdown


@pytest.mark.asyncio
async def test_recusa_falha_e_resposta_vazia_viram_resultado_tipado(servidor):
    async with _cliente(servidor) as cliente:
        recusada = await cliente.analisar("VALE3 PETR4")
        falhou = await cliente.analisar("FALH3")
        vazia = await cliente.analisar("VAZIO3")
    assert recusada.estado == "recusada"
    assert "um ticker por mensagem" in recusada.mensagem
    assert falhou.estado == "falhou"
    assert "FALH3" in falhou.mensagem
    assert vazia.estado == "resposta_invalida"


@pytest.mark.asyncio
async def test_estourar_o_tempo_vira_resultado_sem_excecao(servidor):
    async with _cliente(servidor, timeout_s=0.5) as cliente:
        resultado = await cliente.analisar("LENTA3")
    assert resultado.estado == "tempo_esgotado"
    assert "0,5" in resultado.mensagem or "0.5" in resultado.mensagem


@pytest.mark.asyncio
async def test_gateway_fora_do_ar_vira_erro_de_comunicacao_sem_a_url():
    with socket.socket() as soquete:
        soquete.bind(("127.0.0.1", 0))
        porta = soquete.getsockname()[1]
    async with ClienteA2A(f"http://127.0.0.1:{porta}", AGENTE, "sk", 5.0) as cliente:
        resultado = await cliente.analisar("VALE3")
    assert resultado.estado == "erro_de_comunicacao"
    assert "127.0.0.1" not in resultado.mensagem


@pytest.mark.asyncio
async def test_chave_e_rastreio_vao_em_cada_requisicao(servidor):
    with sessao_da_execucao("exec-a2a"):
        async with _cliente(servidor) as cliente:
            await cliente.analisar("VALE3")
    assert servidor.cabecalhos
    assert all(c["authorization"] == "Bearer sk-teste" for c in servidor.cabecalhos)
    assert all(c["x-litellm-session-id"] == "exec-a2a" for c in servidor.cabecalhos)


class _ExecucaoFalsa:
    def to_headers(self):
        return {"langsmith-trace": "20261208T000000000000Z" + "a" * 36, "baggage": "langsmith-metadata=%7B%7D"}


@pytest.mark.asyncio
async def test_trace_do_langsmith_atravessa_so_dentro_de_uma_execucao(servidor, monkeypatch):
    async with _cliente(servidor) as cliente:
        await cliente.analisar("VALE3")
    assert all("langsmith-trace" not in c for c in servidor.cabecalhos)
    assert all(not nome.startswith("x-a2a-") for c in servidor.cabecalhos for nome in c)
    servidor.cabecalhos.clear()

    import langsmith.run_helpers as helpers

    monkeypatch.setattr(helpers, "get_current_run_tree", lambda: _ExecucaoFalsa())
    async with _cliente(servidor) as cliente:
        await cliente.analisar("VALE3")
    assert all(c["x-a2a-pipeline-b3-mcp-langsmith-trace"].startswith("20261208") for c in servidor.cabecalhos)
    assert all("x-a2a-pipeline-b3-mcp-baggage" in c for c in servidor.cabecalhos)
    assert all("langsmith-trace" not in c for c in servidor.cabecalhos)
    assert rastreio.cabecalhos_langsmith()["langsmith-trace"]


def test_cliente_do_ambiente_monta_o_endereco_do_gateway(monkeypatch):
    monkeypatch.setenv("LITELLM_BASE_URL", "http://gateway.teste:4000/")
    monkeypatch.setenv("LITELLM_API_KEY", "sk-env")
    monkeypatch.setenv("CARTEIRA_TIMEOUT_ATIVO_S", "90")
    monkeypatch.delenv("CARTEIRA_AGENTE_A2A", raising=False)
    cliente = cliente_a2a_do_ambiente()
    assert cliente.endereco == "http://gateway.teste:4000/a2a/pipeline-b3-mcp"
    assert cliente.chave == "sk-env"
    assert cliente.timeout_s == 90.0
