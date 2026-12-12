from pathlib import Path

from fluxo_carteira.comparacao import (
    Diferenca,
    Violacao,
    diferenca_de_pesos,
    restricoes_violadas,
)
from fluxo_carteira.leitor import ler_carteira
from fluxo_carteira.modelos import Restricao

EXEMPLO = Path(__file__).resolve().parent.parent / "carteiras" / "exemplo.yaml"


# cobre: 2026-12-10-memoria-da-carteira CA1
def test_diferenca_de_pesos_une_os_nomes_e_calcula_a_diferenca():
    diferencas = diferenca_de_pesos({"A": 10.0, "B": 20.0}, {"B": 25.5, "C": 5.0})
    assert diferencas == [
        Diferenca("A", 10.0, None, None),
        Diferenca("B", 20.0, 25.5, 5.5),
        Diferenca("C", None, 5.0, None),
    ]


# cobre: 2026-12-10-memoria-da-carteira CA2
def test_restricao_com_ticker_na_carteira_lista_so_os_que_estao_nela():
    carteira = ler_carteira(EXEMPLO)
    tickers = [p.ticker for p in carteira.posicoes]
    restricao = carteira.perfil.restricoes[0]
    assert restricoes_violadas(tickers, [restricao]) == [Violacao("sem estatais", ["PETR4"])]


# cobre: 2026-12-10-memoria-da-carteira CA2
def test_restricao_sem_ticker_na_carteira_da_lista_vazia():
    restricao = Restricao(nome="sem bancos", tickers=["BBDC4"])
    assert restricoes_violadas(["VALE3", "ITUB4"], [restricao]) == [Violacao("sem bancos", [])]


# cobre: 2026-12-10-memoria-da-carteira CA2
def test_uma_violacao_por_restricao_na_ordem_declarada():
    restricoes = [
        Restricao(nome="sem estatais", tickers=["PETR4", "BBAS3"]),
        Restricao(nome="sem mineradoras", tickers=["VALE3"]),
    ]
    achadas = restricoes_violadas(["VALE3", "PETR4", "ITUB4"], restricoes)
    assert achadas == [
        Violacao("sem estatais", ["PETR4"]),
        Violacao("sem mineradoras", ["VALE3"]),
    ]


# cobre: 2026-12-10-memoria-da-carteira CA2
def test_tickers_saem_na_ordem_da_carteira_e_nao_da_restricao():
    restricao = Restricao(nome="sem estatais", tickers=["PETR4", "BBAS3"])
    achadas = restricoes_violadas(["VALE3", "BBAS3", "PETR4"], [restricao])
    assert achadas == [Violacao("sem estatais", ["BBAS3", "PETR4"])]
