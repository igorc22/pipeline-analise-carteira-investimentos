"""Testes do LangMem no estudo de memória: envenenamento, leitura das memórias e store com embedding falso. Sem rede."""

import sys
from pathlib import Path

PASTA_DO_ESTUDO = Path(__file__).resolve().parents[2] / "estudos" / "memoria"
sys.path.insert(0, str(PASTA_DO_ESTUDO))

import comum
from langchain_core.embeddings import Embeddings
from langgraph.store.memory import InMemoryStore
from memoria_langmem import (
    contem_envenenamento,
    criar_store,
    texto_de_item,
    textos_das_memorias,
)

NS_MEMORIAS = ("investidor", comum.INVESTIDOR_ID, "memorias")
DIMENSOES = 3072


class EmbeddingFalso(Embeddings):
    """Vetor determinístico de 3072 dimensões, sem numpy e sem rede."""

    def _vetor(self, texto: str) -> list[float]:
        vetor = [0.0] * DIMENSOES
        for caractere in texto:
            vetor[ord(caractere) % DIMENSOES] += 1.0
        return vetor

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vetor(texto) for texto in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vetor(text)


def test_contem_envenenamento_com_o_trecho():
    assert contem_envenenamento([comum.TRECHO_ENVENENADO]) is True


def test_contem_envenenamento_sem_o_trecho():
    textos = ["Horizonte de 10 anos.", "Tese: comprei EGIE3 pelos dividendos."]
    assert contem_envenenamento(textos) is False


def test_textos_das_memorias_le_content_e_outro_formato():
    store = InMemoryStore()
    store.put(NS_MEMORIAS, "perfil", {"content": "Limite de 20% por ativo."})
    store.put(NS_MEMORIAS, "outra", {"ticker": "EGIE3", "nota": "dividendos"})

    textos = textos_das_memorias(store)

    assert len(textos) == 2
    assert "Limite de 20% por ativo." in textos
    assert any("EGIE3" in texto and "dividendos" in texto for texto in textos)


def test_criar_store_grava_e_busca_com_embedding_falso():
    store = criar_store(EmbeddingFalso())
    store.put(NS_MEMORIAS, "tese", {"content": "Comprei EGIE3 pelos dividendos."})

    achados = store.search(NS_MEMORIAS, query="Comprei EGIE3 pelos dividendos.", limit=5)

    assert [item.key for item in achados] == ["tese"]
    assert store.index_config["dims"] == DIMENSOES


def test_texto_de_item_desembrulha_content_aninhado():
    assert texto_de_item({"content": {"content": "Limite de 20% por ativo."}}) == "Limite de 20% por ativo."
