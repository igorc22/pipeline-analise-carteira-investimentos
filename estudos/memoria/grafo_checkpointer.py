"""Grafo de um nó para o estudo do checkpointer: recalcula os pesos sem o ativo citado na pergunta. Sem modelo."""

import re
import sqlite3
from typing import TypedDict

from comum import pesos
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from fluxo_carteira.modelos import Carteira

PERGUNTA_DE_TIRAR = re.compile(r"tirar (?:a |o )?([A-Z][A-Z0-9]{3}\d{1,2})")
RESPOSTA_FORA_DO_EXEMPLO = "Pergunta fora do que este exemplo recalcula."

# Sem a allowlist, o LangGraph avisa que desserializa Carteira de tipo não registrado, e a versão futura bloqueia.
SERIALIZADOR = JsonPlusSerializer(
    allowed_msgpack_modules=[
        ("fluxo_carteira.modelos", "Carteira"),
        ("fluxo_carteira.modelos", "Posicao"),
        ("fluxo_carteira.modelos", "PerfilInvestidor"),
    ]
)


class EstadoRecalculo(TypedDict):
    carteira: Carteira
    pergunta: str
    resposta: str


def ticker_da_pergunta(pergunta: str) -> str | None:
    """Ticker citado em "e se eu tirar a VALE3?", ou None quando a pergunta não é dessa forma."""
    casamento = PERGUNTA_DE_TIRAR.search(pergunta)
    return casamento.group(1) if casamento else None


def formatar_pct(valor: float) -> str:
    """Percentual com uma casa e vírgula decimal, como o resto do texto em português."""
    return f"{valor:.1f}%".replace(".", ",")


def _linha_de_limite(limite_pct: float | None) -> str:
    return (
        "sem limite declarado"
        if limite_pct is None
        else f"limite de {formatar_pct(limite_pct)}"
    )


def _montar_resposta(ticker: str, carteira_sem: Carteira) -> str:
    ativos, setores = pesos(carteira_sem)
    perfil = carteira_sem.perfil
    linhas = [f"Sem {ticker}, a carteira tem {len(carteira_sem.posicoes)} posições."]

    linhas.append(f"Peso por ativo ({_linha_de_limite(perfil.limite_ativo_pct)}):")
    for item in ativos.itens:
        if item.peso_pct is None:
            linhas.append(f"- {item.ticker}: sem cotação")
            continue
        marca = " (acima do limite)" if item.acima_do_limite else ""
        linhas.append(f"- {item.ticker}: {formatar_pct(item.peso_pct)}{marca}")

    linhas.append(f"Peso por setor ({_linha_de_limite(perfil.limite_setor_pct)}):")
    for grupo in setores.grupos:
        marca = " (acima do limite)" if grupo.acima_do_limite else ""
        linhas.append(f"- {grupo.setor}: {formatar_pct(grupo.peso_pct)}{marca}")

    acima_ativo = [item.ticker for item in ativos.itens if item.acima_do_limite]
    acima_setor = [grupo.setor for grupo in setores.grupos if grupo.acima_do_limite]
    linhas.append(
        "Ativos acima do limite: "
        + (", ".join(acima_ativo) if acima_ativo else "nenhum")
        + "."
    )
    linhas.append(
        "Setores acima do limite: "
        + (", ".join(acima_setor) if acima_setor else "nenhum")
        + "."
    )
    return "\n".join(linhas)


def recalcular(estado: EstadoRecalculo) -> dict[str, str]:
    """Nó determinístico: tira o ativo citado da carteira guardada na thread e devolve os pesos."""
    ticker = ticker_da_pergunta(estado["pergunta"])
    if ticker is None:
        return {"resposta": RESPOSTA_FORA_DO_EXEMPLO}
    carteira = estado["carteira"]
    carteira_sem = Carteira(
        perfil=carteira.perfil,
        posicoes=[p for p in carteira.posicoes if p.ticker != ticker],
    )
    return {"resposta": _montar_resposta(ticker, carteira_sem)}


def criar_checkpointer(conexao: sqlite3.Connection) -> SqliteSaver:
    """Checkpointer SQLite com o serializador que aceita os tipos da carteira."""
    return SqliteSaver(conexao, serde=SERIALIZADOR)


def construir_grafo(checkpointer):
    """Grafo de um nó com o checkpointer dado. O notebook e o script usam esta mesma construção."""
    construtor = StateGraph(EstadoRecalculo)
    construtor.add_node("recalcular", recalcular)
    construtor.add_edge(START, "recalcular")
    construtor.add_edge("recalcular", END)
    return construtor.compile(checkpointer=checkpointer)
