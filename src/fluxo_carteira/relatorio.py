"""Relatório da carteira, montado em função pura a partir dos números já calculados.

O LLM não entra aqui: pesos, folgas e avisos vêm de `pesos.py`, e o texto das análises
vem do pipeline. Cada texto de análise passa pela checagem de linguagem de recomendação
antes de entrar no relatório, porque o pipeline pode trazer trecho de notícia com esse teor.
"""

from fluxo_carteira.a2a_b3 import ResultadoAnalise
from fluxo_carteira.linguagem import achar_recomendacao
from fluxo_carteira.modelos import TICKER_B3, Carteira
from fluxo_carteira.pesos import SEM_SETOR, ResultadoAtivos, ResultadoSetores

ROTULO = "[Diagnóstico da Carteira]"
AVISO_FIXO = (
    "Este texto é um diagnóstico dos pesos e dos limites declarados pelo investidor e das análises de cada ação, "
    "geradas por um pipeline automatizado. A comparação com os limites descreve a carteira e não indica operação. "
    "Não é recomendação de compra, venda ou manutenção de valor mobiliário."
)
OMITIDO = "texto omitido: o relatório do pipeline traz linguagem de recomendação"
AVISO_OMITIDO = "aviso omitido por linguagem de recomendação"

SEM_DADO = "sem dado"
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
    return (analise.markdown or "").strip() or "análise indisponível: resposta vazia"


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
) -> str:
    """Texto do relatório da carteira, com o rótulo, o aviso fixo e as três seções."""
    secao_analises, avisos_omissao = _secao_analises(carteira, analises)
    # Avisos trazem texto de fora (erro do pipeline e do MCP). Cada um é checado sozinho
    # para que só o contaminado seja omitido e os outros fiquem.
    brutos = [*avisos, *ativos.avisos, *setores.avisos, *avisos_omissao]
    todos_avisos = list(dict.fromkeys(_aviso_limpo(aviso) for aviso in brutos))
    secao_avisos = "\n".join(f"- {aviso}" for aviso in todos_avisos) or "Nenhum aviso."
    paragrafos = [
        ROTULO,
        AVISO_FIXO,
        _secao_ativos(carteira, ativos),
        _secao_setores(carteira, setores),
        secao_analises,
        f"## Avisos\n\n{secao_avisos}",
    ]
    return "\n\n".join(paragrafos) + "\n"
