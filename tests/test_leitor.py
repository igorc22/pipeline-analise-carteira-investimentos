# cobre: 2026-11-16-carteira-diagnostico CA1
import re
from pathlib import Path

import pytest

from fluxo_carteira.leitor import CarteiraInvalida, ler_carteira, ler_carteira_de_texto

EXEMPLO = Path(__file__).resolve().parent.parent / "carteiras" / "exemplo.yaml"

CABECALHO = "investidor_id: teste\nperfil: {limite_ativo_pct: 15.0, limite_setor_pct: 30.0}\nposicoes:\n"


def _carteira(tmp_path, linhas: str):
    arquivo = tmp_path / "c.yaml"
    arquivo.write_text(CABECALHO + linhas, encoding="utf-8")
    return arquivo


def test_exemplo_tem_12_posicoes_e_o_perfil():
    carteira = ler_carteira(EXEMPLO)
    assert len(carteira.posicoes) == 12
    assert carteira.perfil.investidor_id == "exemplo"
    assert carteira.perfil.limite_ativo_pct == 15.0
    assert carteira.perfil.limite_setor_pct == 30.0


def test_limite_ausente_vira_none(tmp_path):
    arquivo = tmp_path / "c.yaml"
    arquivo.write_text("investidor_id: x\nposicoes:\n  - {ticker: VALE3, quantidade: 1}\n", encoding="utf-8")
    carteira = ler_carteira(arquivo)
    assert carteira.perfil.limite_ativo_pct is None
    assert carteira.posicoes[0].preco_medio is None


@pytest.mark.parametrize("ticker", ["VALE", "vale3", "VALE333", "VAL3", "VALE-3"])
def test_ticker_fora_do_formato_e_recusado_com_o_ticker(tmp_path, ticker):
    arquivo = _carteira(tmp_path, f"  - {{ticker: '{ticker}', quantidade: 10}}\n")
    with pytest.raises(CarteiraInvalida, match=ticker):
        ler_carteira(arquivo)


def test_ticker_repetido_e_recusado_com_o_ticker(tmp_path):
    arquivo = _carteira(tmp_path, "  - {ticker: VALE3, quantidade: 10}\n  - {ticker: VALE3, quantidade: 5}\n")
    with pytest.raises(CarteiraInvalida, match="VALE3"):
        ler_carteira(arquivo)


@pytest.mark.parametrize("quantidade", [0, -5])
def test_quantidade_nao_positiva_e_recusada_com_o_ticker(tmp_path, quantidade):
    arquivo = _carteira(tmp_path, f"  - {{ticker: PETR4, quantidade: {quantidade}}}\n")
    with pytest.raises(CarteiraInvalida, match="PETR4"):
        ler_carteira(arquivo)


def test_arquivo_inexistente_e_yaml_quebrado_viram_carteira_invalida(tmp_path):
    with pytest.raises(CarteiraInvalida):
        ler_carteira(tmp_path / "nao-existe.yaml")
    quebrado = tmp_path / "q.yaml"
    quebrado.write_text("investidor_id: [\n", encoding="utf-8")
    with pytest.raises(CarteiraInvalida):
        ler_carteira(quebrado)


def _com_perfil(tmp_path, perfil: str, posicoes: str = "  - {ticker: VALE3, quantidade: 10}\n"):
    arquivo = tmp_path / "c.yaml"
    arquivo.write_text(f"investidor_id: teste\nperfil:\n{perfil}posicoes:\n{posicoes}", encoding="utf-8")
    return arquivo


def test_exemplo_traz_horizonte_restricao_acompanhamento_e_teses():
    perfil = ler_carteira(EXEMPLO).perfil
    assert perfil.horizonte_anos == 10
    assert [(r.nome, r.tickers) for r in perfil.restricoes] == [("sem estatais", ["BBAS3", "PETR4", "CMIG4"])]
    assert perfil.acompanhamento == ["PRIO3"]
    teses = {t.ticker: t for t in perfil.teses}
    assert teses["EGIE3"].texto == "Comprei pelos dividendos."
    assert teses["EGIE3"].indicador == "dividend_yield"
    assert teses["WEGE3"].texto == "Exportação e motores elétricos."
    assert teses["WEGE3"].indicador is None


def test_carteira_sem_os_campos_novos_continua_valida(tmp_path):
    perfil = ler_carteira(_carteira(tmp_path, "  - {ticker: VALE3, quantidade: 10}\n")).perfil
    assert perfil.horizonte_anos is None
    assert perfil.restricoes == []
    assert perfil.acompanhamento == []
    assert perfil.teses == []


@pytest.mark.parametrize("horizonte", ["0", "-3"])
def test_horizonte_nao_positivo_e_recusado(tmp_path, horizonte):
    arquivo = _com_perfil(tmp_path, f"  horizonte_anos: {horizonte}\n")
    with pytest.raises(CarteiraInvalida, match="horizonte"):
        ler_carteira(arquivo)


@pytest.mark.parametrize("ticker", ["VALE", "vale3"])
def test_ticker_de_restricao_fora_do_formato_e_recusado(tmp_path, ticker):
    perfil = f"  restricoes:\n    - {{nome: sem x, tickers: [{ticker}]}}\n"
    with pytest.raises(CarteiraInvalida, match=ticker):
        ler_carteira(_com_perfil(tmp_path, perfil))


def test_ticker_repetido_em_restricao_e_recusado(tmp_path):
    perfil = "  restricoes:\n    - {nome: sem x, tickers: [VALE3, VALE3]}\n"
    with pytest.raises(CarteiraInvalida, match="VALE3"):
        ler_carteira(_com_perfil(tmp_path, perfil))


def test_restricao_sem_nome_ou_sem_ticker_e_recusada(tmp_path):
    with pytest.raises(CarteiraInvalida):
        ler_carteira(_com_perfil(tmp_path, '  restricoes:\n    - {nome: "", tickers: [VALE3]}\n'))
    with pytest.raises(CarteiraInvalida):
        ler_carteira(_com_perfil(tmp_path, "  restricoes:\n    - {nome: sem x, tickers: []}\n"))


def test_acompanhamento_fora_do_formato_e_recusado(tmp_path):
    with pytest.raises(CarteiraInvalida, match="vale"):
        ler_carteira(_com_perfil(tmp_path, "  acompanhamento: [vale]\n"))


def test_tese_de_ativo_fora_da_carteira_e_recusada_com_a_mensagem(tmp_path):
    perfil = '  teses:\n    - {ticker: PRIO3, texto: "Aposta em petróleo."}\n'
    with pytest.raises(CarteiraInvalida, match=re.escape("PRIO3: tese de um ativo fora da carteira")):
        ler_carteira(_com_perfil(tmp_path, perfil))


def test_tese_com_ticker_fora_do_formato_e_recusada(tmp_path):
    perfil = '  teses:\n    - {ticker: VALE, texto: "Minério."}\n'
    with pytest.raises(CarteiraInvalida, match="VALE"):
        ler_carteira(_com_perfil(tmp_path, perfil))


def test_tese_com_texto_vazio_e_recusada(tmp_path):
    perfil = '  teses:\n    - {ticker: VALE3, texto: ""}\n'
    with pytest.raises(CarteiraInvalida):
        ler_carteira(_com_perfil(tmp_path, perfil))


def test_indicador_desconhecido_na_tese_e_recusado_com_o_ticker(tmp_path):
    perfil = '  teses:\n    - {ticker: VALE3, texto: "Minério.", indicador: ev_ebitda}\n'
    with pytest.raises(CarteiraInvalida, match="VALE3.*ev_ebitda"):
        ler_carteira(_com_perfil(tmp_path, perfil))


@pytest.mark.parametrize("indicador", ["dividend_yield", "pl", "roe"])
def test_indicador_conhecido_na_tese_e_aceito(tmp_path, indicador):
    perfil = f'  teses:\n    - {{ticker: VALE3, texto: "Minério.", indicador: {indicador}}}\n'
    assert ler_carteira(_com_perfil(tmp_path, perfil)).perfil.teses[0].indicador == indicador


def test_texto_com_ticker_fora_do_formato_e_recusado_com_o_nome_e_sem_disco(tmp_path, monkeypatch):
    # O painel lê o YAML do upload sem gravá-lo: a mensagem cita o nome dado, e nada aparece no disco.
    texto = CABECALHO + "  - {ticker: VALE, quantidade: 10}\n"
    with pytest.raises(CarteiraInvalida, match=re.escape("upload.yaml: ticker fora do formato da B3: 'VALE'")):
        ler_carteira_de_texto(texto, "upload.yaml")
    assert list(tmp_path.iterdir()) == []
