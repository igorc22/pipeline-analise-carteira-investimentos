import io
import re
import sys
from contextlib import contextmanager

import httpx
import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langsmith.run_helpers import is_traceable_function
from servidor_a2a_falso import AGENTE, ServidorA2AFalso
from servidor_mcp_falso import ServidorMCPFalso
from test_memoria import EmbeddingFalso

from fluxo_carteira import cli, conversa
from fluxo_carteira.cli import despachar
from fluxo_carteira.conversa import RESPOSTA_FORA_DO_ESCOPO
from fluxo_carteira.mcp_b3 import ClienteMCP
from fluxo_carteira.memoria import (
    RegistroDiagnostico,
    gravar_diagnostico,
    gravar_perfil,
    ler_teses_da_conversa,
)
from fluxo_carteira.modelos import PerfilInvestidor


def test_analisar_abre_um_run_no_langsmith():
    assert is_traceable_function(cli._pedir_analise)


@pytest.fixture(scope="module")
def servidor():
    with ServidorA2AFalso() as falso:
        yield falso


@pytest.fixture(autouse=True)
def _ambiente(servidor, monkeypatch):
    monkeypatch.setenv("LITELLM_BASE_URL", servidor.url_base)
    monkeypatch.setenv("LITELLM_API_KEY", "sk-teste")
    monkeypatch.setenv("CARTEIRA_AGENTE_A2A", AGENTE)
    monkeypatch.setenv("CARTEIRA_TIMEOUT_ATIVO_S", "20")
    servidor.cabecalhos.clear()


def test_analisar_imprime_o_markdown_e_sai_com_zero(capsys):
    assert despachar(["analisar", "VALE3"]) == 0
    saida = capsys.readouterr()
    assert "Análise de VALE3" in saida.out
    assert "sessão no gateway: carteira-cli-VALE3-" in saida.err


def test_a_sessao_impressa_e_a_que_o_gateway_recebeu(servidor, capsys):
    despachar(["analisar", "VALE3"])
    sessao = next(l for l in capsys.readouterr().err.splitlines() if "sessão no gateway" in l).split(": ")[1]
    assert any(c.get("x-litellm-session-id") == sessao for c in servidor.cabecalhos)


def test_falha_da_analise_sai_com_um_e_diz_o_estado(capsys):
    assert despachar(["analisar", "FALH3"]) == 1
    saida = capsys.readouterr()
    assert saida.out == ""
    assert "falhou" in saida.err
    assert "FALH3" in saida.err


def test_ticker_invalido_nem_chama_o_agente(servidor, capsys):
    assert despachar(["analisar", "vale"]) == 2
    assert servidor.cabecalhos == []
    assert "fora do formato" in capsys.readouterr().err


def test_sem_argumento_conhecido_mostra_o_uso(capsys):
    assert despachar(["voar"]) == 2
    assert "uso:" in capsys.readouterr().err


@pytest.fixture(scope="module")
def servidor_mcp():
    with ServidorMCPFalso() as falso:
        yield falso


@pytest.fixture
def cliente_mcp_falso(servidor_mcp, monkeypatch):
    # O LITELLM_BASE_URL aponta para o A2A falso, então o MCP falso entra pelo cliente.
    monkeypatch.setattr(
        "fluxo_carteira.cli.cliente_do_ambiente",
        lambda: ClienteMCP(servidor_mcp.url, "sk-teste", "b3_finance-", 5.0),
    )


CARTEIRA_VALIDA = """\
investidor_id: teste
perfil: {limite_ativo_pct: 15.0, limite_setor_pct: 30.0}
posicoes:
  - {ticker: VALE3, quantidade: 100}
  - {ticker: FALH3, quantidade: 100}
"""


def _escrever(tmp_path, texto: str):
    caminho = tmp_path / "teste.yaml"
    caminho.write_text(texto, encoding="utf-8")
    return caminho


# cobre: 2026-11-16-carteira-diagnostico CA7
def test_diagnosticar_imprime_o_relatorio_com_o_ativo_que_falhou(tmp_path, servidor, cliente_mcp_falso, capsys):
    caminho = _escrever(tmp_path, CARTEIRA_VALIDA)
    assert despachar(["diagnosticar", str(caminho)]) == 0
    saida = capsys.readouterr()
    assert saida.out.startswith("[Diagnóstico da Carteira]")
    assert "### FALH3" in saida.out
    sessao = next(l for l in saida.err.splitlines() if "sessão no gateway" in l).split(": ")[1]
    assert sessao.startswith("carteira-teste-")
    assert any(c.get("x-litellm-session-id") == sessao for c in servidor.cabecalhos)


@pytest.mark.parametrize("conteudo", [None, "investidor_id: teste\nposicoes:\n  - {ticker: vale, quantidade: 100}\n"])
def test_carteira_invalida_ou_ausente_sai_com_dois_sem_chamar_o_agente(tmp_path, servidor, capsys, conteudo):
    if conteudo is None:
        caminho = tmp_path / "nao_existe.yaml"
    else:
        caminho = _escrever(tmp_path, conteudo)
    assert despachar(["diagnosticar", str(caminho)]) == 2
    assert str(caminho) in capsys.readouterr().err
    assert servidor.cabecalhos == []


def test_limite_de_janela_invalido_sai_com_dois(tmp_path, monkeypatch, servidor, capsys):
    monkeypatch.setenv("CARTEIRA_ANALISES_SIMULTANEAS", "0")
    caminho = _escrever(tmp_path, CARTEIRA_VALIDA)
    assert despachar(["diagnosticar", str(caminho)]) == 2
    assert "CARTEIRA_ANALISES_SIMULTANEAS" in capsys.readouterr().err


def test_gateway_fora_do_ar_sai_com_um_sem_expor_o_endereco(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("LITELLM_BASE_URL", "http://127.0.0.1:1")
    caminho = _escrever(tmp_path, CARTEIRA_VALIDA)
    assert despachar(["diagnosticar", str(caminho)]) == 1
    saida = capsys.readouterr()
    assert "o gateway não respondeu:" in saida.err
    assert "127.0.0.1" not in saida.err
    assert saida.out == ""


def test_diagnosticar_sem_caminho_mostra_o_uso(capsys):
    assert despachar(["diagnosticar"]) == 2
    assert "uso:" in capsys.readouterr().err


def test_sem_url_de_memoria_o_relatorio_traz_o_aviso(tmp_path, monkeypatch, servidor, cliente_mcp_falso, capsys):
    monkeypatch.delenv("CARTEIRA_MEMORIA_URL", raising=False)
    caminho = _escrever(tmp_path, CARTEIRA_VALIDA)
    assert despachar(["diagnosticar", str(caminho)]) == 0
    assert "- memória desligada: CARTEIRA_MEMORIA_URL não definida" in capsys.readouterr().out


def test_com_url_de_memoria_abre_o_store_e_nao_avisa(tmp_path, monkeypatch, servidor, cliente_mcp_falso, capsys):
    url = "postgresql://carteira_memoria:senha@postgres-agentes:5432/agentes"
    monkeypatch.setenv("CARTEIRA_MEMORIA_URL", url)
    abertos = []

    @contextmanager
    def abrir_falso(conexao, embeddings):
        abertos.append(conexao)
        yield InMemoryStore()

    monkeypatch.setattr("fluxo_carteira.cli.abrir_store", abrir_falso)
    caminho = _escrever(tmp_path, CARTEIRA_VALIDA)
    assert despachar(["diagnosticar", str(caminho)]) == 0
    assert abertos == [url]
    assert "memória desligada" not in capsys.readouterr().out


PERGUNTA_TIRAR = "e se eu tirar a VALE3?"
TESE_DITA = "Vou manter a EGIE3 pelos dividendos."


def _store_da_conversa() -> InMemoryStore:
    store = InMemoryStore(index={"dims": 8, "embed": EmbeddingFalso(), "fields": ["texto"]})
    gravar_perfil(store, PerfilInvestidor(investidor_id="teste", limite_ativo_pct=50.0))
    registro = RegistroDiagnostico(
        data="2026-12-10",
        sessao=None,
        pesos_ativos={"VALE3": 50.0, "PETR4": 30.0, "ITUB4": 20.0},
        setor_por_ativo={"VALE3": "Mineração", "PETR4": "Petróleo", "ITUB4": "Financeiro"},
    )
    gravar_diagnostico(store, "teste", registro)
    return store


@pytest.fixture
def conversa_falsa(monkeypatch):
    """Store, checkpointer, LLM e extração trocados por falsos; `chamadas` guarda o que a extração recebeu."""
    store = _store_da_conversa()
    chamadas = {"teses": []}

    @contextmanager
    def abrir_store_falso(conexao, embeddings):
        yield store

    @contextmanager
    def abrir_checkpointer_falso(conexao):
        yield InMemorySaver()

    def extrair_falso(llm, mensagens):
        chamadas["teses"].append(list(mensagens))
        return [TESE_DITA]

    monkeypatch.setenv("CARTEIRA_MEMORIA_URL", "postgresql://carteira_memoria:senha@postgres-agentes:5432/agentes")
    monkeypatch.setattr(cli, "abrir_store", abrir_store_falso)
    monkeypatch.setattr(cli, "abrir_checkpointer", abrir_checkpointer_falso)
    monkeypatch.setattr(
        cli,
        "criar_llm",
        lambda: FakeListChatModel(responses=["Sem a VALE3, a PETR4 passa a pesar 60,0%."]),
    )
    monkeypatch.setattr(conversa, "extrair_teses", extrair_falso)
    return store, chamadas


def test_conversar_sem_url_de_memoria_sai_com_dois(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("CARTEIRA_MEMORIA_URL", raising=False)
    caminho = _escrever(tmp_path, CARTEIRA_VALIDA)
    assert despachar(["conversar", str(caminho)]) == 2
    assert "a conversa precisa da memória: defina CARTEIRA_MEMORIA_URL" in capsys.readouterr().err


def test_conversar_responde_cada_pergunta_e_para_em_sair(tmp_path, monkeypatch, conversa_falsa, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(f"{PERGUNTA_TIRAR}\n\n  {TESE_DITA}  \nSAIR\ne se eu tirar a PETR4?\n"))
    caminho = _escrever(tmp_path, CARTEIRA_VALIDA)

    assert despachar(["conversar", str(caminho)]) == 0

    saida = capsys.readouterr().out
    assert saida.count("Sem VALE3, a carteira fica assim:") == 1
    assert saida.endswith(f"{RESPOSTA_FORA_DO_ESCOPO}\n\n")
    assert "Sem PETR4" not in saida


def test_conversar_grava_as_teses_ditas_e_avisa_quantas(tmp_path, monkeypatch, conversa_falsa, capsys):
    store, chamadas = conversa_falsa
    monkeypatch.setattr(sys, "stdin", io.StringIO(f"{PERGUNTA_TIRAR}\n{TESE_DITA}\nsair\n"))
    caminho = _escrever(tmp_path, CARTEIRA_VALIDA)

    assert despachar(["conversar", str(caminho)]) == 0

    mensagens = chamadas["teses"][0]
    assert [type(mensagem) for mensagem in mensagens] == [HumanMessage, AIMessage, HumanMessage, AIMessage]
    assert "teses gravadas: 1" in capsys.readouterr().err
    assert [valor["texto"] for valor in ler_teses_da_conversa(store, "teste")] == [TESE_DITA]


def test_conversar_sem_mensagem_do_investidor_nao_extrai_teses(tmp_path, monkeypatch, conversa_falsa):
    _, chamadas = conversa_falsa
    monkeypatch.setattr(sys, "stdin", io.StringIO("sair\n"))
    caminho = _escrever(tmp_path, CARTEIRA_VALIDA)

    assert despachar(["conversar", str(caminho)]) == 0
    assert chamadas["teses"] == []


def test_conversar_sem_thread_cria_uma_com_o_investidor_e_com_thread_usa_a_dada(
    tmp_path, monkeypatch, conversa_falsa, capsys
):
    caminho = _escrever(tmp_path, CARTEIRA_VALIDA)
    monkeypatch.setattr(sys, "stdin", io.StringIO("sair\n"))
    assert despachar(["conversar", str(caminho)]) == 0
    assert re.search(r"thread da conversa: conversa-teste-[0-9a-f]{8}", capsys.readouterr().err)

    monkeypatch.setattr(sys, "stdin", io.StringIO("sair\n"))
    assert despachar(["conversar", str(caminho), "--thread", "conversa-teste-abc12345"]) == 0
    assert "thread da conversa: conversa-teste-abc12345" in capsys.readouterr().err


def test_conversar_com_gateway_fora_sai_com_um_sem_expor_o_endereco(tmp_path, monkeypatch, conversa_falsa, capsys):
    def extrair_sem_gateway(llm, mensagens):
        raise httpx.ConnectError("falhou em http://127.0.0.1:1")

    monkeypatch.setattr(conversa, "extrair_teses", extrair_sem_gateway)
    monkeypatch.setattr(sys, "stdin", io.StringIO(f"{TESE_DITA}\n"))
    caminho = _escrever(tmp_path, CARTEIRA_VALIDA)

    assert despachar(["conversar", str(caminho)]) == 1
    saida = capsys.readouterr()
    assert "o gateway não respondeu: ConnectError" in saida.err
    assert "127.0.0.1" not in saida.err
