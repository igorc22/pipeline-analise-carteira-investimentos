"""Evidência da execução real da carteira (critério 9), que roda à mão porque gasta LLM.

O teste não roda nada pelo gateway: ele confere que o container enxerga as carteiras e que a execução
real ficou registrada no plano das fases, com a sessão que agrupa o custo no gateway.
"""

from pathlib import Path

RAIZ = Path(__file__).parent.parent


# cobre: 2026-11-16-carteira-diagnostico CA9
def test_execucao_real_registrada_e_carteiras_montadas_no_container():
    compose = (RAIZ / "docker-compose.yml").read_text(encoding="utf-8")
    assert "./carteiras:/app/carteiras:ro" in compose
    fases = (RAIZ / "docs" / "planos" / "2026-11-16-fases-da-carteira.md").read_text(encoding="utf-8")
    assert "sessão `carteira-exemplo-7636f1dd`" in fases
