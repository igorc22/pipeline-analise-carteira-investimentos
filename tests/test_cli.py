from contextlib import contextmanager

import pytest
from langgraph.store.memory import InMemoryStore
from langsmith.run_helpers import is_traceable_function
from servidor_a2a_falso import AGENTE, ServidorA2AFalso
from servidor_mcp_falso import ServidorMCPFalso

from fluxo_carteira import cli
from fluxo_carteira.cli import despachar
from fluxo_carteira.mcp_b3 import ClienteMCP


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
