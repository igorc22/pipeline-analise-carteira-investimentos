import pytest
from servidor_a2a_falso import AGENTE, ServidorA2AFalso

from fluxo_carteira.cli import despachar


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
