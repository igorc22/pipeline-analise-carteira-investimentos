"""Memória da carteira no store: o que o investidor declarou e o que o código calculou, nunca texto de fora.

Cada gravação passa pela origem. Origem fora de `ORIGENS` não chega ao `put`, então texto de notícia
ou de página web não entra na memória de longo prazo.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from langchain_core.embeddings import Embeddings
from langgraph.store.base import BaseStore
from langgraph.store.postgres import PostgresStore

from fluxo_carteira.comparacao import Diferenca, Violacao
from fluxo_carteira.modelos import PerfilInvestidor, Tese

ORIGENS = frozenset({"investidor", "codigo"})

DIMENSOES_DO_EMBEDDING = 1536


@dataclass(frozen=True)
class RegistroDiagnostico:
    """Números de um diagnóstico gravado. Os pesos estão em percentual, e métrica sem dado é `None`."""

    data: str
    sessao: str | None
    pesos_ativos: dict[str, float] = field(default_factory=dict)
    pesos_setores: dict[str, float] = field(default_factory=dict)
    indicadores: dict[str, dict[str, float]] = field(default_factory=dict)
    metricas: dict[str, float | None] = field(default_factory=dict)
    # Default vazio para registro gravado antes deste campo existir.
    setor_por_ativo: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ContextoDeMemoria:
    """O que o relatório mostra da memória: o diagnóstico anterior, as diferenças, as restrições e as teses de agora."""

    anterior: RegistroDiagnostico | None
    diferencas_ativos: list[Diferenca]
    diferencas_setores: list[Diferenca]
    violacoes: list[Violacao]
    teses: list[Tese]
    indicadores_agora: dict[str, dict[str, float]]


def namespace(investidor_id: str, parte: str) -> tuple[str, ...]:
    """Namespace do investidor: `perfil`, `diagnosticos` ou `teses`. Outro investidor não cai no prefixo."""
    return ("investidor", investidor_id, parte)


def indice_do_store(embeddings: Embeddings) -> dict[str, Any]:
    """Índice vetorial só do campo `texto`, que é onde ficam as teses para a busca por semelhança."""
    return {"dims": DIMENSOES_DO_EMBEDDING, "embed": embeddings, "fields": ["texto"]}


@contextmanager
def abrir_store(url: str, embeddings: Embeddings) -> Iterator[PostgresStore]:
    """Store Postgres com as tabelas criadas. O `setup` roda antes de entregar o store a quem chama."""
    with PostgresStore.from_conn_string(url, index=indice_do_store(embeddings)) as store:
        store.setup()
        yield store


def gravar(
    store: BaseStore,
    ns: tuple[str, ...],
    chave: str,
    valor: dict[str, Any],
    origem: str,
    index: Literal[False] | list[str] = False,
) -> bool:
    """Grava se a origem for permitida. Com origem fora de `ORIGENS`, não chama o `put` e devolve False."""
    if origem not in ORIGENS:
        return False
    store.put(ns, chave, valor, index=index)
    return True


def gravar_perfil(store: BaseStore, perfil: PerfilInvestidor) -> None:
    """Guarda o perfil inteiro na chave `atual`, que é o que o investidor declarou."""
    gravar(store, namespace(perfil.investidor_id, "perfil"), "atual", perfil.model_dump(), origem="investidor")


def gravar_diagnostico(store: BaseStore, investidor_id: str, registro: RegistroDiagnostico) -> None:
    """Grava o último diagnóstico e uma entrada no histórico, com a data e a sessão quando houver."""
    ns = namespace(investidor_id, "diagnosticos")
    valor = asdict(registro)
    gravar(store, ns, "ultimo", valor, origem="codigo")
    chave_historico = f"{registro.data}-{registro.sessao}" if registro.sessao else registro.data
    gravar(store, ns, chave_historico, valor, origem="codigo")


def ler_ultimo_diagnostico(store: BaseStore, investidor_id: str) -> RegistroDiagnostico | None:
    """Último diagnóstico gravado, ou `None` quando o investidor ainda não tem nenhum."""
    item = store.get(namespace(investidor_id, "diagnosticos"), "ultimo")
    if item is None:
        return None
    return RegistroDiagnostico(**item.value)


def gravar_teses(store: BaseStore, investidor_id: str, teses: list[Tese]) -> None:
    """Cada tese na chave do ticker. O texto é indexado para a busca por semelhança."""
    ns = namespace(investidor_id, "teses")
    for tese in teses:
        valor = {"ticker": tese.ticker, "texto": tese.texto, "indicador": tese.indicador, "origem": "yaml"}
        gravar(store, ns, tese.ticker, valor, origem="investidor", index=["texto"])


def buscar_teses(store: BaseStore, investidor_id: str, consulta: str, limite: int = 5) -> list[dict[str, Any]]:
    """Teses do investidor mais parecidas com a consulta. A busca não sai do namespace dele."""
    achados = store.search(namespace(investidor_id, "teses"), query=consulta, limit=limite)
    return [item.value for item in achados]
