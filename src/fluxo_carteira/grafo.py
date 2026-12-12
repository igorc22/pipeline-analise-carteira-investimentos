"""Grafo da carteira: coleta de mercado e análise de cada ativo no mesmo passo, depois os pesos e o relatório.

Com store, a memória entra em dois nós: `ler_memoria` no início, em paralelo com a coleta, e `gravar_memoria`
depois do relatório. Sem store, o grafo é o de antes da memória.
"""

import operator
import os
from collections.abc import Callable
from dataclasses import asdict
from datetime import date
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.store.base import BaseStore
from langgraph.types import Send

from fluxo_carteira import relatorio
from fluxo_carteira.a2a_b3 import ClienteA2A, ResultadoAnalise
from fluxo_carteira.comparacao import diferenca_de_pesos, restricoes_violadas
from fluxo_carteira.cotacoes import CotacaoDoAtivo, buscar_cotacoes
from fluxo_carteira.historicos import HistoricosDoMercado, buscar_historicos
from fluxo_carteira.indicadores import buscar_indicadores
from fluxo_carteira.mcp_b3 import ClienteMCP
from fluxo_carteira.memoria import (
    ContextoDeMemoria,
    RegistroDiagnostico,
    gravar_diagnostico,
    gravar_perfil,
    gravar_teses,
    ler_teses_da_conversa,
    ler_ultimo_diagnostico,
)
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
    anterior: RegistroDiagnostico | None
    indicadores: dict[str, dict[str, float]]
    teses_conversa: list[dict[str, Any]]
    memoria: ContextoDeMemoria


class EntradaAnalise(TypedDict):
    ticker: str


def _pesos_com_dado(pesos: dict[str, float | None]) -> dict[str, float]:
    """Só os pesos calculados. Peso `None` não entra na comparação nem no registro."""
    return {nome: peso for nome, peso in pesos.items() if peso is not None}


def _metricas_do_registro(de_concentracao: Concentracao | None, de_risco: RiscoDaCarteira | None) -> dict[str, Any]:
    """Os números de concentração e de risco. Listas, dicionários e textos ficam de fora."""
    metricas: dict[str, Any] = {}
    for origem in (de_concentracao, de_risco):
        if origem is None:
            continue
        for campo, valor in asdict(origem).items():
            if not isinstance(valor, (list, dict, str)):
                metricas[campo] = valor
    return metricas


def _contexto_de_memoria(estado: EstadoCarteira, ativos: ResultadoAtivos, pesos_setor: ResultadoSetores) -> ContextoDeMemoria:
    """O que o relatório mostra da memória: a diferença para o diagnóstico anterior, as restrições e as teses."""
    carteira = estado["carteira"]
    anterior = estado.get("anterior")
    agora_ativos = _pesos_com_dado({i.ticker: i.peso_pct for i in ativos.itens})
    agora_setores = _pesos_com_dado({g.setor: g.peso_pct for g in pesos_setor.grupos})
    return ContextoDeMemoria(
        anterior=anterior,
        diferencas_ativos=(
            diferenca_de_pesos(_pesos_com_dado(anterior.pesos_ativos), agora_ativos) if anterior is not None else []
        ),
        diferencas_setores=(
            diferenca_de_pesos(_pesos_com_dado(anterior.pesos_setores), agora_setores) if anterior is not None else []
        ),
        violacoes=restricoes_violadas([p.ticker for p in carteira.posicoes], carteira.perfil.restricoes),
        teses=carteira.perfil.teses,
        indicadores_agora=estado.get("indicadores", {}),
        teses_conversa=estado.get("teses_conversa", []),
    )


def construir_grafo(mcp: ClienteMCP, a2a: ClienteA2A, store: BaseStore | None = None):
    """Grafo da carteira. Com `store`, lê e grava a memória do investidor; sem ele, não toca em memória nem em indicadores."""

    async def coletar_mercado(estado: EstadoCarteira) -> dict:
        carteira = estado["carteira"]
        tickers = [p.ticker for p in carteira.posicoes]
        indicadores: dict[str, dict[str, float]] = {}
        avisos_indicadores: list[str] = []
        async with mcp.sessao() as sessao:
            cotacoes = await buscar_cotacoes(sessao, tickers)
            setores = await buscar_setores(sessao, tickers)
            historicos = await buscar_historicos(sessao, tickers)
            if store is not None:
                indicadores, avisos_indicadores = await buscar_indicadores(sessao, carteira.perfil.teses)
        avisos = [a for c in cotacoes.values() for a in c.avisos] + [a for s in setores.values() for a in s.avisos]
        avisos += historicos.avisos
        avisos += avisos_indicadores
        saida = {"cotacoes": cotacoes, "setores": setores, "historicos": historicos, "avisos": avisos}
        if store is not None:
            saida["indicadores"] = indicadores
        return saida

    def ler_memoria(estado: EstadoCarteira) -> dict:
        # Síncrono de propósito: o PostgresStore é bloqueante, e o LangGraph o roda numa thread sem travar as análises.
        perfil = estado["carteira"].perfil
        gravar_perfil(store, perfil)
        gravar_teses(store, perfil.investidor_id, perfil.teses)
        return {
            "anterior": ler_ultimo_diagnostico(store, perfil.investidor_id),
            "teses_conversa": ler_teses_da_conversa(store, perfil.investidor_id),
        }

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
        pesos_setor = peso_por_setor(carteira.posicoes, precos, setores, carteira.perfil.limite_setor_pct)
        h = estado["historicos"]
        saida = {
            "ativos": ativos,
            "pesos_setor": pesos_setor,
            "concentracao": concentracao(ativos),
            "risco": risco_da_carteira(ativos, h.fechamentos, h.ibov, h.cdi),
        }
        if store is not None:
            saida["memoria"] = _contexto_de_memoria(estado, ativos, pesos_setor)
        return saida

    def montar_relatorio(estado: EstadoCarteira) -> dict:
        # O risco já traz os próprios avisos, e o relatório os soma aos outros; não somar de novo aqui.
        texto = relatorio.montar_relatorio(
            estado["carteira"], estado["ativos"], estado["pesos_setor"],
            estado.get("analises", {}), estado.get("avisos", []),
            concentracao=estado.get("concentracao"), risco=estado.get("risco"),
            memoria=estado.get("memoria"),
        )
        return {"relatorio": texto}

    def gravar_memoria(estado: EstadoCarteira) -> dict:
        # Síncrono pelo mesmo motivo de `ler_memoria`. Só roda depois de `montar_relatorio`.
        registro = RegistroDiagnostico(
            data=date.today().isoformat(),
            sessao=sessao_atual(),
            pesos_ativos=_pesos_com_dado({i.ticker: i.peso_pct for i in estado["ativos"].itens}),
            pesos_setores=_pesos_com_dado({g.setor: g.peso_pct for g in estado["pesos_setor"].grupos}),
            indicadores=estado.get("indicadores", {}),
            metricas=_metricas_do_registro(estado.get("concentracao"), estado.get("risco")),
            setor_por_ativo={t: s.setor for t, s in estado["setores"].items() if s.setor is not None},
        )
        gravar_diagnostico(store, estado["carteira"].perfil.investidor_id, registro)
        return {}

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
    if store is None:
        grafo.add_edge("montar_relatorio", END)
    else:
        grafo.add_node("ler_memoria", ler_memoria)
        grafo.add_node("gravar_memoria", gravar_memoria)
        grafo.add_edge(START, "ler_memoria")
        grafo.add_edge("ler_memoria", "calcular_pesos")
        grafo.add_edge("montar_relatorio", "gravar_memoria")
        grafo.add_edge("gravar_memoria", END)
    return grafo.compile()


async def diagnosticar(
    carteira: Carteira,
    mcp: ClienteMCP,
    a2a: ClienteA2A,
    analises_simultaneas: int = JANELA_PADRAO,
    store: BaseStore | None = None,
    avisos_iniciais: list[str] | None = None,
    ao_avancar: Callable[[str, dict], None] | None = None,
) -> str:
    """Roda o grafo. O `a2a` chega aberto (async with do chamador); a sessão MCP abre no nó.

    `avisos_iniciais` entra na lista de avisos do relatório, para quem chama dizer o que ficou de fora (a memória desligada).
    `ao_avancar(nome_do_no, atualizacao)` é chamado a cada nó que termina, para a tela acompanhar o andamento.
    """
    metadados = {"investidor": carteira.perfil.investidor_id}
    # A sessão do gateway vai junto para o trace do LangSmith apontar para o gasto da mesma carteira.
    sessao = sessao_atual()
    if sessao:
        metadados["sessao_gateway"] = sessao
    entrada = {"carteira": carteira, "avisos": list(avisos_iniciais or [])}
    config = {"max_concurrency": analises_simultaneas, "run_name": NOME_DO_RUN, "metadata": metadados}
    compilado = construir_grafo(mcp, a2a, store)
    if ao_avancar is None:
        final = await compilado.ainvoke(entrada, config=config)
        return final["relatorio"]
    relatorio_final = None
    async for evento in compilado.astream(entrada, config=config, stream_mode="updates"):
        for no, atualizacao in evento.items():
            # Nó que devolve {} (a gravação da memória) chega como None no modo updates.
            ao_avancar(no, atualizacao or {})
            if no == "montar_relatorio":
                relatorio_final = atualizacao["relatorio"]
    if relatorio_final is None:
        raise RuntimeError("o grafo terminou sem montar o relatório")
    return relatorio_final
