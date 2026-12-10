"""Dados dos testes da carteira. As cotações são inventadas; os setores são os reais do MCP B3."""

import json
from pathlib import Path

COTACOES = {
    "ITUB4": 35.00, "VALE3": 65.00, "PETR4": 38.00, "WEGE3": 40.00, "ABEV3": 13.00,
    "EGIE3": 36.00, "SBSP3": 130.00, "RADL3": 21.00, "VIVT3": 42.00, "SUZB3": 50.00,
    "B3SA3": 11.00, "TOTS3": 30.00,
}  # fmt: skip

# Setor de cada papel, como o MCP B3 devolveu em 2026-12-08 (scripts/gravar_setores.py).
SETORES = {
    ticker: campos["setor"]
    for ticker, campos in json.loads((Path(__file__).parent / "fixtures" / "setores_exemplo.json").read_text(encoding="utf-8"))["setores"].items()
}

SETOR_CONCENTRADO = "Serviços Financeiros"


def cotacoes_concentradas() -> dict[str, float]:
    """Serviços Financeiros valendo 2,5 vezes mais: estoura o limite por ativo e o por setor."""
    return {t: (c * 2.5 if SETORES[t] == SETOR_CONCENTRADO else c) for t, c in COTACOES.items()}
