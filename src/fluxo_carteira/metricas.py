"""Métricas da carteira inteira em funções puras, sem rede: entram como argumento o resultado de pesos."""

from dataclasses import dataclass

from fluxo_carteira.pesos import ResultadoAtivos


@dataclass(frozen=True)
class Concentracao:
    herfindahl: float | None
    posicoes_efetivas: float | None
    cinco_maiores_pct: float | None


def concentracao(ativos: ResultadoAtivos) -> Concentracao:
    """Índice de Herfindahl, posições efetivas e peso das cinco maiores posições, todos com None sem peso."""
    pesos = sorted((i.peso_pct for i in ativos.itens if i.peso_pct is not None), reverse=True)
    if not pesos:
        return Concentracao(None, None, None)
    herfindahl = sum((p / 100) ** 2 for p in pesos)
    return Concentracao(herfindahl, 1 / herfindahl, sum(pesos[:5]))
