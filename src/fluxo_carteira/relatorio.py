"""Relatório da carteira, montado em função pura a partir dos números já calculados.

O LLM não entra aqui: pesos, folgas e avisos vêm de `pesos.py`, e o texto das análises
vem do pipeline. Cada texto de análise passa pela checagem de linguagem de recomendação
antes de entrar no relatório, porque o pipeline pode trazer trecho de notícia com esse teor.
"""

from fluxo_carteira.a2a_b3 import ResultadoAnalise
from fluxo_carteira.comparacao import Diferenca, Violacao
from fluxo_carteira.linguagem import achar_recomendacao
from fluxo_carteira.memoria import ContextoDeMemoria
from fluxo_carteira.metricas import Concentracao, RiscoDaCarteira
from fluxo_carteira.modelos import TICKER_B3, Carteira, Tese
from fluxo_carteira.pesos import SEM_SETOR, ResultadoAtivos, ResultadoSetores

ROTULO = "[Diagnóstico da Carteira]"
AVISO_FIXO = (
    "Este texto é um diagnóstico dos pesos e dos limites declarados pelo investidor e das análises de cada ação, "
    "geradas por um pipeline automatizado. A comparação com os limites descreve a carteira e não indica operação. "
    "Não é recomendação de compra, venda ou manutenção de valor mobiliário."
)
AVISO_HISTORICO = (
    "Números históricos do último ano, calculados para uma carteira hipotética que manteve os pesos de hoje "
    "durante todo o período indicado abaixo. Não são o resultado que o investidor obteve e não indicam "
    "resultado futuro."
)
# Sem a explicação, uma contribuição bem maior que o peso parece excesso a corrigir.
CONTRIBUICAO_EXPLICADA = (
    "Contribuição ao risco: a parte da volatilidade da carteira hipotética que vem de cada ativo, "
    "considerando o peso e a correlação com os outros. As contribuições somam 100%."
)
OMITIDO = "texto omitido: o relatório do pipeline traz linguagem de recomendação"
AVISO_OMITIDO = "aviso omitido por linguagem de recomendação"

SEM_DADO = "sem dado"
# Frase fixa do consolidador do pipeline quando ele falha: o markdown que segue traz o erro
# bruto de cada agente (modelo, hash do deployment), que não é análise e não vai ao relatório.
FALHA_DE_CONSOLIDACAO = "Não foi possível consolidar o relatório"
NAO_DECLARADO = "não declarado"
TRADUCAO_DECIMAL = str.maketrans({",": ".", ".": ","})


def _numero(valor: float, casas: int) -> str:
    """Formata com separador de milhar e vírgula decimal, como em `1.234,50`."""
    return f"{valor:,.{casas}f}".translate(TRADUCAO_DECIMAL)


def _valor(valor: float | None) -> str:
    return "R$ " + _numero(valor, 2) if valor is not None else SEM_DADO


def _peso(peso_pct: float | None) -> str:
    return _numero(peso_pct, 1) + "%" if peso_pct is not None else SEM_DADO


def _limite(limite_pct: float | None) -> str:
    return _peso(limite_pct) if limite_pct is not None else NAO_DECLARADO


def _numero_ou_sem_dado(valor: float | None, casas: int) -> str:
    return _numero(valor, casas) if valor is not None else SEM_DADO


def _data_br(data_iso: str | None) -> str:
    """Converte `2026-01-31` em `31/01/2026`, o formato que o investidor lê no Brasil."""
    if data_iso is None:
        return SEM_DADO
    ano, mes, dia = data_iso.split("-")
    return f"{dia}/{mes}/{ano}"


def _situacao(
    peso_pct: float | None, folga_pct: float | None, acima: bool | None, sem_setor: bool = False
) -> str:
    if peso_pct is None:
        return "sem cotação"
    if sem_setor:
        return "fora da comparação com o limite"
    if acima is None:
        return "limite não declarado"
    if acima:
        return f"acima do limite em {_numero(-folga_pct, 1)} p.p."
    return f"abaixo do limite em {_numero(folga_pct, 1)} p.p."


def _tabela(cabecalho: list[str], alinhamento: list[str], linhas: list[list[str]]) -> str:
    partes = [f"| {' | '.join(cabecalho)} |", f"| {' | '.join(alinhamento)} |"]
    partes += [f"| {' | '.join(linha)} |" for linha in linhas]
    return "\n".join(partes)


def _secao_ativos(carteira: Carteira, ativos: ResultadoAtivos) -> str:
    quantidades = {posicao.ticker: posicao.quantidade for posicao in carteira.posicoes}
    linhas = [
        [
            item.ticker,
            _numero(quantidades[item.ticker], 0),
            _valor(item.valor),
            _peso(item.peso_pct),
            _situacao(item.peso_pct, item.folga_pct, item.acima_do_limite),
        ]
        for item in ativos.itens
    ]
    tabela = _tabela(
        ["Ativo", "Quantidade", "Valor", "Peso", "Situação"],
        [":---", "---:", "---:", "---:", ":---"],
        linhas,
    )
    rodape = (
        f"Valor total considerado: {_valor(ativos.total)}. "
        f"Limite declarado por ativo: {_limite(carteira.perfil.limite_ativo_pct)}."
    )
    return f"## Pesos por ativo\n\n{tabela}\n\n{rodape}"


def _secao_setores(carteira: Carteira, setores: ResultadoSetores) -> str:
    if setores.grupos:
        linhas = [
            [
                grupo.setor,
                ", ".join(grupo.tickers),
                _valor(grupo.valor),
                _peso(grupo.peso_pct),
                _situacao(
                    grupo.peso_pct,
                    grupo.folga_pct,
                    grupo.acima_do_limite,
                    sem_setor=grupo.setor == SEM_SETOR,
                ),
            ]
            for grupo in setores.grupos
        ]
        corpo = _tabela(
            ["Setor", "Ativos", "Valor", "Peso", "Situação"],
            [":---", ":---", "---:", "---:", ":---"],
            linhas,
        )
    else:
        corpo = "Nenhum setor calculado."
    return "\n\n".join(
        [
            "## Pesos por setor",
            corpo,
            f"Limite declarado por setor: {_limite(carteira.perfil.limite_setor_pct)}.",
        ]
    )


def _texto(valor: object) -> str:
    return str(valor).strip() if valor is not None else ""


def _itens(valor: list | None) -> list[str]:
    return [texto for texto in (_texto(item) for item in valor or []) if texto]


def _blocos_do_relatorio(relatorio: dict) -> list[str]:
    blocos = []
    resumo = _texto(relatorio.get("resumo"))
    if resumo:
        blocos.append(f"Resumo: {resumo}")
    riscos = _itens(relatorio.get("riscos"))
    if riscos:
        blocos.append("Riscos:\n" + "\n".join(f"- {item}" for item in riscos))
    limitacoes = _itens(relatorio.get("limitacoes"))
    if limitacoes:
        blocos.append("Limitações:\n" + "\n".join(f"- {item}" for item in limitacoes))
    diagnostico = _texto(relatorio.get("diagnostico"))
    if diagnostico:
        blocos.append(f"Diagnóstico: {diagnostico}")
    return blocos


def _texto_da_analise(analise: ResultadoAnalise | None) -> str:
    if analise is None:
        return "análise indisponível: sem resultado"
    if analise.estado != "concluida":
        return f"análise indisponível: {analise.estado}"
    if isinstance(analise.relatorio, dict):
        blocos = _blocos_do_relatorio(analise.relatorio)
        if blocos:
            return "\n\n".join(blocos)
    markdown = (analise.markdown or "").strip()
    if FALHA_DE_CONSOLIDACAO in markdown:
        return "análise indisponível: o pipeline não consolidou o relatório"
    return markdown or "análise indisponível: resposta vazia"


def _secao_analises(
    carteira: Carteira, analises: dict[str, ResultadoAnalise]
) -> tuple[str, list[str]]:
    """Seção de cada ação e os avisos das que tiveram texto omitido por recomendação."""
    avisos_omissao = []
    paragrafos = ["## Análise por ação"]
    for posicao in carteira.posicoes:
        texto = _texto_da_analise(analises.get(posicao.ticker))
        if achar_recomendacao(texto):
            texto = OMITIDO
            avisos_omissao.append(
                f"{posicao.ticker}: texto da análise omitido por linguagem de recomendação"
            )
        paragrafos.append(f"### {posicao.ticker}\n\n{texto}")
    return "\n\n".join(paragrafos), avisos_omissao


def _secao_concentracao(concentracao: Concentracao | None) -> str:
    if concentracao is None or concentracao.herfindahl is None:
        return "Índice de Herfindahl: sem dado."
    return (
        f"Índice de Herfindahl: {_numero(concentracao.herfindahl, 3)}, equivalente a "
        f"{_numero(concentracao.posicoes_efetivas, 1)} posições de mesmo peso. "
        f"As cinco maiores posições somam {_peso(concentracao.cinco_maiores_pct)} da carteira."
    )


def _secao_medidas(risco: RiscoDaCarteira) -> str:
    # VaR sem o valor em reais não mostra a perda, então a célula inteira fica sem dado.
    if risco.var95_dia_pct is None or risco.var95_dia_valor is None:
        var = SEM_DADO
    else:
        var = f"{_peso(risco.var95_dia_pct)} ({_valor(risco.var95_dia_valor)} sobre o valor considerado)"
    return _tabela(
        ["Medida", "Valor"],
        [":---", "---:"],
        [
            ["Volatilidade anual", _peso(risco.volatilidade_anual_pct)],
            ["VaR 95% de um dia (histórico)", var],
            ["Maior queda no período", _peso(risco.drawdown_max_pct)],
            ["Beta contra o IBOV", _numero_ou_sem_dado(risco.beta, 2)],
            # O fechamento do MCP B3 vem ajustado (yfinance com auto_adjust), então o retorno já inclui proventos.
            ["Retorno hipotético com os pesos de hoje, com proventos", _peso(risco.retorno_carteira_pct)],
        ],
    )


def _secao_ibov_e_cdi(risco: RiscoDaCarteira) -> str:
    # Fora da tabela da carteira para o IBOV e o CDI não serem lidos como régua de desempenho.
    ibov = (
        f"o IBOV variou {_peso(risco.retorno_ibov_pct)}"
        if risco.retorno_ibov_pct is not None
        else "o IBOV ficou sem dado"
    )
    cdi = (
        f"o CDI acumulou {_peso(risco.retorno_cdi_pct)}"
        if risco.retorno_cdi_pct is not None
        else "o CDI ficou sem dado"
    )
    return f"No mesmo período, {ibov} e {cdi}."


def _secao_correlacao(risco: RiscoDaCarteira) -> str:
    media = (
        f"Correlação média entre os pares: {_numero(risco.correlacao_media, 2)}."
        if risco.correlacao_media is not None
        else "Correlação média entre os pares: sem dado."
    )
    partes = [media]
    if risco.pares_mais_correlacionados:
        partes[0] += " Os pares de correlação mais alta:"
        partes.append(
            _tabela(
                ["Par", "Correlação"],
                [":---", "---:"],
                [
                    [f"{par.primeiro} e {par.segundo}", _numero(par.correlacao, 2)]
                    for par in risco.pares_mais_correlacionados
                ],
            )
        )
    return "\n\n".join(partes)


def _secao_risco(risco: RiscoDaCarteira) -> str:
    """Medidas do último ano, correlação e contribuição, com o dado que faltou marcado como sem dado."""
    partes = [
        _secao_medidas(risco),
        _secao_ibov_e_cdi(risco),
        _secao_correlacao(risco),
    ]
    if risco.contribuicao_pct:
        partes.append(CONTRIBUICAO_EXPLICADA)
        partes.append(
            _tabela(
                ["Ativo", "Peso considerado", "Contribuição ao risco"],
                [":---", "---:", "---:"],
                [
                    [
                        ticker,
                        _peso(risco.pesos_pct.get(ticker)),
                        _peso(risco.contribuicao_pct.get(ticker)),
                    ]
                    for ticker in risco.tickers
                ],
            )
        )
    datas = f"de {_data_br(risco.data_inicial)} a {_data_br(risco.data_final)}"
    periodo = f"Período: {risco.pregoes} pregões, {datas}, com {len(risco.tickers)} ativos."
    if risco.peso_excluido_pct > 0:
        periodo += (
            f" Os ativos fora do cálculo somam {_peso(risco.peso_excluido_pct)} da carteira, e os pesos "
            "dos outros foram reescalados para somar 100%."
        )
    partes.append(periodo)
    return "\n\n".join(partes)


def _secao_concentracao_e_risco(
    concentracao: Concentracao | None, risco: RiscoDaCarteira | None
) -> str:
    """Seção entre setores e análises; sem risco calculado, diz `sem dado` e aponta os avisos."""
    partes = [
        "## Concentração e risco",
        AVISO_HISTORICO,
        _secao_concentracao(concentracao),
    ]
    if risco is None or risco.pregoes == 0:
        partes.append("Risco, correlação, IBOV e CDI do período: sem dado (ver os avisos).")
    else:
        partes.append(_secao_risco(risco))
    return "\n\n".join(partes)


ROTULOS_DE_INDICADOR = {"dividend_yield": "Dividend yield", "pl": "P/L", "roe": "ROE"}


def _peso_ou_traco(peso_pct: float | None) -> str:
    # Traço e não `sem dado`: o peso falta num dos diagnósticos, que é a diferença de cobertura, não de dado.
    return _peso(peso_pct) if peso_pct is not None else "-"


def _diferenca_pp(diferenca_pp: float | None) -> str:
    if diferenca_pp is None:
        return "-"
    # Arredonda antes do sinal, para `-0,04` sair como `0,0 p.p.` e não como `-0,0 p.p.`.
    arredondada = round(diferenca_pp, 1)
    if arredondada == 0:
        return "0,0 p.p."
    sinal = "+" if arredondada > 0 else ""
    return f"{sinal}{_numero(arredondada, 1)} p.p."


def _tabela_de_diferencas(rotulo: str, diferencas: list[Diferenca]) -> str:
    linhas = [
        [
            diferenca.nome,
            _peso_ou_traco(diferenca.antes_pct),
            _peso_ou_traco(diferenca.agora_pct),
            _diferenca_pp(diferenca.diferenca_pp),
        ]
        for diferenca in diferencas
    ]
    return _tabela([rotulo, "Antes", "Agora", "Diferença"], [":---", "---:", "---:", "---:"], linhas)


def _secao_desde_o_ultimo(memoria: ContextoDeMemoria) -> str:
    if memoria.anterior is None:
        return "## Desde o último diagnóstico\n\nEste é o primeiro diagnóstico gravado para este investidor."
    return "\n\n".join(
        [
            "## Desde o último diagnóstico",
            f"Comparado com o diagnóstico de {_data_br(memoria.anterior.data)}.",
            _tabela_de_diferencas("Ativo", memoria.diferencas_ativos),
            _tabela_de_diferencas("Setor", memoria.diferencas_setores),
        ]
    )


def _secao_restricoes(violacoes: list[Violacao]) -> str:
    linhas = [
        f"- {violacao.restricao}: {', '.join(violacao.tickers)} na carteira."
        if violacao.tickers
        else f"- {violacao.restricao}: nenhuma posição da carteira."
        for violacao in violacoes
    ]
    return "## Restrições declaradas\n\n" + "\n".join(linhas)


def _valor_do_indicador(indicador: str, valor: float | None) -> str:
    if valor is None:
        return SEM_DADO
    if indicador == "pl":
        return _numero(valor, 2)
    return _peso(valor)


def _linha_da_tese(tese: Tese, memoria: ContextoDeMemoria) -> str:
    linha = f'- {tese.ticker}: "{tese.texto}"'
    if tese.indicador is None:
        return linha
    antes = None
    if memoria.anterior is not None:
        antes = memoria.anterior.indicadores.get(tese.ticker, {}).get(tese.indicador)
    agora = memoria.indicadores_agora.get(tese.ticker, {}).get(tese.indicador)
    rotulo = ROTULOS_DE_INDICADOR[tese.indicador]
    return (
        f"{linha} {rotulo}: {_valor_do_indicador(tese.indicador, antes)} no diagnóstico anterior, "
        f"{_valor_do_indicador(tese.indicador, agora)} agora."
    )


TESE_DE_CONVERSA_OMITIDA = "texto omitido: a frase extraída traz linguagem de recomendação"


def _linha_de_conversa(tese: dict) -> str:
    # A tese de conversa é extraída por um modelo e pode ser paráfrase: sai sem aspas e passa pelo detector.
    texto = TESE_DE_CONVERSA_OMITIDA if achar_recomendacao(tese["texto"]) else tese["texto"]
    return f"- registrada a partir da conversa de {_data_br(tese['data'])}: {texto}"


def _secao_teses(memoria: ContextoDeMemoria) -> str:
    # As declaradas no YAML vêm antes: são o que o investidor escreveu como plano, a conversa vem depois.
    linhas = [_linha_da_tese(tese, memoria) for tese in memoria.teses]
    linhas += [_linha_de_conversa(tese) for tese in memoria.teses_conversa]
    return "## Teses declaradas\n\n" + "\n".join(linhas)


def _secoes_de_memoria(memoria: ContextoDeMemoria) -> list[str]:
    """Diferença desde o último diagnóstico, e as restrições e teses só quando o perfil ou a conversa as trazem."""
    secoes = [_secao_desde_o_ultimo(memoria)]
    if memoria.violacoes:
        secoes.append(_secao_restricoes(memoria.violacoes))
    if memoria.teses or memoria.teses_conversa:
        secoes.append(_secao_teses(memoria))
    return secoes


def _aviso_limpo(aviso: str) -> str:
    """O aviso como veio, ou a frase de omissão, que mantém o ticker para o investidor saber qual ativo foi."""
    if not achar_recomendacao(aviso):
        return aviso
    ticker, separador, _ = aviso.partition(": ")
    if separador and TICKER_B3.match(ticker):
        return f"{ticker}: {AVISO_OMITIDO}"
    return AVISO_OMITIDO


def montar_relatorio(
    carteira: Carteira,
    ativos: ResultadoAtivos,
    setores: ResultadoSetores,
    analises: dict[str, ResultadoAnalise],
    avisos: list[str],
    concentracao: Concentracao | None = None,
    risco: RiscoDaCarteira | None = None,
    memoria: ContextoDeMemoria | None = None,
) -> str:
    """Texto do relatório da carteira, com o rótulo, o aviso fixo e as seções. Concentração, risco e memória entram só quando vêm."""
    secao_analises, avisos_omissao = _secao_analises(carteira, analises)
    # Avisos trazem texto de fora (erro do pipeline e do MCP). Cada um é checado sozinho
    # para que só o contaminado seja omitido e os outros fiquem.
    avisos_risco = risco.avisos if risco is not None else []
    brutos = [*avisos, *ativos.avisos, *setores.avisos, *avisos_risco, *avisos_omissao]
    todos_avisos = list(dict.fromkeys(_aviso_limpo(aviso) for aviso in brutos))
    secao_avisos = "\n".join(f"- {aviso}" for aviso in todos_avisos) or "Nenhum aviso."
    paragrafos = [
        ROTULO,
        AVISO_FIXO,
        _secao_ativos(carteira, ativos),
        _secao_setores(carteira, setores),
    ]
    if concentracao is not None or risco is not None:
        paragrafos.append(_secao_concentracao_e_risco(concentracao, risco))
    if memoria is not None:
        paragrafos += _secoes_de_memoria(memoria)
    paragrafos += [
        secao_analises,
        f"## Avisos\n\n{secao_avisos}",
    ]
    return "\n\n".join(paragrafos) + "\n"
