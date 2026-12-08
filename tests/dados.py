"""Dados fictícios dos testes da carteira. As cotações e os setores são inventados."""

COTACOES = {
    "ITUB4": 35.00, "VALE3": 65.00, "PETR4": 38.00, "WEGE3": 40.00, "ABEV3": 13.00,
    "EGIE3": 36.00, "SBSP3": 130.00, "RADL3": 21.00, "VIVT3": 42.00, "SUZB3": 50.00,
    "B3SA3": 11.00, "TOTS3": 30.00,
}  # fmt: skip

# O que se espera de cada papel, e não o que o MCP devolve (ver a decisão do peso por setor).
SETORES = {
    "ITUB4": "Financeiro", "B3SA3": "Financeiro",
    "EGIE3": "Utilidade Pública", "SBSP3": "Utilidade Pública",
    "VALE3": "Mineração", "PETR4": "Petróleo", "WEGE3": "Bens de Capital",
    "ABEV3": "Bebidas", "RADL3": "Varejo Farmacêutico", "VIVT3": "Telecomunicações",
    "SUZB3": "Papel e Celulose", "TOTS3": "Tecnologia",
}  # fmt: skip


def cotacoes_concentradas() -> dict[str, float]:
    """Financeiro valendo 2,5 vezes mais: estoura o limite por ativo e o por setor."""
    return {t: (c * 2.5 if SETORES[t] == "Financeiro" else c) for t, c in COTACOES.items()}
