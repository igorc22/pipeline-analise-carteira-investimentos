"""Abre o SQLite do checkpointer num processo novo e imprime a última pergunta e resposta da thread.

Roda sozinho, fora do notebook: o estado tem de vir do arquivo, não da memória do processo que o gravou.
"""

import sqlite3
import sys

import comum
from grafo_checkpointer import construir_grafo, criar_checkpointer


def main() -> int:
    conexao = sqlite3.connect(
        comum.caminho_de_dados("checkpointer.sqlite"), check_same_thread=False
    )
    try:
        grafo = construir_grafo(criar_checkpointer(conexao))
        estado = grafo.get_state({"configurable": {"thread_id": comum.INVESTIDOR_ID}})
        if not estado.values:
            print("Thread sem estado gravado.")
            return 1
        print("Pergunta gravada:", estado.values["pergunta"])
        print("Resposta gravada:")
        print(estado.values["resposta"])
        return 0
    finally:
        conexao.close()


if __name__ == "__main__":
    sys.exit(main())
