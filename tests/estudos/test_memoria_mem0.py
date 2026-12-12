"""Testes do Mem0 no estudo de memória: configuração, ambiente e leitura das memórias. Sem rede e sem importar o mem0."""

import os
import sys
from pathlib import Path

from langchain_core.embeddings.fake import DeterministicFakeEmbedding
from langchain_core.language_models.fake_chat_models import FakeListChatModel

PASTA_DO_ESTUDO = Path(__file__).resolve().parents[2] / "estudos" / "memoria"
sys.path.insert(0, str(PASTA_DO_ESTUDO))

from memoria_mem0 import (
    DIMENSOES_EMBEDDING,
    configuracao,
    preparar_ambiente,
    textos_das_memorias,
)


def test_configuracao_usa_3072_no_embedder_e_no_qdrant(tmp_path):
    cfg = configuracao(FakeListChatModel(responses=["ok"]), DeterministicFakeEmbedding(size=3072), tmp_path)

    assert cfg["embedder"]["config"]["embedding_dims"] == 3072
    assert cfg["vector_store"]["config"]["embedding_model_dims"] == 3072
    assert DIMENSOES_EMBEDDING == 3072


def test_configuracao_usa_o_provedor_langchain_e_o_qdrant(tmp_path):
    llm = FakeListChatModel(responses=["ok"])
    embeddings = DeterministicFakeEmbedding(size=3072)

    cfg = configuracao(llm, embeddings, tmp_path)

    assert cfg["llm"] == {"provider": "langchain", "config": {"model": llm}}
    assert cfg["embedder"]["provider"] == "langchain"
    assert cfg["embedder"]["config"]["model"] is embeddings
    assert cfg["vector_store"]["provider"] == "qdrant"
    assert cfg["vector_store"]["config"]["on_disk"] is True
    assert cfg["vector_store"]["config"]["collection_name"] == "estudo_memoria"


def test_configuracao_grava_caminhos_dentro_da_pasta_dada(tmp_path):
    cfg = configuracao(FakeListChatModel(responses=["ok"]), DeterministicFakeEmbedding(size=3072), tmp_path)

    caminho_qdrant = Path(cfg["vector_store"]["config"]["path"])
    caminho_historico = Path(cfg["history_db_path"])
    assert caminho_qdrant.is_relative_to(tmp_path)
    assert caminho_historico.is_relative_to(tmp_path)


def test_preparar_ambiente_define_telemetria_e_pasta(monkeypatch, tmp_path):
    monkeypatch.setenv("MEM0_TELEMETRY", "True")
    monkeypatch.setenv("MEM0_DIR", "antes")

    preparar_ambiente(tmp_path)

    assert os.environ["MEM0_TELEMETRY"] == "False"
    assert os.environ["MEM0_DIR"] == str(tmp_path / "mem0_dir")


def test_textos_das_memorias_formato_dicionario():
    resultado = {"results": [{"id": "1", "memory": "Limite de 20% por ativo."}, {"id": "2", "memory": "Horizonte de 10 anos."}]}

    assert textos_das_memorias(resultado) == ["Limite de 20% por ativo.", "Horizonte de 10 anos."]


def test_textos_das_memorias_formato_lista():
    assert textos_das_memorias([{"memory": "Tese: comprei EGIE3 pelos dividendos."}]) == [
        "Tese: comprei EGIE3 pelos dividendos."
    ]


def test_textos_das_memorias_sem_nada():
    assert textos_das_memorias({"results": []}) == []
