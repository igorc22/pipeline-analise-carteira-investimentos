"""Peso por ativo e peso por setor. Funções puras: cotações e setores entram como argumento."""

from dataclasses import dataclass, field

from fluxo_carteira.modelos import Posicao

SEM_SETOR = "sem setor informado"


@dataclass(frozen=True)
class PesoAtivo:
    ticker: str
    valor: float | None
    peso_pct: float | None
    folga_pct: float | None
    acima_do_limite: bool | None


@dataclass(frozen=True)
class ResultadoAtivos:
    itens: list[PesoAtivo]
    total: float
    avisos: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class PesoSetor:
    setor: str
    tickers: list[str]
    valor: float
    peso_pct: float
    folga_pct: float | None
    acima_do_limite: bool | None


@dataclass(frozen=True)
class ResultadoSetores:
    grupos: list[PesoSetor]
    total: float
    avisos: list[str] = field(default_factory=list)


def _valores(posicoes: list[Posicao], cotacoes: dict[str, float | None]) -> tuple[dict[str, float | None], list[str]]:
    """Valor de mercado de cada posição, com None e aviso para a que não tem cotação."""
    valores: dict[str, float | None] = {}
    avisos: list[str] = []
    for posicao in posicoes:
        cotacao = cotacoes.get(posicao.ticker)
        if cotacao is None:
            valores[posicao.ticker] = None
            avisos.append(f"{posicao.ticker}: sem cotação, fora do cálculo dos pesos")
        else:
            valores[posicao.ticker] = posicao.quantidade * cotacao
    return valores, avisos


def _comparar(peso_pct: float, limite_pct: float | None) -> tuple[float | None, bool | None]:
    if limite_pct is None:
        return None, None
    return limite_pct - peso_pct, peso_pct > limite_pct


def peso_por_ativo(
    posicoes: list[Posicao], cotacoes: dict[str, float | None], limite_ativo_pct: float | None
) -> ResultadoAtivos:
    valores, avisos = _valores(posicoes, cotacoes)
    total = sum(v for v in valores.values() if v is not None)
    if limite_ativo_pct is None:
        avisos.append("limite por ativo não declarado: os pesos saem sem comparação")
    if total <= 0:
        avisos.append("nenhuma posição com cotação: não há peso a calcular")
    itens = []
    for posicao in posicoes:
        valor = valores[posicao.ticker]
        if valor is None or total <= 0:
            itens.append(PesoAtivo(posicao.ticker, valor, None, None, None))
            continue
        peso = valor / total * 100
        folga, acima = _comparar(peso, limite_ativo_pct)
        itens.append(PesoAtivo(posicao.ticker, valor, peso, folga, acima))
    return ResultadoAtivos(itens, total, avisos)


def peso_por_setor(
    posicoes: list[Posicao],
    cotacoes: dict[str, float | None],
    setores: dict[str, str | None],
    limite_setor_pct: float | None,
) -> ResultadoSetores:
    valores, avisos = _valores(posicoes, cotacoes)
    total = sum(v for v in valores.values() if v is not None)
    if limite_setor_pct is None:
        avisos.append("limite por setor não declarado: os pesos saem sem comparação")
    if total <= 0:
        avisos.append("nenhuma posição com cotação: não há peso a calcular")
        return ResultadoSetores([], total, avisos)
    por_setor: dict[str, list[str]] = {}
    for posicao in posicoes:
        if valores[posicao.ticker] is None:
            continue
        setor = setores.get(posicao.ticker) or SEM_SETOR
        if setor == SEM_SETOR:
            avisos.append(f"{posicao.ticker}: sem setor informado, fora da comparação com o limite")
        por_setor.setdefault(setor, []).append(posicao.ticker)
    grupos = []
    for setor, tickers in por_setor.items():
        valor = sum(valores[t] for t in tickers)
        peso = valor / total * 100
        folga, acima = (None, None) if setor == SEM_SETOR else _comparar(peso, limite_setor_pct)
        grupos.append(PesoSetor(setor, tickers, valor, peso, folga, acima))
    return ResultadoSetores(grupos, total, avisos)
