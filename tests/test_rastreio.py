import asyncio
import json

import langsmith.run_helpers
import pytest

from fluxo_carteira import rastreio
from fluxo_carteira.rastreio import (
    agente_ativo,
    cabecalhos_de_rastreio,
    metadados_da_execucao,
    sessao_da_execucao,
)


class _Falsa:
    def to_headers(self):
        return {"langsmith-trace": "t", "baggage": "b"}


def test_cabecalhos_langsmith_ganham_o_prefixo_do_agente(monkeypatch):
    monkeypatch.setattr(langsmith.run_helpers, "get_current_run_tree", lambda: _Falsa())
    assert rastreio.cabecalhos_langsmith("Pipeline-B3-MCP") == {
        "x-a2a-pipeline-b3-mcp-langsmith-trace": "t",
        "x-a2a-pipeline-b3-mcp-baggage": "b",
    }
    assert rastreio.cabecalhos_langsmith() == {"langsmith-trace": "t", "baggage": "b"}


def test_cabecalhos_langsmith_fora_de_execucao_e_vazio():
    assert rastreio.cabecalhos_langsmith("pipeline-b3-mcp") == {}


def test_sessao_atual_segue_o_contexto():
    assert rastreio.sessao_atual() is None
    with sessao_da_execucao("s-1"):
        assert rastreio.sessao_atual() == "s-1"
    assert rastreio.sessao_atual() is None


def test_sem_sessao_nao_manda_cabecalho_nenhum():
    assert cabecalhos_de_rastreio() == {}


def test_com_sessao_manda_o_id_do_gateway():
    with sessao_da_execucao("carteira-exemplo-001"):
        assert cabecalhos_de_rastreio() == {"x-litellm-session-id": "carteira-exemplo-001"}


def test_sessao_troca_o_que_o_proxy_nao_aceita_e_corta_em_100():
    with sessao_da_execucao("exemplo 1/ç" + "x" * 200):
        sessao = cabecalhos_de_rastreio()["x-litellm-session-id"]
    assert sessao.startswith("exemplo-1--")
    assert len(sessao) == 100


def test_sessao_vazia_equivale_a_nenhuma():
    with sessao_da_execucao(""):
        assert cabecalhos_de_rastreio() == {}


def test_agente_vira_tag_em_minusculas_e_so_vale_com_sessao():
    with agente_ativo("Analista-VALE3"):
        assert cabecalhos_de_rastreio() == {}
        with sessao_da_execucao("s1"):
            assert cabecalhos_de_rastreio()["x-litellm-tags"] == "analista-vale3"


def test_metadados_saem_em_json_ascii_ordenado_e_se_mesclam():
    with (
        sessao_da_execucao("s1"),
        metadados_da_execucao(investidor_id="exemplo", ticker="VALE3"),
        metadados_da_execucao(tentativa=2),
    ):
        bruto = cabecalhos_de_rastreio()["x-litellm-spend-logs-metadata"]
    assert json.loads(bruto) == {"investidor_id": "exemplo", "ticker": "VALE3", "tentativa": 2}
    assert bruto == '{"investidor_id":"exemplo","tentativa":2,"ticker":"VALE3"}'


def test_metadado_com_acento_cabe_em_ascii():
    with sessao_da_execucao("s1"), metadados_da_execucao(setor="Mineração"):
        bruto = cabecalhos_de_rastreio()["x-litellm-spend-logs-metadata"]
    assert bruto.isascii()
    assert json.loads(bruto) == {"setor": "Mineração"}


def test_ao_sair_do_contexto_o_anterior_volta():
    with sessao_da_execucao("externa"):
        with sessao_da_execucao("interna"):
            assert cabecalhos_de_rastreio()["x-litellm-session-id"] == "interna"
        assert cabecalhos_de_rastreio()["x-litellm-session-id"] == "externa"
    assert cabecalhos_de_rastreio() == {}


@pytest.mark.asyncio
async def test_tarefas_concorrentes_nao_misturam_sessao():
    async def cabecalho_da(sessao: str) -> str:
        with sessao_da_execucao(sessao):
            await asyncio.sleep(0)
            return cabecalhos_de_rastreio()["x-litellm-session-id"]

    resultados = await asyncio.gather(*(cabecalho_da(f"s{i}") for i in range(5)))
    assert resultados == [f"s{i}" for i in range(5)]
