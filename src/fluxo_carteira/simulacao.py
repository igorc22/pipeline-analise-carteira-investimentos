"""Recálculo da carteira sem alguns ativos, a partir do último diagnóstico gravado. Função pura, sem rede.

Os números saem do registro e dos limites do perfil; nada é pedido ao MCP nem ao LLM.
"""

from dataclasses import dataclass

from fluxo_carteira.comparacao import Violacao, restricoes_violadas
from fluxo_carteira.memoria import RegistroDiagnostico
from fluxo_carteira.modelos import PerfilInvestidor

SEM_SETOR = "Sem setor"


@dataclass(frozen=True)
class Simulacao:
    """Pesos em percentual, na ordem do registro. Concentração sem ativo sobrando é `None`."""

    removidos: list[str]
    ignorados: list[str]
    pesos_ativos: dict[str, float]
    pesos_setores: dict[str, float]
    acima_limite_ativos: list[str]
    acima_limite_setores: list[str]
    herfindahl: float | None
    posicoes_efetivas: float | None
    violacoes: list[Violacao]
    limite_ativo_pct: float | None = None
    limite_setor_pct: float | None = None


def simular_sem(registro: RegistroDiagnostico, perfil: PerfilInvestidor, tickers: list[str]) -> Simulacao:
    """Tira `tickers` da carteira do registro, renormaliza o que sobra para 100 e recalcula setores, limites e restrições.

    Ticker pedido que não está no registro vai para `ignorados`, e a conta segue sem ele.
    """
    pedidos = list(dict.fromkeys(tickers))
    removidos = [t for t in pedidos if t in registro.pesos_ativos]
    ignorados = [t for t in pedidos if t not in registro.pesos_ativos]

    restantes = {t: p for t, p in registro.pesos_ativos.items() if t not in removidos}
    total = sum(restantes.values())
    pesos = {t: p * 100 / total for t, p in restantes.items()} if restantes and total > 0 else {}

    por_setor: dict[str, float] = {}
    # Registro gravado antes de guardar o setor de cada ativo: sem setor nenhum, os setores ficam sem dado.
    for ticker, peso in (pesos.items() if registro.setor_por_ativo else ()):
        setor = registro.setor_por_ativo.get(ticker, SEM_SETOR)
        por_setor[setor] = por_setor.get(setor, 0.0) + peso

    herfindahl = sum((p / 100) ** 2 for p in pesos.values()) if pesos else None
    posicoes_efetivas = 1 / herfindahl if herfindahl is not None else None

    limite_ativo = perfil.limite_ativo_pct
    limite_setor = perfil.limite_setor_pct
    return Simulacao(
        removidos=removidos,
        ignorados=ignorados,
        pesos_ativos=pesos,
        pesos_setores=por_setor,
        acima_limite_ativos=[t for t, p in pesos.items() if limite_ativo is not None and p > limite_ativo],
        acima_limite_setores=[
            s for s, p in por_setor.items() if limite_setor is not None and s != SEM_SETOR and p > limite_setor
        ],
        herfindahl=herfindahl,
        posicoes_efetivas=posicoes_efetivas,
        limite_ativo_pct=limite_ativo,
        limite_setor_pct=limite_setor,
        violacoes=restricoes_violadas([t for t in registro.pesos_ativos if t in pesos], perfil.restricoes),
    )
