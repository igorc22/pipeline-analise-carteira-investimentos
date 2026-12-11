"""Grafo da carteira: coleta de mercado e análise de cada ativo no mesmo passo, depois os pesos e o relatório."""

import operator
import os
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from fluxo_carteira import relatorio
from fluxo_carteira.a2a_b3 import ClienteA2A, ResultadoAnalise
from fluxo_carteira.cotacoes import CotacaoDoAtivo, buscar_cotacoes
from fluxo_carteira.historicos import HistoricosDoMercado, buscar_historicos
from fluxo_carteira.mcp_b3 import ClienteMCP
from fluxo_carteira.metricas import (
    Concentracao,
    RiscoDaCarteira,
    concentracao,
    risco_da_carteira,
)
from fluxo_carteira.modelos import Carteira
from fluxo_carteira.pesos import (
    ResultadoAtivos,
    ResultadoSetores,
    peso_por_ativo,
    peso_por_setor,
)
from fluxo_carteira.rastreio import metadados_da_execucao, sessao_atual
from fluxo_carteira.setores import SetorDoAtivo, buscar_setores

VARIAVEL_JANELA = "CARTEIRA_ANALISES_SIMULTANEAS"
JANELA_PADRAO = 4
NOME_DO_RUN = "diagnosticar_carteira"


def _erro_de_janela(bruto: str) -> ValueError:
    return ValueError(f"{VARIAVEL_JANELA} precisa ser um inteiro maior que zero, veio {bruto!r}")


def analises_simultaneas_do_ambiente() -> int:
    """Lê CARTEIRA_ANALISES_SIMULTANEAS. Sem a variável, 4."""
    bruto = os.getenv(VARIAVEL_JANELA)
    if bruto is None:
        return JANELA_PADRAO
    try:
        valor = int(bruto)
    except ValueError:
        raise _erro_de_janela(bruto) from None
    if valor < 1:
        raise _erro_de_janela(bruto)
    return valor


def _mesclar(atual: dict, novo: dict) -> dict:
    return {**atual, **novo}


class EstadoCarteira(TypedDict, total=False):
    carteira: Carteira
    cotacoes: dict[str, CotacaoDoAtivo]
    setores: dict[str, SetorDoAtivo]
    historicos: HistoricosDoMercado
    ativos: ResultadoAtivos
    pesos_setor: ResultadoSetores
    concentracao: Concentracao
    risco: RiscoDaCarteira
    analises: Annotated[dict[str, ResultadoAnalise], _mesclar]
    avisos: Annotated[list[str], operator.add]
    relatorio: str


class EntradaAnalise(TypedDict):
    ticker: str


def construir_grafo(mcp: ClienteMCP, a2a: ClienteA2A):
    async def coletar_mercado(estado: EstadoCarteira) -> dict:
        tickers = [p.ticker for p in estado["carteira"].posicoes]
        async with mcp.sessao() as sessao:
            cotacoes = await buscar_cotacoes(sessao, tickers)
            setores = await buscar_setores(sessao, tickers)
            historicos = await buscar_historicos(sessao, tickers)
        avisos = [a for c in cotacoes.values() for a in c.avisos] + [a for s in setores.values() for a in s.avisos]
        avisos += historicos.avisos
        return {"cotacoes": cotacoes, "setores": setores, "historicos": historicos, "avisos": avisos}

    def distribuir(estado: EstadoCarteira) -> list[Send]:
        return [Send("analisar_ativo", {"ticker": p.ticker}) for p in estado["carteira"].posicoes]

    async def analisar_ativo(entrada: EntradaAnalise) -> dict:
        ticker = entrada["ticker"]
        with metadados_da_execucao(ticker=ticker):
            resultado = await a2a.analisar(ticker)
        saida = {"analises": {ticker: resultado}}
        if resultado.estado != "concluida":
            saida["avisos"] = [f"{ticker}: análise {resultado.estado}: {resultado.mensagem}"]
        return saida

    def calcular_pesos(estado: EstadoCarteira) -> dict:
        carteira = estado["carteira"]
        precos = {t: c.preco for t, c in estado["cotacoes"].items()}
        setores = {t: s.setor for t, s in estado["setores"].items()}
        ativos = peso_por_ativo(carteira.posicoes, precos, carteira.perfil.limite_ativo_pct)
        h = estado["historicos"]
        return {
            "ativos": ativos,
            "pesos_setor": peso_por_setor(carteira.posicoes, precos, setores, carteira.perfil.limite_setor_pct),
            "concentracao": concentracao(ativos),
            "risco": risco_da_carteira(ativos, h.fechamentos, h.ibov, h.cdi),
        }

    def montar_relatorio(estado: EstadoCarteira) -> dict:
        # O risco já traz os próprios avisos, e o relatório os soma aos outros; não somar de novo aqui.
        texto = relatorio.montar_relatorio(
            estado["carteira"], estado["ativos"], estado["pesos_setor"],
            estado.get("analises", {}), estado.get("avisos", []),
            concentracao=estado.get("concentracao"), risco=estado.get("risco"),
        )
        return {"relatorio": texto}

    grafo = StateGraph(EstadoCarteira)
    grafo.add_node("coletar_mercado", coletar_mercado)
    grafo.add_node("analisar_ativo", analisar_ativo)
    grafo.add_node("calcular_pesos", calcular_pesos)
    grafo.add_node("montar_relatorio", montar_relatorio)
    grafo.add_edge(START, "coletar_mercado")
    grafo.add_conditional_edges(START, distribuir, ["analisar_ativo"])
    # Sem aresta das análises: o superpasso do LangGraph já espera todas antes de calcular os pesos.
    grafo.add_edge("coletar_mercado", "calcular_pesos")
    grafo.add_edge("calcular_pesos", "montar_relatorio")
    grafo.add_edge("analisar_ativo", END)
    grafo.add_edge("montar_relatorio", END)
    return grafo.compile()


async def diagnosticar(
    carteira: Carteira, mcp: ClienteMCP, a2a: ClienteA2A, analises_simultaneas: int = JANELA_PADRAO
) -> str:
    """Roda o grafo. O `a2a` chega aberto (async with do chamador); a sessão MCP abre no nó."""
    metadados = {"investidor": carteira.perfil.investidor_id}
    # A sessão do gateway vai junto para o trace do LangSmith apontar para o gasto da mesma carteira.
    sessao = sessao_atual()
    if sessao:
        metadados["sessao_gateway"] = sessao
    final = await construir_grafo(mcp, a2a).ainvoke(
        {"carteira": carteira},
        config={"max_concurrency": analises_simultaneas, "run_name": NOME_DO_RUN, "metadata": metadados},
    )
    return final["relatorio"]
