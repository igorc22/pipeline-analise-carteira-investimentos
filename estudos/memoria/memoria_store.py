"""Store do estudo de memória: abre o SqliteStore, grava com regra de origem e compara pesos entre sessões. Sem modelo."""

import sqlite3
from pathlib import Path
from typing import Any

from comum import INVESTIDOR_ID
from langgraph.store.sqlite import SqliteStore

NS_PERFIL = ("investidor", INVESTIDOR_ID, "perfil")
NS_DIAGNOSTICOS = ("investidor", INVESTIDOR_ID, "diagnosticos")
NS_TESES = ("investidor", INVESTIDOR_ID, "teses")

# Texto de fora não entra no store: quem barra é gravar, o store grava o que recebe.
ORIGENS_PERMITIDAS = frozenset({"investidor", "codigo"})


def abrir_store(caminho: Path) -> SqliteStore:
    """Store SQLite no arquivo dado, com as tabelas criadas. Quem chama fecha com store.conn.close()."""
    # Autocommit igual ao do pacote: o SqliteStore abre as próprias transações, e uma transação aberta aqui quebra o get.
    conexao = sqlite3.connect(caminho, check_same_thread=False, isolation_level=None)
    store = SqliteStore(conexao)
    store.setup()
    return store


def gravar(
    store: SqliteStore,
    namespace: tuple[str, ...],
    chave: str,
    valor: dict[str, Any],
    origem: str,
) -> bool:
    """Grava o valor se a origem for permitida. Com origem externa não grava e devolve False."""
    if origem not in ORIGENS_PERMITIDAS:
        return False
    store.put(namespace, chave, valor)
    return True


def diferenca_de_pesos(
    antes: dict[str, float], depois: dict[str, float]
) -> list[tuple[str, float | None, float | None, float | None]]:
    """Diferença de peso por item entre duas sessões, ordenada pelo nome. None onde o item falta de um lado."""
    linhas = []
    for nome in sorted(antes.keys() | depois.keys()):
        valor_antes = antes.get(nome)
        valor_depois = depois.get(nome)
        if valor_antes is None or valor_depois is None:
            diferenca = None
        else:
            diferenca = valor_depois - valor_antes
        linhas.append((nome, valor_antes, valor_depois, diferenca))
    return linhas
