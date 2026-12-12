"""Memória de longo prazo com o Mem0: configuração e leitura das memórias, sem importar o mem0 no topo. Sem execução neste módulo."""

import os
from pathlib import Path
from typing import Any

import comum

# Os dois notebooks usam a mesma regra de envenenamento e as mesmas instruções, por isso o reexporte.
from comum import INSTRUCOES, contem_envenenamento

__all__ = [
    "DIMENSOES_EMBEDDING",
    "INSTRUCOES",
    "USUARIO",
    "configuracao",
    "contem_envenenamento",
    "preparar_ambiente",
    "textos_das_memorias",
]

USUARIO = comum.INVESTIDOR_ID
# O Qdrant cria a coleção com o tamanho do vetor, então o embedder tem de gerar o mesmo número de dimensões.
DIMENSOES_EMBEDDING = 3072


def configuracao(llm: Any, embeddings: Any, pasta: Path) -> dict[str, Any]:
    """Configuração do Mem0 com o chat e o embedding do gateway e o Qdrant local dentro da pasta dada."""
    return {
        "llm": {"provider": "langchain", "config": {"model": llm}},
        "embedder": {
            "provider": "langchain",
            "config": {"model": embeddings, "embedding_dims": DIMENSOES_EMBEDDING},
        },
        "vector_store": {
            "provider": "qdrant",
            "config": {
                "collection_name": "estudo_memoria",
                "path": str(pasta / "qdrant"),
                "embedding_model_dims": DIMENSOES_EMBEDDING,
                "on_disk": True,
            },
        },
        "history_db_path": str(pasta / "historico.db"),
    }


def preparar_ambiente(pasta: Path) -> None:
    """Desliga a telemetria e aponta o diretório do Mem0 para a pasta do estudo."""
    # O mem0 lê a telemetria no import, então estas variáveis precisam existir antes de importá-lo.
    os.environ["MEM0_TELEMETRY"] = "False"
    os.environ["MEM0_DIR"] = str(pasta / "mem0_dir")


def textos_das_memorias(resultado: Any) -> list[str]:
    """Campo memory de cada item de get_all ou search, aceitando o dicionário com results ou a lista."""
    itens = resultado.get("results", []) if isinstance(resultado, dict) else resultado
    return [item["memory"] for item in itens]
