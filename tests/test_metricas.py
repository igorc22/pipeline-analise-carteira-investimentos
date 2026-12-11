from pathlib import Path

import pytest
from dados import COTACOES, cotacoes_concentradas

from fluxo_carteira.leitor import ler_carteira
from fluxo_carteira.metricas import concentracao
from fluxo_carteira.pesos import PesoAtivo, ResultadoAtivos, peso_por_ativo

EXEMPLO = Path(__file__).resolve().parent.parent / "carteiras" / "exemplo.yaml"


def _resultado_com_pesos(pesos: list[float]) -> ResultadoAtivos:
    itens = [PesoAtivo(f"AT{i}3", None, p, None, None) for i, p in enumerate(pesos)]
    return ResultadoAtivos(itens, 0.0)


# cobre: 2026-12-09-metricas-da-carteira CA1
def test_concentracao_da_carteira_de_exemplo():
    posicoes = ler_carteira(EXEMPLO).posicoes
    exemplo = concentracao(peso_por_ativo(posicoes, COTACOES, 15.0))
    assert exemplo.herfindahl == pytest.approx(0.083710, abs=1e-6)
    assert exemplo.posicoes_efetivas == pytest.approx(11.946025, abs=1e-6)
    assert exemplo.cinco_maiores_pct == pytest.approx(44.212635, abs=1e-6)

    concentrada = concentracao(peso_por_ativo(posicoes, cotacoes_concentradas(), 15.0))
    assert concentrada.herfindahl == pytest.approx(0.101434, abs=1e-6)
    assert concentrada.posicoes_efetivas == pytest.approx(9.858605, abs=1e-6)
    assert concentrada.cinco_maiores_pct == pytest.approx(55.441069, abs=1e-6)


# cobre: 2026-12-09-metricas-da-carteira CA1
def test_concentracao_sem_peso_e_none():
    resultado = ResultadoAtivos([PesoAtivo("VALE3", None, None, None, None)], 0.0)
    assert concentracao(resultado).herfindahl is None
    assert concentracao(resultado).posicoes_efetivas is None
    assert concentracao(resultado).cinco_maiores_pct is None


# cobre: 2026-12-09-metricas-da-carteira CA1
def test_concentracao_com_menos_de_cinco_posicoes():
    metricas = concentracao(_resultado_com_pesos([60.0, 40.0]))
    assert metricas.herfindahl == pytest.approx(0.52)
    assert metricas.cinco_maiores_pct == pytest.approx(100.0)
