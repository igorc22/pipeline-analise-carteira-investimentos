import httpx
import pytest

from fluxo_carteira.llm import CHAVE_AUSENTE, _criar_clientes_http, criar_llm
from fluxo_carteira.rastreio import metadados_da_execucao, sessao_da_execucao


@pytest.fixture(autouse=True)
def _ambiente(monkeypatch):
    monkeypatch.setenv("LITELLM_BASE_URL", "http://gateway.teste:4000/")
    monkeypatch.setenv("LITELLM_API_KEY", "sk-virtual-de-teste")
    monkeypatch.delenv("CARTEIRA_LLM_ALIAS", raising=False)


def test_llm_aponta_para_o_gateway_com_alias_e_sem_retry():
    llm = criar_llm()
    assert llm.openai_api_base == "http://gateway.teste:4000/v1"
    assert llm.model_name == "gemini-flash"
    assert llm.max_retries == 0
    assert llm.openai_api_key.get_secret_value() == "sk-virtual-de-teste"


def test_alias_vem_do_ambiente_ou_do_argumento(monkeypatch):
    monkeypatch.setenv("CARTEIRA_LLM_ALIAS", "claude-sonnet")
    assert criar_llm().model_name == "claude-sonnet"
    assert criar_llm("gemini-pro").model_name == "gemini-pro"


def test_sem_chave_usa_placeholder_e_nao_levanta(monkeypatch):
    monkeypatch.delenv("LITELLM_API_KEY")
    assert criar_llm().openai_api_key.get_secret_value() == CHAVE_AUSENTE


def test_sem_url_no_ambiente_usa_o_gateway_local(monkeypatch):
    monkeypatch.delenv("LITELLM_BASE_URL")
    assert criar_llm().openai_api_base == "http://localhost:4000/v1"


def _transporte(vistos: list):
    def tratar(requisicao: httpx.Request) -> httpx.Response:
        vistos.append(requisicao.headers)
        return httpx.Response(200, json={})

    return httpx.MockTransport(tratar)


def test_cliente_sincrono_manda_o_rastreio_a_cada_requisicao():
    vistos: list = []
    sincrono, _ = _criar_clientes_http(_transporte(vistos), _transporte(vistos))
    with sessao_da_execucao("exec-1"), metadados_da_execucao(investidor_id="exemplo"):
        sincrono.get("http://gateway.teste:4000/v1/models")
    assert vistos[0]["x-litellm-session-id"] == "exec-1"
    assert "investidor_id" in vistos[0]["x-litellm-spend-logs-metadata"]


@pytest.mark.asyncio
async def test_cliente_assincrono_manda_o_rastreio():
    vistos: list = []
    _, assincrono = _criar_clientes_http(_transporte(vistos), _transporte(vistos))
    with sessao_da_execucao("exec-2"):
        await assincrono.get("http://gateway.teste:4000/v1/models")
    assert vistos[0]["x-litellm-session-id"] == "exec-2"


def test_sem_sessao_o_cliente_nao_acrescenta_cabecalho_de_rastreio():
    vistos: list = []
    sincrono, _ = _criar_clientes_http(_transporte(vistos), _transporte(vistos))
    sincrono.get("http://gateway.teste:4000/v1/models")
    assert "x-litellm-session-id" not in vistos[0]


def test_chamada_pede_o_juiz_do_gateway():
    # Guardrail por chave exige LiteLLM Enterprise: a carteira pede o juiz no corpo de cada chamada.
    assert criar_llm().extra_body == {"guardrails": ["juiz-de-recomendacao"]}
