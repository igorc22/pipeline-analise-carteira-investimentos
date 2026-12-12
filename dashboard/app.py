"""Painel da carteira: escolhe a carteira, roda o diagnóstico com andamento, conversa e mostra a memória.

Rodar: docker compose up -d --build painel (em http://localhost:8502) ou uv run streamlit run dashboard/app.py.
Sem login e só no localhost: cada diagnóstico gasta chamadas pelo gateway.

Tudo fica neste arquivo, como o briefing permitiu: a tela e os testes não dependem de ajuste no sys.path.
"""

import asyncio
import contextlib
import os
import uuid
from datetime import date
from pathlib import Path

import httpx
import streamlit as st

from fluxo_carteira.a2a_b3 import ResultadoAnalise, cliente_a2a_do_ambiente
from fluxo_carteira.cli import AVISO_MEMORIA_DESLIGADA
from fluxo_carteira.conversa import (
    abrir_checkpointer,
    construir_conversa,
    encerrar_conversa,
    perguntar,
)
from fluxo_carteira.grafo import analises_simultaneas_do_ambiente, diagnosticar
from fluxo_carteira.leitor import CarteiraInvalida, ler_carteira, ler_carteira_de_texto
from fluxo_carteira.linguagem import achar_recomendacao
from fluxo_carteira.llm import criar_embeddings, criar_llm
from fluxo_carteira.mcp_b3 import cliente_do_ambiente
from fluxo_carteira.memoria import (
    RegistroDiagnostico,
    abrir_store,
    ler_teses_da_conversa,
    ler_ultimo_diagnostico,
    namespace,
)
from fluxo_carteira.modelos import Carteira, PerfilInvestidor
from fluxo_carteira.rastreio import metadados_da_execucao, sessao_da_execucao
from fluxo_carteira.relatorio import TESE_DE_CONVERSA_OMITIDA, _numero, _peso, _tabela

RAIZ = Path(__file__).resolve().parents[1]
PASTA_DAS_CARTEIRAS = RAIZ / "carteiras"
VARIAVEL_MEMORIA = "CARTEIRA_MEMORIA_URL"
AVISO_CUSTO = (
    "Cada diagnóstico pede uma análise por ação ao pipeline: cerca de US$ 0,16 e de 3 a 4 minutos para 12 ações."
)


def aviso_de_custo(acoes: int) -> str:
    """O aviso de custo com o número de ações da carteira aberta, a partir do que se mediu com 12."""
    return f"{AVISO_CUSTO} Esta carteira tem {acoes} ações."
SEM_MEMORIA = "Esta aba precisa da memória: defina CARTEIRA_MEMORIA_URL."
LIMITE_DO_HISTORICO = 1000
# O estado da análise vem como identificador do código; na tela, em português.
ESTADOS = {
    "concluida": "concluída",
    "recusada": "recusada pelo pipeline",
    "falhou": "falhou",
    "tempo_esgotado": "tempo esgotado",
    "erro_de_comunicacao": "erro de comunicação",
    "resposta_invalida": "resposta inválida",
}
# Nome do nó no grafo, traduzido para o investidor. `analisar_ativo` não entra: cada ativo vira uma linha com o estado.
ETAPAS = {
    "coletar_mercado": "coletando cotações, setores e histórico",
    "calcular_pesos": "calculando pesos e risco",
    "ler_memoria": "lendo a memória",
    "montar_relatorio": "montando o relatório",
    "gravar_memoria": "gravando a memória",
}
# Rótulos iguais aos de relatorio.py, para o número da tela e o do relatório dizerem a mesma coisa.
ROTULOS_DE_METRICA = {
    "herfindahl": "Índice de Herfindahl",
    "posicoes_efetivas": "Posições efetivas",
    "cinco_maiores_pct": "Peso das cinco maiores posições",
    "peso_excluido_pct": "Peso fora do cálculo de risco",
    "pregoes": "Pregões no período",
    "volatilidade_anual_pct": "Volatilidade anual",
    "var95_dia_pct": "VaR 95% de um dia (histórico)",
    "var95_dia_valor": "VaR 95% de um dia, em R$",
    "drawdown_max_pct": "Maior queda no período",
    "beta": "Beta contra o IBOV",
    "correlacao_media": "Correlação média entre os pares",
    "retorno_carteira_pct": "Retorno hipotético com os pesos de hoje, com proventos",
    "retorno_ibov_pct": "Retorno do IBOV no período",
    "retorno_cdi_pct": "Retorno do CDI no período",
}


def listar_carteiras() -> list[str]:
    """Nomes dos YAML de carteiras/, em ordem. Sem a pasta, a lista é vazia."""
    if not PASTA_DAS_CARTEIRAS.is_dir():
        return []
    return sorted(caminho.name for caminho in PASTA_DAS_CARTEIRAS.glob("*.yaml"))


def carregar_carteira(envio, nome_escolhido: str | None) -> Carteira:
    """Carteira enviada, se houver, ou a escolhida na pasta. Os erros saem como CarteiraInvalida, com a mensagem do leitor.

    O envio é lido em memória e nunca gravado em carteiras/.
    """
    if envio is not None:
        try:
            texto = envio.getvalue().decode("utf-8")
        except UnicodeDecodeError as erro:
            raise CarteiraInvalida(f"{envio.name}: o arquivo precisa estar em UTF-8") from erro
        return ler_carteira_de_texto(texto, envio.name)
    if nome_escolhido is None:
        raise CarteiraInvalida("Não há carteira em carteiras/: envie um YAML.")
    return ler_carteira(PASTA_DAS_CARTEIRAS / nome_escolhido)


def descrever_andamento(no: str, atualizacao: dict) -> list[str]:
    """Linhas de andamento de um nó que terminou: cada análise com o ticker e o estado, ou a etapa traduzida."""
    if no == "analisar_ativo":
        analises: dict[str, ResultadoAnalise] = atualizacao.get("analises", {})
        return [f"{ticker}: {ESTADOS.get(resultado.estado, resultado.estado)}" for ticker, resultado in analises.items()]
    return [ETAPAS.get(no, no)]


async def _diagnosticar_async(carteira: Carteira, store, avisos: list[str], ao_avancar, janela: int) -> str:
    """Abre o cliente do A2A e roda o grafo. Mesmo caminho da CLI."""
    async with cliente_a2a_do_ambiente() as a2a:
        return await diagnosticar(
            carteira,
            cliente_do_ambiente(),
            a2a,
            janela,
            store=store,
            avisos_iniciais=avisos,
            ao_avancar=ao_avancar,
        )


def rodar_diagnostico(carteira: Carteira, store, avisos: list[str], ao_avancar, janela: int) -> str:
    """Roda o diagnóstico dentro da sessão do gateway, para o gasto da carteira ficar agrupado."""
    investidor = carteira.perfil.investidor_id
    sessao = f"painel-{investidor}-{uuid.uuid4().hex[:8]}"
    with sessao_da_execucao(sessao), metadados_da_execucao(investidor=investidor, origem="painel"):
        return asyncio.run(_diagnosticar_async(carteira, store, avisos, ao_avancar, janela))


@st.cache_resource
def _recursos_da_memoria(url: str):
    """Store e checkpointer Postgres, abertos uma vez por processo.

    A pilha vai junto no retorno: sem uma referência, o coletor fecha as conexões.
    """
    pilha = contextlib.ExitStack()
    store = pilha.enter_context(abrir_store(url, criar_embeddings()))
    saver = pilha.enter_context(abrir_checkpointer(url))
    return store, saver, pilha


@st.cache_resource
def _llm():
    return criar_llm()


def _memoria():
    """Store e checkpointer da memória, ou None quando CARTEIRA_MEMORIA_URL não está definida."""
    url = os.getenv(VARIAVEL_MEMORIA)
    if not url:
        return None
    return _recursos_da_memoria(url)


def _limite(limite_pct: float | None) -> str:
    return _peso(limite_pct) if limite_pct is not None else "não declarado"


def _data_br(data_iso: str) -> str:
    """Converte `2026-12-09` em `09/12/2026`."""
    return "/".join(reversed(data_iso.split("-")))


def _valor_de_metrica(nome: str, valor: float | None) -> str:
    if valor is None:
        return "sem dado"
    # Contagem (pregões) sai inteira: `252,00` pregões não existe.
    if isinstance(valor, int):
        return str(valor)
    if nome.endswith("_pct"):
        return _peso(valor)
    if nome.endswith("_valor"):
        return "R$ " + _numero(valor, 2)
    return _numero(valor, 2)


def _mostrar_registro(registro: RegistroDiagnostico) -> None:
    """Data, pesos por ativo e por setor e métricas do último diagnóstico gravado. Nada aqui chama a rede."""
    st.subheader(f"Último diagnóstico: {_data_br(registro.data)}")
    if registro.pesos_ativos:
        ativos = sorted(registro.pesos_ativos.items(), key=lambda item: -item[1])
        st.markdown(_tabela(["Ativo", "Peso"], [":---", "---:"], [[t, _peso(p)] for t, p in ativos]))
    if registro.pesos_setores:
        setores = sorted(registro.pesos_setores.items(), key=lambda item: -item[1])
        st.markdown(_tabela(["Setor", "Peso"], [":---", "---:"], [[s, _peso(p)] for s, p in setores]))
    if registro.metricas:
        linhas = [
            [ROTULOS_DE_METRICA.get(nome, nome), _valor_de_metrica(nome, valor)]
            for nome, valor in registro.metricas.items()
        ]
        st.markdown(_tabela(["Métrica", "Valor"], [":---", "---:"], linhas))


def _mostrar_relatorio(investidor: str, texto: str) -> None:
    """Relatório da sessão com o download em .md. Não é gravado na memória: traz texto do pipeline."""
    st.markdown(texto)
    st.download_button(
        "Baixar o relatório em .md",
        data=texto.encode("utf-8"),
        file_name=f"diagnostico-{investidor}-{date.today().isoformat()}.md",
        mime="text/markdown",
    )


def _rodar(carteira: Carteira, memoria) -> None:
    """Roda o diagnóstico com o andamento num st.status e guarda o relatório na sessão da tela."""
    investidor = carteira.perfil.investidor_id
    store = memoria[0] if memoria is not None else None
    avisos = [] if memoria is not None else [AVISO_MEMORIA_DESLIGADA]
    try:
        # Janela inválida no ambiente: a mensagem do ValueError traz só o valor da variável, sem segredo.
        janela = analises_simultaneas_do_ambiente()
    except ValueError as erro:
        st.error(str(erro))
        return
    with st.status("Rodando o diagnóstico", expanded=True) as status:

        def ao_avancar(no: str, atualizacao: dict) -> None:
            for linha in descrever_andamento(no, atualizacao):
                status.write(linha)

        try:
            texto = rodar_diagnostico(carteira, store, avisos, ao_avancar, janela)
        except httpx.HTTPError as erro:
            # Só o tipo: a mensagem de rede pode trazer a URL.
            status.update(label="O diagnóstico falhou", state="error", expanded=True)
            st.error(f"o gateway não respondeu: {type(erro).__name__}")
            return
        except Exception as erro:  # noqa: BLE001 - a tela não pode cair: qualquer falha vira aviso, só com o tipo
            status.update(label="O diagnóstico falhou", state="error", expanded=True)
            st.error(f"o diagnóstico falhou: {type(erro).__name__}")
            return
        status.update(label="Diagnóstico concluído", state="complete", expanded=False)
    st.session_state["relatorio"] = (investidor, texto)


def _aba_diagnostico(carteira: Carteira, memoria) -> None:
    investidor = carteira.perfil.investidor_id
    if memoria is not None:
        registro = ler_ultimo_diagnostico(memoria[0], investidor)
        if registro is not None:
            _mostrar_registro(registro)
        else:
            st.info("Ainda não há diagnóstico gravado para este investidor.")
    else:
        st.warning(AVISO_MEMORIA_DESLIGADA)
    st.info(aviso_de_custo(len(carteira.posicoes)))
    if st.button("Rodar diagnóstico", key="rodar"):
        _rodar(carteira, memoria)
    relatorio = st.session_state.get("relatorio")
    if relatorio is not None and relatorio[0] == investidor:
        _mostrar_relatorio(investidor, relatorio[1])


def _nova_conversa(investidor: str) -> None:
    st.session_state["conversa_de"] = investidor
    st.session_state["thread"] = f"conversa-{investidor}-{uuid.uuid4().hex[:8]}"
    st.session_state["mensagens"] = []


def _aba_conversa(carteira: Carteira, memoria) -> None:
    if memoria is None:
        st.info(SEM_MEMORIA)
        return
    store, saver, _ = memoria
    investidor = carteira.perfil.investidor_id
    if st.session_state.get("conversa_de") != investidor:
        _nova_conversa(investidor)
    thread = st.session_state["thread"]
    llm = _llm()
    grafo = construir_conversa(llm, store, saver)
    st.caption(f"Thread da conversa: {thread}")
    if (gravadas := st.session_state.pop("teses_gravadas", None)) is not None:
        st.success(f"Teses gravadas: {gravadas}.")
    # A sessão é a thread, como na CLI: o gasto da conversa fica agrupado pelo id que a tela mostra.
    with sessao_da_execucao(thread), metadados_da_execucao(investidor=investidor, origem="painel"):
        if st.button("Encerrar e registrar teses", key="encerrar"):
            gravadas = encerrar_conversa(grafo, thread, llm, store, investidor, date.today().isoformat())
            _nova_conversa(investidor)
            st.session_state["teses_gravadas"] = gravadas
            st.rerun()
    for papel, texto in st.session_state["mensagens"]:
        with st.chat_message(papel):
            st.markdown(texto)
    pergunta = st.chat_input("Pergunte sobre o último diagnóstico, por exemplo: e se eu tirar a VALE3?", key="pergunta")
    if pergunta:
        with sessao_da_execucao(thread), metadados_da_execucao(investidor=investidor, origem="painel"):
            resposta = perguntar(grafo, thread, investidor, pergunta)
        st.session_state["mensagens"].append(("user", pergunta))
        st.session_state["mensagens"].append(("assistant", resposta))
        st.rerun()


def _historico(store, investidor: str) -> list[str]:
    """Datas dos diagnósticos gravados, da mais recente para a mais antiga. A chave `ultimo` é a cópia do mais recente."""
    itens = store.search(namespace(investidor, "diagnosticos"), limit=LIMITE_DO_HISTORICO)
    return sorted((item.value["data"] for item in itens if item.key != "ultimo"), reverse=True)


def _aba_memoria(carteira: Carteira, memoria) -> None:
    if memoria is None:
        st.info(SEM_MEMORIA)
        return
    store = memoria[0]
    investidor = carteira.perfil.investidor_id

    item = store.get(namespace(investidor, "perfil"), "atual")
    if item is None:
        st.info("Sem perfil gravado: rode o diagnóstico antes.")
    else:
        perfil = PerfilInvestidor.model_validate(item.value)
        st.subheader("Perfil")
        horizonte = f"{perfil.horizonte_anos} anos" if perfil.horizonte_anos is not None else "não declarado"
        st.markdown(
            f"- Limite por ativo: {_limite(perfil.limite_ativo_pct)}\n"
            f"- Limite por setor: {_limite(perfil.limite_setor_pct)}\n"
            f"- Horizonte: {horizonte}"
        )
        if perfil.restricoes:
            linhas = [[r.nome, ", ".join(r.tickers)] for r in perfil.restricoes]
            st.markdown(_tabela(["Restrição", "Tickers"], [":---", ":---"], linhas))
        if perfil.acompanhamento:
            st.markdown("Acompanhamento: " + ", ".join(perfil.acompanhamento))

    st.subheader("Teses do YAML")
    if carteira.perfil.teses:
        for tese in carteira.perfil.teses:
            st.markdown(f'- {tese.ticker}: "{tese.texto}"')  # entre aspas, como no relatório: a frase é do investidor
    else:
        st.info("A carteira não tem teses no YAML.")

    st.subheader("Teses registradas a partir de conversa")
    ditas = ler_teses_da_conversa(store, investidor)
    if ditas:
        # Mesma regra do relatório: a tese é extraída por modelo e passa pelo detector antes de aparecer.
        linhas = [
            [_data_br(d["data"]), TESE_DE_CONVERSA_OMITIDA if achar_recomendacao(d["texto"]) else d["texto"]]
            for d in ditas
        ]
        st.markdown(_tabela(["Data", "Tese"], [":---", ":---"], linhas))
    else:
        st.info("Nenhuma tese registrada a partir de conversa.")

    st.subheader("Histórico de diagnósticos")
    datas = _historico(store, investidor)
    if datas:
        st.markdown("\n".join(f"- {_data_br(data)}" for data in datas))
    else:
        st.info("Nenhum diagnóstico gravado.")


def _barra_lateral() -> tuple[object, str | None]:
    """Seleção da carteira da pasta e envio de um YAML. O envio, se houver, tem prioridade."""
    nomes = listar_carteiras()
    with st.sidebar:
        escolhida = st.selectbox(
            "Carteira em carteiras/",
            options=nomes,
            index=0 if nomes else None,
            key="carteira",
        )
        envio = st.file_uploader("Ou envie um YAML de carteira", type=["yaml", "yml"], key="envio")
        url = os.getenv(VARIAVEL_MEMORIA)
        st.caption("Memória: ligada" if url else "Memória: desligada (CARTEIRA_MEMORIA_URL não definida)")
    return envio, escolhida


def main() -> None:
    st.set_page_config(page_title="Carteira", layout="wide")
    st.title("Diagnóstico da carteira")

    envio, escolhida = _barra_lateral()
    try:
        carteira = carregar_carteira(envio, escolhida)
    except ValueError as erro:
        st.error(str(erro))
        st.stop()

    try:
        memoria = _memoria()
    except Exception as erro:  # noqa: BLE001 - a conexão com o Postgres pode falhar de muitos jeitos, e só o tipo sai na tela
        st.error(f"não foi possível abrir a memória: {type(erro).__name__}")
        st.stop()

    aba_diagnostico, aba_conversa, aba_memoria = st.tabs(["Diagnóstico", "Conversa", "Memória"])
    with aba_diagnostico:
        _aba_diagnostico(carteira, memoria)
    with aba_conversa:
        _aba_conversa(carteira, memoria)
    with aba_memoria:
        _aba_memoria(carteira, memoria)


main()
