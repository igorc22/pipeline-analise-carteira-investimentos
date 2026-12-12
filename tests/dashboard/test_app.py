"""Testes do painel da carteira com AppTest, sem rede, sem LLM e sem Postgres.

O app é um script Streamlit: a cada execução ele importa os nomes do pacote. Por isso os falsos entram com
monkeypatch nos módulos de origem, antes do `at.run()`.
"""

import contextlib
import io
import json
import re
import time
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
import pytest_socket
import streamlit as st
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from streamlit.testing.v1 import AppTest
from test_memoria import EmbeddingFalso

from fluxo_carteira import a2a_b3, conversa, grafo, llm, mcp_b3, memoria
from fluxo_carteira.a2a_b3 import ResultadoAnalise
from fluxo_carteira.grafo import VARIAVEL_JANELA
from fluxo_carteira.leitor import ler_carteira
from fluxo_carteira.memoria import (
    RegistroDiagnostico,
    gravar_diagnostico,
    gravar_perfil,
    gravar_teses_da_conversa,
    namespace,
)
from fluxo_carteira.rastreio import sessao_atual

RAIZ = Path(__file__).resolve().parents[2]
APP = str(RAIZ / "dashboard" / "app.py")
PASTA_DAS_CARTEIRAS = RAIZ / "carteiras"
EXEMPLO = PASTA_DAS_CARTEIRAS / "exemplo.yaml"
URL_FALSA = "postgresql://teste-sem-rede"
ROTULO = "[Diagnóstico da Carteira]"
AVISO_CUSTO = (
    "Cada diagnóstico pede uma análise por ação ao pipeline: cerca de US$ 0,16 e de 3 a 4 minutos para 12 ações."
)
AVISO_MEMORIA_DESLIGADA = "memória desligada: CARTEIRA_MEMORIA_URL não definida"
RELATORIO = f"{ROTULO}\n\nResumo fictício das análises da carteira.\n"
PARAGRAFO = "Com a VALE3 fora, os números ficam na tabela."
YAML_COM_TICKER_FORA_DO_FORMATO = """\
investidor_id: upload
posicoes:
  - {ticker: VALE, quantidade: 10, preco_medio: 60.0}
"""


@pytest.fixture(autouse=True)
def _socket_so_no_localhost():
    """O AppTest cria um event loop do asyncio, que no Windows abre um socketpair local.

    Libera o socket só para o localhost. As marcações enable_socket + allow_hosts não servem:
    juntas, deixaram passar uma conexão externa. Aqui, conectar fora continua barrado.
    """
    pytest_socket.enable_socket()
    pytest_socket.socket_allow_hosts(["127.0.0.1", "::1"])
    yield
    pytest_socket.disable_socket()


@contextlib.asynccontextmanager
async def _a2a_falso():
    """Cliente A2A trocado por nada: o diagnóstico falso não chama o agente."""
    yield None


@pytest.fixture(autouse=True)
def ambiente(monkeypatch):
    """Store e checkpointer em memória, LLM falso e diagnóstico falso. Nenhum dos três sai da máquina."""
    st.cache_resource.clear()
    store = InMemoryStore(index={"dims": 8, "embed": EmbeddingFalso(), "fields": ["texto"]})
    saver = InMemorySaver()
    chamadas: list[dict] = []
    amb = SimpleNamespace(store=store, chamadas=chamadas, erro=None)

    async def diagnosticar_falso(carteira, mcp, a2a, janela, store=None, avisos_iniciais=None, ao_avancar=None):
        chamadas.append(
            {"carteira": carteira, "store": store, "avisos": list(avisos_iniciais or []), "sessao": sessao_atual()}
        )
        if amb.erro is not None:
            raise amb.erro
        if ao_avancar is not None:
            ao_avancar("coletar_mercado", {})
            ao_avancar("analisar_ativo", {"analises": {"VALE3": ResultadoAnalise("VALE3", "concluida")}})
            ao_avancar("calcular_pesos", {})
            ao_avancar("montar_relatorio", {"relatorio": RELATORIO})
        return RELATORIO

    monkeypatch.setenv("CARTEIRA_MEMORIA_URL", URL_FALSA)
    monkeypatch.setattr(memoria, "abrir_store", lambda url, embeddings: contextlib.nullcontext(store))
    monkeypatch.setattr(conversa, "abrir_checkpointer", lambda url: contextlib.nullcontext(saver))
    monkeypatch.setattr(llm, "criar_llm", lambda *a, **k: FakeListChatModel(responses=[PARAGRAFO]))
    monkeypatch.setattr(llm, "criar_embeddings", lambda *a, **k: None)
    monkeypatch.setattr(conversa, "extrair_teses", lambda llm_, mensagens: [])
    monkeypatch.setattr(grafo, "diagnosticar", diagnosticar_falso)
    monkeypatch.setattr(a2a_b3, "cliente_a2a_do_ambiente", _a2a_falso)
    monkeypatch.setattr(mcp_b3, "cliente_do_ambiente", lambda: None)
    yield amb
    st.cache_resource.clear()


def _textos(at) -> str:
    """Todo o texto que a tela mostrou, para conferir o que o investidor lê."""
    elementos = [*at.markdown, *at.info, *at.warning, *at.error, *at.success, *at.caption, *at.subheader]
    return " ".join(str(e.value) for e in elementos)


def _enviar(monkeypatch, nome: str, texto: str) -> None:
    """Simula o envio de um YAML pelo st.file_uploader, que o AppTest não preenche."""
    arquivo = io.BytesIO(texto.encode("utf-8"))
    arquivo.name = nome
    monkeypatch.setattr(st, "file_uploader", lambda *a, **k: arquivo)


def _abrir() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    return at


def _rodar(at: AppTest) -> AppTest:
    at.button(key="rodar").click().run()
    return at


# cobre: 2026-12-10-painel-da-carteira CA1
def test_ca1_escolhe_carteira_avisa_o_custo_e_mostra_relatorio_e_download(ambiente):
    at = _abrir()
    assert not at.exception

    at.selectbox(key="carteira").select("exemplo.yaml").run()
    assert f"{AVISO_CUSTO} Esta carteira tem 12 ações." in _textos(at)
    assert ambiente.chamadas == []

    _rodar(at)
    assert not at.exception
    assert ROTULO in _textos(at)
    assert len(at.get("download_button")) == 1
    assert len(ambiente.chamadas) == 1
    assert ambiente.chamadas[0]["sessao"].startswith("painel-exemplo-")


def test_andamento_mostra_etapas_e_cada_analise(ambiente):
    """Confere que o st.status mostra a etapa traduzida e o ticker com o estado de cada análise."""
    at = _rodar(_abrir())

    texto = _textos(at)
    assert "coletando cotações, setores e histórico" in texto
    assert "VALE3: concluída" in texto
    assert "calculando pesos e risco" in texto
    assert "montando o relatório" in texto


def test_janela_invalida_no_ambiente_mostra_a_mensagem_e_nao_roda(ambiente, monkeypatch):
    """Confere que uma janela de análises inválida para o diagnóstico antes de gastar, com a mensagem do ValueError."""
    monkeypatch.setenv(VARIAVEL_JANELA, "zero")

    at = _rodar(_abrir())

    assert any("precisa ser um inteiro maior que zero" in e.value for e in at.error)
    assert ambiente.chamadas == []


def test_erro_do_gateway_aparece_so_com_o_tipo(ambiente):
    """Confere que a falha de rede mostra o tipo do erro, sem a mensagem que pode trazer a URL."""
    ambiente.erro = httpx.ConnectError("https://gateway-com-chave")

    at = _rodar(_abrir())

    assert any("o gateway não respondeu: ConnectError" in e.value for e in at.error)
    assert "gateway-com-chave" not in _textos(at)


# cobre: 2026-12-10-painel-da-carteira CA2
def test_ca2_yaml_enviado_invalido_mostra_o_erro_e_nao_cria_arquivo(ambiente, monkeypatch):
    antes = sorted(p.name for p in PASTA_DAS_CARTEIRAS.iterdir())
    _enviar(monkeypatch, "upload.yaml", YAML_COM_TICKER_FORA_DO_FORMATO)

    at = _abrir()

    assert any("upload.yaml: ticker fora do formato da B3: 'VALE'" in e.value for e in at.error)
    assert sorted(p.name for p in PASTA_DAS_CARTEIRAS.iterdir()) == antes
    assert ambiente.chamadas == []


# cobre: 2026-12-10-painel-da-carteira CA3
def test_ca3_aba_de_diagnostico_mostra_o_ultimo_registro_sem_rodar(ambiente):
    gravar_diagnostico(
        ambiente.store,
        "exemplo",
        RegistroDiagnostico(
            data="2026-12-09",
            sessao="s1",
            pesos_ativos={"VALE3": 12.3, "ITUB4": 8.0},
            pesos_setores={"Mineração": 12.3, "Bancos": 8.0},
            metricas={"herfindahl": 0.12, "volatilidade_anual_pct": None},
        ),
    )

    at = _abrir()

    texto = _textos(at)
    assert "09/12/2026" in texto
    assert "12,3%" in texto and "8,0%" in texto
    assert "sem dado" in texto
    assert ambiente.chamadas == []


def _gravar_registro_com_metricas(store) -> None:
    gravar_diagnostico(
        store,
        "exemplo",
        RegistroDiagnostico(
            data="2026-12-09",
            sessao="s1",
            pesos_ativos={"VALE3": 12.3, "ITUB4": 8.0},
            pesos_setores={"Mineração": 12.3, "Bancos": 8.0},
            metricas={"retorno_ibov_pct": 4.1, "beta": 0.83, "herfindahl": 0.12, "metrica_nova": 1.5},
        ),
    )


def test_metricas_saem_agrupadas_e_a_desconhecida_cai_em_outras(ambiente):
    _gravar_registro_com_metricas(ambiente.store)

    at = _abrir()

    titulos = [str(m.value) for m in at.markdown if str(m.value).startswith("**")]
    assert titulos[-4:] == ["**Concentração**", "**Risco**", "**Retorno**", "**Outras**"]
    cartoes = {m.label: m.value for m in at.metric}
    assert cartoes["Beta contra o IBOV"] == "0,83"


def test_pesos_trocam_de_barras_para_rosca(ambiente):
    _gravar_registro_com_metricas(ambiente.store)
    at = _abrir()

    def marcas() -> set[str]:
        specs = [json.loads(g.proto.spec) for g in at.get("vega_lite_chart")]
        camadas = [camada["mark"] for spec in specs for camada in spec.get("layer", [spec])]
        return {m if isinstance(m, str) else m["type"] for m in camadas}

    assert marcas() == {"bar", "text"}
    at.button_group(key="forma_dos_pesos").set_value("Rosca").run()
    assert marcas() == {"arc"}
    # A tabela em texto continua embaixo do gráfico, qualquer que seja a forma.
    assert "| VALE3 | 12,3% |" in _textos(at)


def test_historico_do_mesmo_dia_sai_do_mais_recente_para_o_mais_antigo(ambiente):
    for sessao in ("manha", "tarde"):
        gravar_diagnostico(ambiente.store, "exemplo", RegistroDiagnostico(data="2026-12-10", sessao=sessao))
        # No Windows, duas gravações seguidas no store em memória saem com o mesmo updated_at.
        time.sleep(0.05)

    at = _abrir()

    texto = _textos(at)
    assert texto.index("| tarde |") < texto.index("| manha |")


# cobre: 2026-12-10-painel-da-carteira CA4
def test_ca4_conversa_recalcula_sem_o_ativo_e_encerrar_grava_as_teses(ambiente, monkeypatch):
    gravar_perfil(ambiente.store, ler_carteira(EXEMPLO).perfil)
    gravar_diagnostico(
        ambiente.store,
        "exemplo",
        RegistroDiagnostico(
            data="2026-12-09",
            sessao=None,
            pesos_ativos={"VALE3": 12.3, "ITUB4": 8.0, "EGIE3": 5.0},
            pesos_setores={"Mineração": 12.3, "Bancos": 8.0, "Energia": 5.0},
        ),
    )
    sessoes: list[str] = []

    def extrair_falso(llm_, mensagens):
        sessoes.append(sessao_atual())
        return ["Tenho a EGIE3 pelos dividendos."]

    monkeypatch.setattr(conversa, "extrair_teses", extrair_falso)
    at = _abrir()

    at.chat_input(key="pergunta").set_value("e se eu tirar a VALE3?").run()
    texto = _textos(at)
    assert "Sem VALE3, a carteira fica assim" in texto
    assert "| Ativo | Peso |" in texto
    thread = re.search(r"Thread da conversa: (\S+)", texto).group(1)

    at.button(key="encerrar").click().run()
    assert "Teses gravadas: 1." in _textos(at)
    assert sessoes == [thread]  # o gasto da conversa fica agrupado pela thread, como na CLI
    assert len(ambiente.store.search(namespace("exemplo", "teses_conversa"))) == 1


# cobre: 2026-12-10-painel-da-carteira CA5
def test_ca5_aba_de_memoria_mostra_perfil_teses_e_historico(ambiente):
    gravar_perfil(ambiente.store, ler_carteira(EXEMPLO).perfil)
    gravar_diagnostico(
        ambiente.store,
        "exemplo",
        RegistroDiagnostico(
            data="2026-12-09",
            sessao="s1",
            pesos_ativos={"VALE3": 12.3, "ITUB4": 8.0},
            metricas={"volatilidade_anual_pct": 21.8},
        ),
    )
    gravar_diagnostico(ambiente.store, "exemplo", RegistroDiagnostico(data="2026-12-01", sessao=None))
    gravar_teses_da_conversa(
        ambiente.store, "exemplo", ["Tenho a RADL3 por renda recorrente."], "2026-12-10", "conversa-teste"
    )

    at = _abrir()

    texto = _textos(at)
    cartoes = {m.label: m.value for m in at.metric}
    assert cartoes["Limite por ativo"] == "15,0%"
    assert "sem estatais" in texto
    assert "Comprei pelos dividendos." in texto
    assert "Tenho a RADL3 por renda recorrente." in texto
    assert "09/12/2026" in texto and "01/12/2026" in texto
    # Cada linha do histórico traz a sessão e os números, para diagnósticos do mesmo dia se distinguirem.
    assert "| s1 |" in texto and "sem sessão" in texto
    assert "21,8%" in texto and "VALE3 (12,3%)" in texto


def test_sem_memoria_as_abas_avisam_e_o_diagnostico_roda_com_o_aviso(ambiente, monkeypatch):
    monkeypatch.delenv("CARTEIRA_MEMORIA_URL")

    at = _abrir()
    texto = _textos(at)
    assert texto.count("precisa da memória: defina CARTEIRA_MEMORIA_URL") == 2
    assert AVISO_MEMORIA_DESLIGADA in texto

    _rodar(at)
    assert len(ambiente.chamadas) == 1
    assert ambiente.chamadas[0]["store"] is None
    assert ambiente.chamadas[0]["avisos"] == [AVISO_MEMORIA_DESLIGADA]
