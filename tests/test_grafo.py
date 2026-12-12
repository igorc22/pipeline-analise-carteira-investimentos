"""Janela de análises simultâneas do grafo, o servidor A2A falso com análises em paralelo e o grafo da carteira."""

import asyncio
from datetime import date

import pytest
from langgraph.store.memory import InMemoryStore
from servidor_a2a_falso import AGENTE, ServidorA2AFalso
from servidor_mcp_falso import ServidorMCPFalso
from test_memoria import EmbeddingFalso

from fluxo_carteira import grafo, relatorio
from fluxo_carteira.a2a_b3 import ClienteA2A
from fluxo_carteira.grafo import (
    VARIAVEL_JANELA,
    analises_simultaneas_do_ambiente,
    diagnosticar,
)
from fluxo_carteira.mcp_b3 import ClienteMCP
from fluxo_carteira.memoria import gravar_teses_da_conversa
from fluxo_carteira.modelos import Carteira, PerfilInvestidor, Posicao, Tese
from fluxo_carteira.rastreio import sessao_da_execucao
from fluxo_carteira.relatorio import AVISO_FIXO


@pytest.fixture(scope="module")
def servidor_a2a():
    with ServidorA2AFalso() as falso:
        yield falso


@pytest.fixture(scope="module")
def servidor_mcp():
    with ServidorMCPFalso() as falso:
        yield falso


def _carteira(*tickers, limite_ativo=None, limite_setor=None):
    perfil = PerfilInvestidor(investidor_id="teste", limite_ativo_pct=limite_ativo, limite_setor_pct=limite_setor)
    return Carteira(perfil=perfil, posicoes=[Posicao(ticker=t, quantidade=100) for t in tickers])


async def _rodar(servidor_mcp, servidor_a2a, carteira, timeout_s=20.0, janela=12, store=None):
    mcp = ClienteMCP(servidor_mcp.url, "sk-teste", "b3_finance-", 5.0)
    async with ClienteA2A(servidor_a2a.url_base, AGENTE, "sk-teste", timeout_s) as a2a:
        return await diagnosticar(carteira, mcp, a2a, janela, store=store)


def _carteira_com(quantidades: dict[str, int], teses: list[Tese] | None = None) -> Carteira:
    perfil = PerfilInvestidor(investidor_id="teste", teses=teses or [])
    return Carteira(perfil=perfil, posicoes=[Posicao(ticker=t, quantidade=q) for t, q in quantidades.items()])


def _store_de_memoria() -> InMemoryStore:
    return InMemoryStore(index={"dims": 8, "embed": EmbeddingFalso(), "fields": ["texto"]})


def test_janela_sem_variavel_vale_4(monkeypatch):
    monkeypatch.delenv(VARIAVEL_JANELA, raising=False)
    assert analises_simultaneas_do_ambiente() == 4


def test_janela_le_o_valor_da_variavel(monkeypatch):
    monkeypatch.setenv(VARIAVEL_JANELA, "3")
    assert analises_simultaneas_do_ambiente() == 3


@pytest.mark.parametrize("valor", ["0", "-1", "abc"])
def test_janela_invalida_levanta_erro_com_o_nome_da_variavel(monkeypatch, valor):
    monkeypatch.setenv(VARIAVEL_JANELA, valor)
    with pytest.raises(ValueError, match=VARIAVEL_JANELA):
        analises_simultaneas_do_ambiente()


@pytest.mark.asyncio
async def test_analises_em_paralelo_chegam_juntas_ao_agente(servidor_a2a):
    async with ClienteA2A(servidor_a2a.url_base, AGENTE, "sk-teste", 20.0) as cliente:
        resultados = await asyncio.gather(
            cliente.analisar("DEMO3"), cliente.analisar("DEMO4"), cliente.analisar("DEMO5")
        )
    assert servidor_a2a.maximo_simultaneo >= 2
    assert [resultado.estado for resultado in resultados] == ["concluida"] * 3


@pytest.mark.asyncio
async def test_semjson_conclui_sem_relatorio_em_json(servidor_a2a):
    async with ClienteA2A(servidor_a2a.url_base, AGENTE, "sk-teste", 20.0) as cliente:
        resultado = await cliente.analisar("SEMJ3")
    assert resultado.estado == "concluida"
    assert resultado.markdown
    assert resultado.relatorio is None


@pytest.mark.asyncio
async def test_vazio_sem_artefato_vira_resposta_invalida(servidor_a2a):
    async with ClienteA2A(servidor_a2a.url_base, AGENTE, "sk-teste", 20.0) as cliente:
        resultado = await cliente.analisar("VAZI3")
    assert resultado.estado == "resposta_invalida"


# cobre: 2026-11-16-carteira-diagnostico CA5
@pytest.mark.asyncio
async def test_relatorio_traz_rotulo_aviso_fixo_e_analises(servidor_mcp, servidor_a2a):
    texto = await _rodar(servidor_mcp, servidor_a2a, _carteira("VALE3", "ITUB4"))
    assert texto.startswith("[Diagnóstico da Carteira]")
    assert AVISO_FIXO in texto
    assert "### VALE3" in texto
    assert "### ITUB4" in texto
    assert texto.count("Resumo: Resumo") == 2


# cobre: 2026-11-16-carteira-diagnostico CA7
@pytest.mark.asyncio
async def test_falha_de_uma_acao_vira_aviso_e_nao_derruba_as_outras(servidor_mcp, servidor_a2a):
    texto = await _rodar(servidor_mcp, servidor_a2a, _carteira("VALE3", "ITUB4", "FALH3"))
    assert "### FALH3\n\nanálise indisponível: falhou" in texto
    secao_avisos = texto.split("## Avisos", 1)[1]
    assert "- FALH3: análise falhou: Erro ao analisar FALH3: RuntimeError" in secao_avisos
    assert texto.count("Resumo: Resumo") == 2


# cobre: 2026-11-16-carteira-diagnostico CA7
@pytest.mark.asyncio
async def test_tempo_esgotado_vira_aviso_com_o_ticker(servidor_mcp, servidor_a2a):
    texto = await _rodar(servidor_mcp, servidor_a2a, _carteira("VALE3", "LENT3"), timeout_s=3.0)
    assert "### LENT3\n\nanálise indisponível: tempo_esgotado" in texto
    secao_avisos = texto.split("## Avisos", 1)[1]
    assert any(linha.startswith("- LENT3: análise tempo_esgotado") for linha in secao_avisos.splitlines())
    assert "Resumo: Resumo" in texto


# cobre: 2026-11-16-carteira-diagnostico CA7
@pytest.mark.asyncio
async def test_ativo_sem_cotacao_sai_com_sem_dado_e_aviso(servidor_mcp, servidor_a2a):
    texto = await _rodar(servidor_mcp, servidor_a2a, _carteira("VALE3", "ITUB4", "ERRO3"))
    linha_erro = next(linha for linha in texto.splitlines() if linha.startswith("| ERRO3 |"))
    assert "sem dado" in linha_erro
    assert "sem cotação" in linha_erro
    assert "ERRO3" in texto.split("## Avisos", 1)[1]
    for ticker in ("VALE3", "ITUB4"):
        linha = next(linha for linha in texto.splitlines() if linha.startswith(f"| {ticker} |"))
        assert "50,0%" in linha


@pytest.mark.asyncio
async def test_janela_limita_analises_simultaneas(servidor_mcp, servidor_a2a):
    tickers = ["DEMO3", "DEMO4", "DEMO5", "DEMO6", "DEMO7"]
    servidor_a2a.maximo_simultaneo = 0
    await _rodar(servidor_mcp, servidor_a2a, _carteira(*tickers), janela=2)
    assert servidor_a2a.maximo_simultaneo <= 2

    servidor_a2a.maximo_simultaneo = 0
    await _rodar(servidor_mcp, servidor_a2a, _carteira(*tickers), janela=12)
    assert servidor_a2a.maximo_simultaneo > 2


# cobre: 2026-11-16-carteira-diagnostico CA7
@pytest.mark.asyncio
async def test_relatorio_e_montado_uma_vez_com_analise_sem_json(monkeypatch, servidor_mcp, servidor_a2a):
    original = relatorio.montar_relatorio
    chamadas = []

    def embrulho(*args, **kwargs):
        chamadas.append(args)
        return original(*args, **kwargs)

    monkeypatch.setattr(relatorio, "montar_relatorio", embrulho)
    texto = await _rodar(servidor_mcp, servidor_a2a, _carteira("VALE3", "SEMJ3"))
    assert len(chamadas) == 1
    assert "Resumo: Resumo" in texto
    assert "Análise de SEMJ3" in texto


class _GrafoFalso:
    def __init__(self):
        self.configs = []

    async def ainvoke(self, entrada, config):
        self.configs.append(config)
        return {"relatorio": "ok"}


@pytest.mark.asyncio
async def test_diagnosticar_da_nome_e_metadados_ao_run(monkeypatch):
    falso = _GrafoFalso()
    monkeypatch.setattr(grafo, "construir_grafo", lambda mcp, a2a, store=None: falso)
    carteira = _carteira("VALE3")
    with sessao_da_execucao("s-9"):
        await grafo.diagnosticar(carteira, None, None, 3)
    await grafo.diagnosticar(carteira, None, None, 3)
    assert falso.configs[0] == {
        "max_concurrency": 3,
        "run_name": "diagnosticar_carteira",
        "metadata": {"investidor": carteira.perfil.investidor_id, "sessao_gateway": "s-9"},
    }
    assert "sessao_gateway" not in falso.configs[1]["metadata"]


@pytest.mark.asyncio
async def test_sessao_do_chamador_vai_no_cabecalho_de_cada_analise(servidor_mcp, servidor_a2a):
    servidor_a2a.cabecalhos.clear()
    with sessao_da_execucao("carteira-teste-1"):
        await _rodar(servidor_mcp, servidor_a2a, _carteira("VALE3", "ITUB4"))
    assert servidor_a2a.cabecalhos
    assert all(cabecalhos.get("x-litellm-session-id") == "carteira-teste-1" for cabecalhos in servidor_a2a.cabecalhos)


# cobre: 2026-12-09-metricas-da-carteira CA6
# cobre: 2026-12-09-metricas-da-carteira CA7
@pytest.mark.asyncio
async def test_grafo_traz_a_secao_de_risco(servidor_mcp, servidor_a2a):
    texto = await _rodar(servidor_mcp, servidor_a2a, _carteira("VALE3", "ITUB4", "SEMH3"))
    assert "## Concentração e risco" in texto
    assert "com 2 ativos" in texto
    linha_beta = next(linha for linha in texto.splitlines() if linha.startswith("| Beta contra o IBOV |"))
    assert "sem dado" not in linha_beta
    assert "No mesmo período, o IBOV variou" in texto
    secao_avisos = texto.split("## Avisos", 1)[1]
    assert any(linha.startswith("- SEMH3: sem histórico de preços") for linha in secao_avisos.splitlines())
    for ticker in ("VALE3", "ITUB4", "SEMH3"):
        assert f"### {ticker}" in texto


@pytest.mark.asyncio
async def test_diagnostico_gravado_leva_o_setor_de_cada_ativo(servidor_mcp, servidor_a2a):
    store = _store_de_memoria()
    with sessao_da_execucao("s-1"):
        await _rodar(servidor_mcp, servidor_a2a, _carteira_com({"VALE3": 100, "ITUB4": 300}), store=store)
    gravado = store.get(("investidor", "teste", "diagnosticos"), "ultimo").value
    assert gravado["setor_por_ativo"] == {"VALE3": "Mineração", "ITUB4": "Mineração"}


# cobre: 2026-12-10-memoria-da-carteira CA1
@pytest.mark.asyncio
async def test_segundo_diagnostico_compara_com_o_primeiro(servidor_mcp, servidor_a2a):
    store = _store_de_memoria()
    hoje = date.today()
    with sessao_da_execucao("s-1"):
        primeiro = await _rodar(
            servidor_mcp, servidor_a2a, _carteira_com({"VALE3": 100, "ITUB4": 300}), store=store
        )
    with sessao_da_execucao("s-2"):
        segundo = await _rodar(
            servidor_mcp, servidor_a2a, _carteira_com({"VALE3": 300, "ITUB4": 100}), store=store
        )
    assert "Este é o primeiro diagnóstico gravado para este investidor." in primeiro
    assert "Comparado com o diagnóstico de" not in primeiro
    assert f"Comparado com o diagnóstico de {hoje:%d/%m/%Y}." in segundo
    assert "| VALE3 | 25,0% | 75,0% | +50,0 p.p. |" in segundo
    historico = {item.key for item in store.search(("investidor", "teste", "diagnosticos"))}
    assert historico == {"ultimo", f"{hoje.isoformat()}-s-1", f"{hoje.isoformat()}-s-2"}


@pytest.mark.asyncio
async def test_tese_com_indicador_mostra_o_valor_do_anterior_e_de_agora(servidor_mcp, servidor_a2a):
    store = _store_de_memoria()
    teses = [Tese(ticker="VALE3", texto="Minério de ferro.", indicador="dividend_yield")]
    with sessao_da_execucao("s-1"):
        await _rodar(servidor_mcp, servidor_a2a, _carteira_com({"VALE3": 100, "ITUB4": 300}, teses), store=store)
    with sessao_da_execucao("s-2"):
        segundo = await _rodar(
            servidor_mcp, servidor_a2a, _carteira_com({"VALE3": 100, "ITUB4": 300}, teses), store=store
        )
    assert '- VALE3: "Minério de ferro." Dividend yield: 6,5% no diagnóstico anterior, 6,5% agora.' in segundo


@pytest.mark.asyncio
async def test_sem_store_o_relatorio_nao_tem_secao_de_memoria(servidor_mcp, servidor_a2a):
    teses = [Tese(ticker="VALE3", texto="Minério de ferro.", indicador="dividend_yield")]
    texto = await _rodar(servidor_mcp, servidor_a2a, _carteira_com({"VALE3": 100, "ITUB4": 300}, teses))
    assert "## Desde o último diagnóstico" not in texto
    assert "## Teses declaradas" not in texto


@pytest.mark.asyncio
async def test_teses_ditas_em_conversa_aparecem_no_relatorio(servidor_mcp, servidor_a2a):
    store = _store_de_memoria()
    gravar_teses_da_conversa(store, "teste", ["Vou manter a EGIE3 pelos dividendos."], "2026-12-10")
    texto = await _rodar(servidor_mcp, servidor_a2a, _carteira_com({"VALE3": 100, "ITUB4": 300}), store=store)
    assert '- registrada a partir da conversa de 10/12/2026: Vou manter a EGIE3 pelos dividendos.' in texto


class _GrafoComStream(_GrafoFalso):
    """Grafo falso que também expõe `astream`, para conferir o modo e a config do caminho com callback."""

    def __init__(self):
        super().__init__()
        self.modos = []

    async def astream(self, entrada, config, stream_mode):
        self.configs.append(config)
        self.modos.append(stream_mode)
        yield {"coletar_mercado": {"avisos": []}}
        yield {"montar_relatorio": {"relatorio": "ok"}}


@pytest.mark.asyncio
async def test_ao_avancar_usa_stream_com_a_mesma_config_e_devolve_o_relatorio(monkeypatch):
    falso = _GrafoComStream()
    monkeypatch.setattr(grafo, "construir_grafo", lambda mcp, a2a, store=None: falso)
    visto = []
    texto = await grafo.diagnosticar(
        _carteira("VALE3"), None, None, 3, ao_avancar=lambda no, atualizacao: visto.append(no)
    )
    assert texto == "ok"
    assert falso.modos == ["updates"]
    assert falso.configs[0] == {
        "max_concurrency": 3,
        "run_name": "diagnosticar_carteira",
        "metadata": {"investidor": "teste"},
    }
    assert visto == ["coletar_mercado", "montar_relatorio"]


@pytest.mark.asyncio
async def test_ao_avancar_recebe_os_nos_do_diagnostico_real(servidor_mcp, servidor_a2a):
    mcp = ClienteMCP(servidor_mcp.url, "sk-teste", "b3_finance-", 5.0)
    visto = []
    async with ClienteA2A(servidor_a2a.url_base, AGENTE, "sk-teste", 20.0) as a2a:
        texto = await diagnosticar(
            _carteira("VALE3", "SEMJ3"),
            mcp,
            a2a,
            12,
            ao_avancar=lambda no, atualizacao: visto.append((no, atualizacao)),
        )
    nos = [no for no, _ in visto]
    assert nos.count("analisar_ativo") == 2
    assert {"coletar_mercado", "calcular_pesos", "montar_relatorio"} <= set(nos)
    relatorio_visto = [a["relatorio"] for no, a in visto if no == "montar_relatorio"]
    assert relatorio_visto == [texto]
    concluidas = [a["analises"] for no, a in visto if no == "analisar_ativo"]
    assert {t for dicionario in concluidas for t in dicionario} == {"VALE3", "SEMJ3"}


@pytest.mark.asyncio
async def test_ao_avancar_com_memoria_recebe_os_nos_de_memoria_como_dicionario(servidor_mcp, servidor_a2a):
    mcp = ClienteMCP(servidor_mcp.url, "sk-teste", "b3_finance-", 5.0)
    visto = []
    async with ClienteA2A(servidor_a2a.url_base, AGENTE, "sk-teste", 20.0) as a2a:
        await diagnosticar(
            _carteira("VALE3"),
            mcp,
            a2a,
            12,
            store=_store_de_memoria(),
            ao_avancar=lambda no, atualizacao: visto.append((no, atualizacao)),
        )
    nos = [no for no, _ in visto]
    assert "ler_memoria" in nos and "gravar_memoria" in nos
    assert all(isinstance(atualizacao, dict) for _, atualizacao in visto)
