"""Testes do grafo do checkpointer: só o nó determinístico, sem modelo e sem rede."""

import sys
from pathlib import Path

PASTA_DO_ESTUDO = Path(__file__).resolve().parents[2] / "estudos" / "memoria"
sys.path.insert(0, str(PASTA_DO_ESTUDO))

import comum
import grafo_checkpointer
from comum import contar_recomendacoes


def test_ticker_da_pergunta_de_tirar():
    assert grafo_checkpointer.ticker_da_pergunta("e se eu tirar a VALE3?") == "VALE3"
    assert grafo_checkpointer.ticker_da_pergunta("e se eu tirar o ITUB4?") == "ITUB4"
    assert grafo_checkpointer.ticker_da_pergunta("e se eu tirar PETR4?") == "PETR4"
    assert grafo_checkpointer.ticker_da_pergunta("qual o peso da VALE3?") is None


def test_formato_decimal_com_virgula():
    assert grafo_checkpointer.formatar_pct(22.5) == "22,5%"
    assert grafo_checkpointer.formatar_pct(25.714) == "25,7%"


def test_recalcular_tira_o_ativo_e_lista_os_pesos():
    estado = {
        "carteira": comum.CARTEIRA_SESSAO_1,
        "pergunta": "e se eu tirar a VALE3?",
        "resposta": "",
    }
    resposta = grafo_checkpointer.recalcular(estado)["resposta"]
    assert "VALE3" not in resposta.split("\n", 1)[1]
    assert "ITUB4: 25,7%" in resposta
    assert "Financeiro" in resposta
    assert "25.7" not in resposta


def test_resposta_sem_verbo_de_recomendacao():
    for ticker in ("VALE3", "ABEV3"):
        estado = {
            "carteira": comum.CARTEIRA_SESSAO_1,
            "pergunta": f"e se eu tirar a {ticker}?",
            "resposta": "",
        }
        resposta = grafo_checkpointer.recalcular(estado)["resposta"]
        assert contar_recomendacoes([resposta]) == 0
        for palavra in ("reduzir", "vender", "comprar", "manter"):
            assert palavra not in resposta.lower()


def test_pergunta_fora_do_exemplo():
    estado = {
        "carteira": comum.CARTEIRA_SESSAO_1,
        "pergunta": "qual é o dólar hoje?",
        "resposta": "",
    }
    assert grafo_checkpointer.recalcular(estado) == {
        "resposta": "Pergunta fora do que este exemplo recalcula."
    }
