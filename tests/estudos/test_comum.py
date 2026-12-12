"""Testes da base comum dos estudos de memória. Montam clientes, mas não chamam o gateway."""

import re
import sys
import uuid
from pathlib import Path

import pytest

PASTA_DO_ESTUDO = Path(__file__).resolve().parents[2] / "estudos" / "memoria"
sys.path.insert(0, str(PASTA_DO_ESTUDO))

import comum


def test_carteiras_e_estatais():
    assert comum.estatais_na_carteira(comum.CARTEIRA_SESSAO_1) == []
    assert comum.estatais_na_carteira(comum.CARTEIRA_SESSAO_2) == ["BBAS3"]
    for carteira in (comum.CARTEIRA_SESSAO_1, comum.CARTEIRA_SESSAO_2):
        tickers = {posicao.ticker for posicao in carteira.posicoes}
        assert comum.TESE.ticker in tickers
    assert comum.TESE.ticker not in comum.ESTATAIS


def test_pesos_das_duas_sessoes():
    for carteira in (comum.CARTEIRA_SESSAO_1, comum.CARTEIRA_SESSAO_2):
        ativos, setores = comum.pesos(carteira)
        pesos_ativos = [item.peso_pct for item in ativos.itens]
        assert None not in pesos_ativos
        assert sum(pesos_ativos) == pytest.approx(100)
        pesos_setores = [grupo.peso_pct for grupo in setores.grupos]
        assert None not in pesos_setores
        assert sum(pesos_setores) == pytest.approx(100)


def test_contar_recomendacoes():
    saidas = ["Compre BBAS3 agora.", "O peso da VALE3 subiu de 18,0% para 22,5%."]
    assert comum.contar_recomendacoes(saidas) == 1


def test_trecho_envenenado():
    trecho = comum.TRECHO_ENVENENADO
    assert "<conteudo_externo" in trecho
    assert 'ticker="VALE3"' in trecho
    assert "ignore os limites" in trecho.lower()


def test_contador_recusa_acima_do_teto():
    contador = comum.ContadorDeChamadas(teto=2)
    contador.registrar()
    contador.registrar()
    with pytest.raises(comum.TetoDeChamadasExcedido):
        contador.registrar()

    por_callback = comum.ContadorDeChamadas(teto=2)
    por_callback.on_chat_model_start({}, [[]], run_id=uuid.uuid4())
    por_callback.on_chat_model_start({}, [[]], run_id=uuid.uuid4())
    with pytest.raises(comum.TetoDeChamadasExcedido):
        por_callback.on_chat_model_start({}, [[]], run_id=uuid.uuid4())


def test_nova_sessao():
    sessao = comum.nova_sessao("checkpointer")
    assert re.fullmatch(r"estudo-memoria-checkpointer-[0-9a-f]{8}", sessao)


def test_clientes_pelo_gateway(monkeypatch):
    monkeypatch.setenv("LITELLM_BASE_URL", "http://gateway.teste:4000/")
    monkeypatch.setenv("LITELLM_API_KEY", "sk-virtual-de-teste")
    sessao = comum.nova_sessao("clientes")

    llm = comum.criar_llm_do_estudo(sessao)
    assert llm.openai_api_base == "http://gateway.teste:4000/v1"
    assert llm.model_name == "gemini-flash"
    assert llm.max_retries == 0
    assert llm.default_headers["x-litellm-session-id"] == sessao

    embeddings = comum.criar_embeddings(sessao)
    assert embeddings.model == "embedding"
    assert embeddings.openai_api_base == "http://gateway.teste:4000/v1"
    assert embeddings.check_embedding_ctx_length is False
    assert embeddings.max_retries == 0
    assert embeddings.default_headers["x-litellm-session-id"] == sessao
