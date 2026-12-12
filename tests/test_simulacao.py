"""Recálculo da carteira sem alguns ativos, sobre o último diagnóstico gravado. Função pura, sem rede."""

import pytest

from fluxo_carteira.comparacao import Violacao
from fluxo_carteira.memoria import RegistroDiagnostico
from fluxo_carteira.modelos import PerfilInvestidor, Restricao
from fluxo_carteira.simulacao import SEM_SETOR, simular_sem


def _registro(pesos: dict[str, float], setores: dict[str, str] | None = None) -> RegistroDiagnostico:
    return RegistroDiagnostico(
        data="2026-12-10",
        sessao=None,
        pesos_ativos=pesos,
        pesos_setores={},
        setor_por_ativo=setores or {},
    )


def _perfil(**campos) -> PerfilInvestidor:
    return PerfilInvestidor(investidor_id="ana", **campos)


def test_pesos_sem_o_ativo_renormalizam_para_100():
    registro = _registro({"VALE3": 50.0, "PETR4": 30.0, "ITUB4": 20.0})

    sim = simular_sem(registro, _perfil(), ["VALE3"])

    assert sim.pesos_ativos == pytest.approx({"PETR4": 60.0, "ITUB4": 40.0})
    assert sim.removidos == ["VALE3"]
    assert sim.ignorados == []


def test_setor_soma_os_pesos_renormalizados():
    registro = _registro(
        {"VALE3": 50.0, "PETR4": 30.0, "ITUB4": 20.0},
        {"VALE3": "Mineração", "PETR4": "Petróleo", "ITUB4": "Financeiro"},
    )

    sim = simular_sem(registro, _perfil(), ["VALE3"])

    assert sim.pesos_setores == pytest.approx({"Petróleo": 60.0, "Financeiro": 40.0})


def test_ativo_sem_setor_vai_para_sem_setor():
    registro = _registro({"VALE3": 50.0, "PETR4": 30.0, "ITUB4": 20.0}, {"VALE3": "Mineração", "PETR4": "Petróleo"})

    sim = simular_sem(registro, _perfil(), ["VALE3"])

    assert sim.pesos_setores == pytest.approx({"Petróleo": 60.0, SEM_SETOR: 40.0})


def test_registro_antigo_sem_setores_deixa_os_setores_sem_dado():
    # Antes da entrega 2 o registro não guardava o setor: agrupar tudo em "Sem setor" daria 100% num setor só.
    registro = _registro({"PETR4": 60.0, "ITUB4": 40.0})

    sim = simular_sem(registro, _perfil(), [])

    assert sim.pesos_setores == {}


def test_limite_de_ativo_marca_o_que_passa_do_limite():
    registro = _registro({"VALE3": 50.0, "PETR4": 30.0, "ITUB4": 20.0})

    sim = simular_sem(registro, _perfil(limite_ativo_pct=50.0), ["VALE3"])

    assert sim.acima_limite_ativos == ["PETR4"]


def test_limite_de_setor_marca_o_setor_que_passa_do_limite():
    registro = _registro(
        {"VALE3": 50.0, "PETR4": 30.0, "ITUB4": 20.0},
        {"VALE3": "Mineração", "PETR4": "Petróleo", "ITUB4": "Financeiro"},
    )

    sim = simular_sem(registro, _perfil(limite_setor_pct=50.0), ["VALE3"])

    assert sim.acima_limite_setores == ["Petróleo"]


def test_limite_none_nao_marca_nada():
    registro = _registro({"VALE3": 50.0, "PETR4": 30.0, "ITUB4": 20.0})

    sim = simular_sem(registro, _perfil(), ["VALE3"])

    assert sim.acima_limite_ativos == []
    assert sim.acima_limite_setores == []


def test_herfindahl_e_posicoes_efetivas_sem_arredondar():
    registro = _registro({"VALE3": 50.0, "PETR4": 30.0, "ITUB4": 20.0})

    sim = simular_sem(registro, _perfil(), ["VALE3"])

    assert sim.herfindahl == pytest.approx(0.52)
    assert sim.posicoes_efetivas == pytest.approx(1 / 0.52)


def test_restricao_some_quando_o_ticker_sai():
    registro = _registro({"VALE3": 50.0, "PETR4": 30.0, "ITUB4": 20.0})
    perfil = _perfil(restricoes=[Restricao(nome="Estatais", tickers=["VALE3", "PETR4"])])

    sim = simular_sem(registro, perfil, ["VALE3"])

    assert sim.violacoes == [Violacao("Estatais", ["PETR4"])]


def test_ticker_que_nao_esta_no_registro_vai_para_ignorados():
    registro = _registro({"VALE3": 50.0, "PETR4": 30.0, "ITUB4": 20.0})

    sim = simular_sem(registro, _perfil(), ["VALE3", "ZZZZ3"])

    assert sim.ignorados == ["ZZZZ3"]
    assert sim.removidos == ["VALE3"]


def test_sem_ativo_sobrando_pesos_vazios_e_concentracao_none():
    registro = _registro({"VALE3": 100.0})

    sim = simular_sem(registro, _perfil(), ["VALE3"])

    assert sim.pesos_ativos == {}
    assert sim.pesos_setores == {}
    assert sim.herfindahl is None
    assert sim.posicoes_efetivas is None


def test_registro_sem_setor_deixa_setores_sem_dado_e_sem_limite():
    from fluxo_carteira.memoria import RegistroDiagnostico
    from fluxo_carteira.modelos import PerfilInvestidor
    from fluxo_carteira.simulacao import simular_sem

    registro = RegistroDiagnostico(data="2026-12-10", sessao=None, pesos_ativos={"A": 50.0, "B": 30.0, "C": 20.0})
    perfil = PerfilInvestidor(investidor_id="x", limite_setor_pct=30.0)
    sim = simular_sem(registro, perfil, ["A"])
    assert sim.pesos_setores == {}
    assert sim.acima_limite_setores == []


def test_sem_setor_nunca_fica_acima_do_limite():
    from fluxo_carteira.memoria import RegistroDiagnostico
    from fluxo_carteira.modelos import PerfilInvestidor
    from fluxo_carteira.simulacao import SEM_SETOR, simular_sem

    registro = RegistroDiagnostico(
        data="2026-12-10", sessao=None, pesos_ativos={"A": 50.0, "B": 50.0}, setor_por_ativo={"A": "Energia"}
    )
    sim = simular_sem(registro, PerfilInvestidor(investidor_id="x", limite_setor_pct=10.0), [])
    assert sim.pesos_setores[SEM_SETOR] == 50.0
    assert sim.acima_limite_setores == ["Energia"]

