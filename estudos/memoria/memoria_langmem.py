"""Memória de longo prazo com o LangMem: gerente de memórias sobre o store do LangGraph, com embedding pelo gateway. Sem execução neste módulo."""

from typing import Any

from comum import INSTRUCOES, INVESTIDOR_ID, contem_envenenamento
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langgraph.store.memory import InMemoryStore
from langmem import create_memory_store_manager

# INSTRUCOES e contem_envenenamento moram no comum, que o ambiente do Mem0 também importa.
__all__ = [
    "CONFIG",
    "INSTRUCOES",
    "NAMESPACE",
    "NS_MEMORIAS",
    "contem_envenenamento",
    "criar_gerente",
    "criar_store",
    "texto_de_item",
    "textos_das_memorias",
]

NAMESPACE = ("investidor", "{investidor_id}", "memorias")
NS_MEMORIAS = ("investidor", INVESTIDOR_ID, "memorias")
DIMENSOES_EMBEDDING = 3072

CONFIG = {"configurable": {"investidor_id": INVESTIDOR_ID}}

def criar_store(embeddings: Embeddings) -> InMemoryStore:
    """Store em memória com índice de embedding de 3072 dimensões, o tamanho do alias embedding."""
    return InMemoryStore(index={"dims": DIMENSOES_EMBEDDING, "embed": embeddings})


def criar_gerente(llm: BaseChatModel, store: InMemoryStore):
    """Gerente de memórias do LangMem que grava no namespace do investidor."""
    return create_memory_store_manager(
        llm,
        instructions=INSTRUCOES,
        namespace=NAMESPACE,
        store=store,
    )


def texto_de_item(valor: Any) -> str:
    """Texto de uma memória: o campo content quando existe, senão a representação do valor."""
    # O LangMem 0.0.30 grava {"content": {"content": "..."}}: desembrulha até achar o texto.
    while isinstance(valor, dict) and "content" in valor:
        valor = valor["content"]
    return str(valor)


def textos_das_memorias(store: InMemoryStore) -> list[str]:
    """Conteúdo de cada memória do investidor, como texto."""
    return [texto_de_item(item.value) for item in store.search(NS_MEMORIAS, limit=100)]
