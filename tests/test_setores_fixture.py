import json
from pathlib import Path

from fluxo_carteira.leitor import ler_carteira

RAIZ = Path(__file__).resolve().parent.parent


def test_fixture_cobre_os_ativos_do_exemplo_com_setor_e_subsetor():
    # Contrato da decisão do peso por setor: nenhum ativo do exemplo pode vir sem setor.
    tickers = {p.ticker for p in ler_carteira(RAIZ / "carteiras" / "exemplo.yaml").posicoes}
    fixture = json.loads((RAIZ / "tests" / "fixtures" / "setores_exemplo.json").read_text(encoding="utf-8"))
    assert set(fixture["setores"]) == tickers
    for ticker, campos in fixture["setores"].items():
        assert campos["setor"].strip(), f"{ticker} sem setor"
        assert campos["subsetor"].strip(), f"{ticker} sem subsetor"
