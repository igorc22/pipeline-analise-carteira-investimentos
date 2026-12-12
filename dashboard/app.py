"""Painel da carteira: escolhe a carteira, roda o diagnóstico com andamento, conversa e mostra a memória.

Rodar: docker compose up -d --build painel (em http://localhost:8502) ou uv run streamlit run dashboard/app.py.
Sem login e só no localhost: cada diagnóstico gasta chamadas pelo gateway.

Tudo fica neste arquivo, como o briefing permitiu: a tela e os testes não dependem de ajuste no sys.path.
"""

import asyncio
import contextlib
import os
import uuid
from datetime import date, timedelta, timezone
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


# Rótulo curto para caber no cartão; o rótulo longo de ROTULOS_DE_METRICA continua nas tabelas.
METRICAS_DOS_CARTOES = {
    "volatilidade_anual_pct": "Volatilidade anual",
    "var95_dia_pct": "VaR 95% de um dia",
    "beta": "Beta contra o IBOV",
    "cinco_maiores_pct": "Cinco maiores posições",
    "posicoes_efetivas": "Posições efetivas",
}
GRUPOS_DE_METRICA = {
    "Concentração": ["herfindahl", "posicoes_efetivas", "cinco_maiores_pct", "peso_excluido_pct"],
    "Risco": [
        "volatilidade_anual_pct",
        "var95_dia_pct",
        "var95_dia_valor",
        "drawdown_max_pct",
        "beta",
        "correlacao_media",
        "pregoes",
    ],
    "Retorno": ["retorno_carteira_pct", "retorno_ibov_pct", "retorno_cdi_pct"],
}


def _grupos_de_metrica(metricas: dict[str, float | None]) -> dict[str, list[list[str]]]:
    """Linhas de cada grupo, na ordem de GRUPOS_DE_METRICA. Métrica fora dos grupos cai em "Outras", para não sumir."""
    grupos: dict[str, list[list[str]]] = {}
    conhecidas: set[str] = set()
    for grupo, nomes in GRUPOS_DE_METRICA.items():
        conhecidas.update(nomes)
        linhas = [
            [ROTULOS_DE_METRICA.get(nome, nome), _valor_de_metrica(nome, metricas[nome])]
            for nome in nomes
            if nome in metricas
        ]
        if linhas:
            grupos[grupo] = linhas
    outras = [
        [ROTULOS_DE_METRICA.get(nome, nome), _valor_de_metrica(nome, valor)]
        for nome, valor in metricas.items()
        if nome not in conhecidas
    ]
    if outras:
        grupos["Outras"] = outras
    return grupos


def _mostrar_cartoes(metricas: dict[str, float | None]) -> None:
    presentes = [nome for nome in METRICAS_DOS_CARTOES if nome in metricas]
    if not presentes:
        return
    for coluna, nome in zip(st.columns(len(presentes)), presentes, strict=True):
        coluna.metric(METRICAS_DOS_CARTOES[nome], _valor_de_metrica(nome, metricas[nome]), border=True)


FORMA_BARRAS = "Barras"
FORMA_ROSCA = "Rosca"
# Caixa de altura fixa nos dois gráficos: a carteira pode ter N posições, e acima disso a caixa rola.
# A mesma altura nos dois lados deixa os expansores "Ver em tabela" na mesma linha.
ALTURA_DA_CAIXA = 420
ALTURA_DA_BARRA = 28
ALTURA_DA_LEGENDA = 20


def _dados_de_pesos(pesos: dict[str, float], eixo: str):
    import pandas as pd

    ordenados = sorted(pesos.items(), key=lambda item: -item[1])
    return pd.DataFrame(
        {
            eixo: [nome for nome, _ in ordenados],
            "peso": [p for _, p in ordenados],
            # Rótulo escrito pelo código, em vírgula decimal: o formato do Vega sairia com ponto.
            "rotulo": [_peso(p) for _, p in ordenados],
            "legenda": [f"{nome}  {_peso(p)}" for nome, p in ordenados],
        }
    )


def _grafico_de_barras(pesos: dict[str, float], eixo: str):
    """Barras horizontais em ordem decrescente, cada uma com a mesma altura, qualquer que seja o N."""
    import altair as alt

    dados = _dados_de_pesos(pesos, eixo)
    base = alt.Chart(dados).encode(
        y=alt.Y(f"{eixo}:N", sort=None, title=None, axis=alt.Axis(labelLimit=220, labelFontSize=13)),
        x=alt.X("peso:Q", title=None, axis=None),
        tooltip=[alt.Tooltip(f"{eixo}:N"), alt.Tooltip("rotulo:N", title="Peso")],
    )
    barras = base.mark_bar(color="#4c78a8", cornerRadiusEnd=3)
    rotulos = base.mark_text(align="left", dx=4, fontSize=13).encode(text="rotulo:N")
    return (barras + rotulos).properties(height=ALTURA_DA_BARRA * len(dados))


def _grafico_de_rosca(pesos: dict[str, float], eixo: str):
    """Rosca com a legenda ao lado, em ordem decrescente e com o peso no texto."""
    import altair as alt

    dados = _dados_de_pesos(pesos, eixo)
    ordem = list(dados["legenda"])
    # A legenda cresce com o N; a altura acompanha para nenhum item ser cortado, e a caixa rola.
    altura = max(ALTURA_DA_CAIXA - 60, ALTURA_DA_LEGENDA * len(dados))
    return (
        alt.Chart(dados)
        .mark_arc(innerRadius=70, outerRadius=140, stroke="white", strokeWidth=1)
        .encode(
            theta=alt.Theta("peso:Q", stack=True),
            color=alt.Color(
                "legenda:N",
                sort=ordem,
                scale=alt.Scale(scheme="tableau20"),
                legend=alt.Legend(title=None, symbolLimit=0, labelLimit=260, labelFontSize=13),
            ),
            order=alt.Order("peso:Q", sort="descending"),
            tooltip=[alt.Tooltip(f"{eixo}:N"), alt.Tooltip("rotulo:N", title="Peso")],
        )
        .properties(height=altura)
    )


# A tabela em markdown fica com a largura do conteúdo; no bloco das métricas ela ocupa a coluna inteira.
ESTILO_DAS_METRICAS = "<style>.st-key-metricas table { width: 100%; }</style>"


def _mostrar_pesos(coluna, titulo: str, pesos: dict[str, float], eixo: str, forma: str) -> None:
    """Gráfico numa caixa de altura fixa e, num expansor, a mesma tabela em texto, para copiar."""
    coluna.markdown(f"**{titulo}**")
    grafico = _grafico_de_rosca(pesos, eixo) if forma == FORMA_ROSCA else _grafico_de_barras(pesos, eixo)
    with coluna.container(height=ALTURA_DA_CAIXA, border=False):
        st.altair_chart(grafico, use_container_width=True)
    ordenados = sorted(pesos.items(), key=lambda item: -item[1])
    with coluna.expander("Ver em tabela"):
        st.markdown(_tabela([eixo, "Peso"], [":---", "---:"], [[nome, _peso(p)] for nome, p in ordenados]))


def _mostrar_registro(registro: RegistroDiagnostico) -> None:
    """Data, pesos por ativo e por setor e métricas do último diagnóstico gravado. Nada aqui chama a rede."""
    st.subheader(f"Último diagnóstico: {_data_br(registro.data)}")
    if registro.metricas:
        _mostrar_cartoes(registro.metricas)
    if registro.pesos_ativos or registro.pesos_setores:
        # Sem nada marcado, o controle devolve None: vale a forma padrão.
        forma = st.segmented_control(
            "Ver os pesos como", [FORMA_BARRAS, FORMA_ROSCA], default=FORMA_BARRAS, key="forma_dos_pesos"
        ) or FORMA_BARRAS
        esquerda, direita = st.columns(2)
        if registro.pesos_ativos:
            _mostrar_pesos(esquerda, "Peso por ativo", registro.pesos_ativos, "Ativo", forma)
        if registro.pesos_setores:
            _mostrar_pesos(direita, "Peso por setor", registro.pesos_setores, "Setor", forma)
    if not registro.metricas:
        return
    grupos = _grupos_de_metrica(registro.metricas)
    with st.container(key="metricas"):
        st.markdown(ESTILO_DAS_METRICAS, unsafe_allow_html=True)
        for coluna, (grupo, linhas) in zip(st.columns(len(grupos)), grupos.items(), strict=True):
            coluna.markdown(f"**{grupo}**")
            coluna.markdown(_tabela(["Métrica", "Valor"], [":---", "---:"], linhas))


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


# Horário de Brasília sem tzdata na imagem: o Brasil não tem horário de verão desde 2019, então o deslocamento é fixo.
FUSO_DE_BRASILIA = timezone(timedelta(hours=-3))
# Acima disso, a tabela do histórico rola dentro de uma caixa em vez de empurrar a página.
LINHAS_DO_HISTORICO_SEM_ROLAGEM = 10
ESTILO_DA_MEMORIA = "<style>.st-key-memoria table { width: 100%; }</style>"
COLUNAS_DO_HISTORICO = {
    "volatilidade_anual_pct": "Volatilidade",
    "var95_dia_pct": "VaR 95%",
    "cinco_maiores_pct": "Cinco maiores",
    "posicoes_efetivas": "Posições efetivas",
}


def _historico(store, investidor: str) -> list:
    """Itens do histórico de diagnósticos, do mais recente para o mais antigo. A chave `ultimo` é a cópia do mais recente.

    No mesmo dia, quem desempata é o horário da gravação no store.
    """
    itens = store.search(namespace(investidor, "diagnosticos"), limit=LIMITE_DO_HISTORICO)
    return sorted(
        (item for item in itens if item.key != "ultimo"),
        key=lambda item: (item.value["data"], item.updated_at),
        reverse=True,
    )


def _quando(item) -> str:
    """Data do diagnóstico e a hora da gravação, em Brasília (`10/12/2026 14:32`)."""
    hora = item.updated_at.astimezone(FUSO_DE_BRASILIA).strftime("%H:%M") if item.updated_at else ""
    return f"{_data_br(item.value['data'])} {hora}".strip()


def _maior_posicao(pesos: dict[str, float]) -> str:
    if not pesos:
        return "sem dado"
    ticker, peso = max(pesos.items(), key=lambda par: par[1])
    return f"{ticker} ({_peso(peso)})"


def _linha_do_historico(item) -> list[str]:
    valor = item.value
    metricas = valor.get("metricas") or {}
    return [
        _quando(item),
        valor.get("sessao") or "sem sessão",
        *(_valor_de_metrica(nome, metricas.get(nome)) for nome in COLUNAS_DO_HISTORICO),
        _maior_posicao(valor.get("pesos_ativos") or {}),
    ]


def _mostrar_perfil(perfil: PerfilInvestidor) -> None:
    st.subheader("Perfil")
    horizonte = f"{perfil.horizonte_anos} anos" if perfil.horizonte_anos is not None else "não declarado"
    cartoes, detalhes = st.columns([3, 2])
    for coluna, (rotulo, valor) in zip(
        cartoes.columns(3),
        [
            ("Limite por ativo", _limite(perfil.limite_ativo_pct)),
            ("Limite por setor", _limite(perfil.limite_setor_pct)),
            ("Horizonte", horizonte),
        ],
        strict=True,
    ):
        coluna.metric(rotulo, valor, border=True)
    if perfil.restricoes:
        linhas = [[r.nome, ", ".join(r.tickers)] for r in perfil.restricoes]
        detalhes.markdown(_tabela(["Restrição", "Tickers"], [":---", ":---"], linhas))
    else:
        detalhes.markdown("Nenhuma restrição declarada.")
    acompanhamento = ", ".join(perfil.acompanhamento) if perfil.acompanhamento else "nenhum ativo"
    detalhes.markdown(f"Acompanhamento: {acompanhamento}")


def _mostrar_teses(carteira: Carteira, store, investidor: str) -> None:
    do_yaml, da_conversa = st.columns(2)
    do_yaml.subheader("Teses do YAML")
    if carteira.perfil.teses:
        # Entre aspas, como no relatório: a frase é do investidor.
        linhas = [[t.ticker, f'"{t.texto}"', t.indicador or "sem indicador"] for t in carteira.perfil.teses]
        do_yaml.markdown(_tabela(["Ativo", "Tese", "Indicador"], [":---", ":---", ":---"], linhas))
    else:
        do_yaml.info("A carteira não tem teses no YAML.")

    da_conversa.subheader("Teses da conversa")
    ditas = ler_teses_da_conversa(store, investidor)
    if ditas:
        # Mesma regra do relatório: a tese é extraída por modelo e passa pelo detector antes de aparecer.
        linhas = [
            [_data_br(d["data"]), TESE_DE_CONVERSA_OMITIDA if achar_recomendacao(d["texto"]) else d["texto"]]
            for d in ditas
        ]
        da_conversa.markdown(_tabela(["Data", "Tese"], [":---", ":---"], linhas))
    else:
        da_conversa.info("Nenhuma tese registrada a partir de conversa.")


def _mostrar_historico(store, investidor: str) -> None:
    st.subheader("Histórico de diagnósticos")
    itens = _historico(store, investidor)
    if not itens:
        st.info("Nenhum diagnóstico gravado.")
        return
    cabecalho = ["Quando", "Sessão", *COLUNAS_DO_HISTORICO.values(), "Maior posição"]
    alinhamento = [":---", ":---", *(["---:"] * len(COLUNAS_DO_HISTORICO)), ":---"]
    tabela = _tabela(cabecalho, alinhamento, [_linha_do_historico(item) for item in itens])
    st.caption(f"{len(itens)} diagnósticos gravados, do mais recente para o mais antigo.")
    if len(itens) > LINHAS_DO_HISTORICO_SEM_ROLAGEM:
        with st.container(height=420, border=False):
            st.markdown(tabela)
    else:
        st.markdown(tabela)


def _aba_memoria(carteira: Carteira, memoria) -> None:
    if memoria is None:
        st.info(SEM_MEMORIA)
        return
    store = memoria[0]
    investidor = carteira.perfil.investidor_id

    with st.container(key="memoria"):
        st.markdown(ESTILO_DA_MEMORIA, unsafe_allow_html=True)
        item = store.get(namespace(investidor, "perfil"), "atual")
        if item is None:
            st.info("Sem perfil gravado: rode o diagnóstico antes.")
        else:
            _mostrar_perfil(PerfilInvestidor.model_validate(item.value))
        _mostrar_teses(carteira, store, investidor)
        _mostrar_historico(store, investidor)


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
