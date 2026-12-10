# cobre: 2026-11-16-carteira-diagnostico CA2, CA3, CA4
from pathlib import Path

import pytest
from dados import COTACOES, SETOR_CONCENTRADO, SETORES, cotacoes_concentradas

from fluxo_carteira.leitor import ler_carteira
from fluxo_carteira.pesos import SEM_SETOR, peso_por_ativo, peso_por_setor

EXEMPLO = Path(__file__).resolve().parent.parent / "carteiras" / "exemplo.yaml"


@pytest.fixture
def carteira():
    return ler_carteira(EXEMPLO)


def test_peso_por_ativo_soma_100_e_ninguem_passa_do_limite(carteira):
    resultado = peso_por_ativo(carteira.posicoes, COTACOES, carteira.perfil.limite_ativo_pct)
    assert sum(item.peso_pct for item in resultado.itens) == pytest.approx(100.0)
    assert all(item.peso_pct <= 15.0 for item in resultado.itens)
    assert not any(item.acima_do_limite for item in resultado.itens)
    assert resultado.avisos == []


def test_variante_concentrada_passa_do_limite_por_ativo(carteira):
    resultado = peso_por_ativo(carteira.posicoes, cotacoes_concentradas(), 15.0)
    acima = {item.ticker for item in resultado.itens if item.acima_do_limite}
    assert acima == {"ITUB4", "B3SA3"}
    itau = next(item for item in resultado.itens if item.ticker == "ITUB4")
    assert itau.folga_pct == pytest.approx(15.0 - itau.peso_pct)
    assert itau.folga_pct < 0


def test_peso_por_setor_agrupa_pelo_setor_e_respeita_o_limite(carteira):
    resultado = peso_por_setor(carteira.posicoes, COTACOES, SETORES, carteira.perfil.limite_setor_pct)
    grupos = {g.setor: g for g in resultado.grupos}
    assert sum(g.peso_pct for g in resultado.grupos) == pytest.approx(100.0)
    assert set(grupos[SETOR_CONCENTRADO].tickers) == {"ITUB4", "B3SA3"}
    assert grupos[SETOR_CONCENTRADO].peso_pct == pytest.approx(17.0, abs=0.1)
    assert all(g.peso_pct <= 30.0 for g in resultado.grupos)
    assert not any(g.acima_do_limite for g in resultado.grupos)


def test_variante_concentrada_passa_do_limite_por_setor(carteira):
    resultado = peso_por_setor(carteira.posicoes, cotacoes_concentradas(), SETORES, 30.0)
    financeiro = next(g for g in resultado.grupos if g.setor == SETOR_CONCENTRADO)
    assert financeiro.peso_pct > 30.0
    assert financeiro.acima_do_limite is True
    assert financeiro.folga_pct < 0


def test_posicao_sem_cotacao_vira_aviso_e_fica_fora_da_soma(carteira):
    cotacoes = {**COTACOES, "VALE3": None}
    resultado = peso_por_ativo(carteira.posicoes, cotacoes, 15.0)
    vale = next(item for item in resultado.itens if item.ticker == "VALE3")
    assert vale.peso_pct is None
    assert vale.acima_do_limite is None
    assert any("VALE3" in aviso for aviso in resultado.avisos)
    outros = [item.peso_pct for item in resultado.itens if item.ticker != "VALE3"]
    assert sum(outros) == pytest.approx(100.0)


def test_cotacao_ausente_do_dicionario_tambem_e_sem_cotacao(carteira):
    cotacoes = {t: c for t, c in COTACOES.items() if t != "TOTS3"}
    resultado = peso_por_ativo(carteira.posicoes, cotacoes, 15.0)
    assert next(i for i in resultado.itens if i.ticker == "TOTS3").peso_pct is None


def test_ativo_sem_setor_vai_para_o_grupo_proprio_sem_comparar(carteira):
    setores = {**SETORES, "TOTS3": None}
    resultado = peso_por_setor(carteira.posicoes, COTACOES, setores, 30.0)
    grupo = next(g for g in resultado.grupos if g.setor == SEM_SETOR)
    assert grupo.tickers == ["TOTS3"]
    assert grupo.acima_do_limite is None
    assert grupo.folga_pct is None
    assert any("TOTS3" in aviso for aviso in resultado.avisos)
    assert SEM_SETOR == "sem setor informado"


def test_sem_cotacao_fica_fora_do_peso_por_setor(carteira):
    cotacoes = {**COTACOES, "ITUB4": None}
    resultado = peso_por_setor(carteira.posicoes, cotacoes, SETORES, 30.0)
    assert any("ITUB4" in aviso for aviso in resultado.avisos)
    financeiro = next(g for g in resultado.grupos if g.setor == SETOR_CONCENTRADO)
    assert financeiro.tickers == ["B3SA3"]


def test_limite_nao_declarado_vira_aviso_sem_comparacao(carteira):
    resultado = peso_por_ativo(carteira.posicoes, COTACOES, None)
    assert all(item.acima_do_limite is None and item.folga_pct is None for item in resultado.itens)
    assert any("limite por ativo" in aviso for aviso in resultado.avisos)
    por_setor = peso_por_setor(carteira.posicoes, COTACOES, SETORES, None)
    assert any("limite por setor" in aviso for aviso in por_setor.avisos)


def test_total_zero_nao_divide_por_zero(carteira):
    resultado = peso_por_ativo(carteira.posicoes, dict.fromkeys(COTACOES), 15.0)
    assert all(item.peso_pct is None for item in resultado.itens)
    assert resultado.avisos
