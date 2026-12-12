"""Comparações entre o diagnóstico de agora e o anterior, e entre a carteira e as restrições declaradas. Funções puras."""

from dataclasses import dataclass

from fluxo_carteira.modelos import Restricao


@dataclass(frozen=True)
class Diferenca:
    """Peso em percentual antes e agora. Quando falta um dos lados, a diferença é `None`."""

    nome: str
    antes_pct: float | None
    agora_pct: float | None
    diferenca_pp: float | None


@dataclass(frozen=True)
class Violacao:
    restricao: str
    tickers: list[str]


def diferenca_de_pesos(antes: dict[str, float], agora: dict[str, float]) -> list[Diferenca]:
    """Une os nomes dos dois diagnósticos, ordenados pelo nome, e calcula agora menos antes."""
    diferencas = []
    for nome in sorted(set(antes) | set(agora)):
        peso_antes = antes.get(nome)
        peso_agora = agora.get(nome)
        delta = None if peso_antes is None or peso_agora is None else peso_agora - peso_antes
        diferencas.append(Diferenca(nome, peso_antes, peso_agora, delta))
    return diferencas


def restricoes_violadas(tickers_da_carteira: list[str], restricoes: list[Restricao]) -> list[Violacao]:
    """Uma `Violacao` por restrição, na ordem declarada, com os tickers da carteira que ela exclui.

    Os tickers saem na ordem da carteira, não na da restrição, para o relatório bater com a tabela de posições.
    """
    excluidos = []
    for restricao in restricoes:
        presentes = set(restricao.tickers)
        excluidos.append(Violacao(restricao.nome, [t for t in tickers_da_carteira if t in presentes]))
    return excluidos
