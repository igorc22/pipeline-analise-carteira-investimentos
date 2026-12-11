from datetime import date, timedelta
from pathlib import Path

import pytest
from dados import COTACOES, cotacoes_concentradas

from fluxo_carteira.leitor import ler_carteira
from fluxo_carteira.metricas import concentracao, risco_da_carteira
from fluxo_carteira.pesos import PesoAtivo, ResultadoAtivos, peso_por_ativo

EXEMPLO = Path(__file__).resolve().parent.parent / "carteiras" / "exemplo.yaml"

PADRAO = [0.01, -0.02, -0.015, 0.005, 0.0, 0.03]
DATAS = [(date(2026, 1, 1) + timedelta(days=i)).isoformat() for i in range(40)]


def _serie(retornos, inicio=100.0, datas=DATAS):
    fechamentos = [inicio]
    for r in retornos:
        fechamentos.append(fechamentos[-1] * (1 + r))
    return dict(zip(datas, fechamentos, strict=False))


RET_A = [PADRAO[i % 6] for i in range(30)]
SERIE_A = _serie(RET_A)
SERIE_B = _serie([r / 2 for r in RET_A])
SERIE_C = _serie([-r for r in RET_A])


def _ativos(**pesos):
    itens = [PesoAtivo(t, p * 100, p, None, None) for t, p in pesos.items()]
    return ResultadoAtivos(itens, sum(p * 100 for p in pesos.values()))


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


# cobre: 2026-12-09-metricas-da-carteira CA2
def test_risco_de_uma_serie_conhecida():
    risco = risco_da_carteira(_ativos(AAAA3=100.0), {"AAAA3": SERIE_A}, None, None)
    assert risco.pregoes == 30
    assert risco.volatilidade_anual_pct == pytest.approx(26.639354, abs=1e-6)
    assert risco.var95_dia_pct == pytest.approx(-2.0, abs=1e-6)
    assert risco.var95_dia_valor == pytest.approx(200.0, abs=1e-6)
    assert risco.drawdown_max_pct == pytest.approx(-3.47, abs=1e-6)
    assert risco.retorno_carteira_pct == pytest.approx(4.697143, abs=1e-6)
    assert risco.data_inicial == "2026-01-01"
    assert risco.data_final == "2026-01-31"


# cobre: 2026-12-09-metricas-da-carteira CA3
def test_contribuicao_soma_100():
    dois = risco_da_carteira(_ativos(AAAA3=50.0, BBBB3=50.0), {"AAAA3": SERIE_A, "BBBB3": SERIE_B}, None, None)
    assert dois.contribuicao_pct["AAAA3"] == pytest.approx(66.666667, abs=1e-6)
    assert dois.contribuicao_pct["BBBB3"] == pytest.approx(33.333333, abs=1e-6)
    assert sum(dois.contribuicao_pct.values()) == pytest.approx(100.0, abs=1e-6)

    unico = risco_da_carteira(_ativos(AAAA3=100.0), {"AAAA3": SERIE_A}, None, None)
    assert unico.contribuicao_pct == pytest.approx({"AAAA3": 100.0}, abs=1e-6)

    iguais = risco_da_carteira(_ativos(AAAA3=50.0, CCCC3=50.0), {"AAAA3": SERIE_A, "CCCC3": SERIE_A}, None, None)
    assert iguais.contribuicao_pct == pytest.approx({"AAAA3": 50.0, "CCCC3": 50.0}, abs=1e-6)


# cobre: 2026-12-09-metricas-da-carteira CA4
def test_correlacao_de_serie_igual_e_invertida():
    risco = risco_da_carteira(
        _ativos(AAAA3=40.0, BBBB3=30.0, CCCC3=30.0),
        {"AAAA3": SERIE_A, "BBBB3": SERIE_B, "CCCC3": SERIE_C},
        None,
        None,
    )
    primeiro = risco.pares_mais_correlacionados[0]
    assert (primeiro.primeiro, primeiro.segundo) == ("AAAA3", "BBBB3")
    assert primeiro.correlacao == pytest.approx(1.0, abs=1e-6)
    assert [(p.primeiro, p.segundo) for p in risco.pares_mais_correlacionados[1:]] == [
        ("AAAA3", "CCCC3"),
        ("BBBB3", "CCCC3"),
    ]
    assert [p.correlacao for p in risco.pares_mais_correlacionados[1:]] == pytest.approx([-1.0, -1.0], abs=1e-6)
    assert risco.correlacao_media == pytest.approx((1 - 1 - 1) / 3, abs=1e-6)


# cobre: 2026-12-09-metricas-da-carteira CA4
def test_correlacao_limita_a_cinco_pares():
    risco = risco_da_carteira(
        _ativos(A0003=1.0, A0004=1.0, A0005=1.0, A0006=1.0, B0003=1.0, C0003=1.0, C0004=1.0),
        {
            "A0003": SERIE_A,
            "A0004": SERIE_A,
            "A0005": SERIE_A,
            "A0006": SERIE_A,
            "B0003": SERIE_B,
            "C0003": SERIE_C,
            "C0004": SERIE_C,
        },
        None,
        None,
    )
    correlacoes = [p.correlacao for p in risco.pares_mais_correlacionados]
    assert len(correlacoes) == 5
    assert correlacoes == sorted(correlacoes, reverse=True)


# cobre: 2026-12-09-metricas-da-carteira CA5
def test_beta_e_retornos_contra_o_ibov_e_o_cdi():
    cdi = {d: 0.05 for d in DATAS}
    risco = risco_da_carteira(_ativos(AAAA3=100.0), {"AAAA3": SERIE_A}, SERIE_A, cdi)
    assert risco.beta == pytest.approx(1.0, abs=1e-6)
    assert risco.retorno_ibov_pct == pytest.approx(risco.retorno_carteira_pct, abs=1e-6)
    assert risco.retorno_cdi_pct == pytest.approx(1.510926, abs=1e-6)

    mistura = risco_da_carteira(
        _ativos(AAAA3=50.0, BBBB3=50.0), {"AAAA3": SERIE_A, "BBBB3": SERIE_B}, SERIE_A, None
    )
    assert mistura.beta == pytest.approx(0.75, abs=1e-6)


# cobre: 2026-12-09-metricas-da-carteira CA6
def test_ativo_com_historico_curto_sai_com_aviso():
    curto = dict(list(SERIE_B.items())[:10])
    risco = risco_da_carteira(
        _ativos(AAAA3=50.0, CURT3=50.0), {"AAAA3": SERIE_A, "CURT3": curto}, None, None
    )
    assert risco.tickers == ["AAAA3"]
    assert risco.peso_excluido_pct == pytest.approx(50.0)
    assert risco.pesos_pct == pytest.approx({"AAAA3": 100.0})
    unico = risco_da_carteira(_ativos(AAAA3=100.0), {"AAAA3": SERIE_A}, None, None)
    assert risco.volatilidade_anual_pct == pytest.approx(unico.volatilidade_anual_pct, abs=1e-6)
    assert any(a.startswith("CURT3: histórico insuficiente (10 fechamentos") for a in risco.avisos)


# cobre: 2026-12-09-metricas-da-carteira CA6
def test_poucas_datas_em_comum_da_sem_dado():
    primeiro = _serie(RET_A[:30], datas=DATAS[0:31])
    segundo = _serie(RET_A[:30], datas=DATAS[9:40])
    risco = risco_da_carteira(_ativos(AAAA3=50.0, BBBB3=50.0), {"AAAA3": primeiro, "BBBB3": segundo}, None, None)
    assert risco.pregoes == 0
    assert risco.volatilidade_anual_pct is None
    assert "risco da carteira sem dado: 22 datas em comum, o mínimo é 31" in risco.avisos

    vazio = risco_da_carteira(_ativos(AAAA3=100.0), {}, None, None)
    assert vazio.volatilidade_anual_pct is None
    assert "risco da carteira sem dado: nenhum ativo com histórico suficiente" in vazio.avisos


# cobre: 2026-12-09-metricas-da-carteira CA7
def test_ibov_curto_e_cdi_fora_do_periodo():
    ibov_curto = dict(list(SERIE_A.items())[:10])
    risco = risco_da_carteira(
        _ativos(AAAA3=100.0), {"AAAA3": SERIE_A}, ibov_curto, {"2025-12-31": 0.05}
    )
    assert risco.beta is None
    assert risco.retorno_ibov_pct is None
    assert risco.retorno_cdi_pct is None
    assert risco.volatilidade_anual_pct == pytest.approx(26.639354, abs=1e-6)
    assert any(a.startswith("IBOV: histórico insuficiente (10 fechamentos") for a in risco.avisos)
    assert "CDI: sem taxa no período do histórico, retorno do CDI fora do relatório" in risco.avisos
