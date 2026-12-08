# cobre: 2026-11-16-carteira-diagnostico CA1
from pathlib import Path

import pytest

from fluxo_carteira.leitor import CarteiraInvalida, ler_carteira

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
