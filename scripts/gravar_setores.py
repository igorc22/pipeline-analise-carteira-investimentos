"""Grava tests/fixtures/setores_exemplo.json com o setor e o subsetor dos ativos de carteiras/exemplo.yaml.

Chama `get_company_profile` do MCP B3 pelo gateway, sem gastar chamada de LLM. Precisa de
LITELLM_API_KEY, do ambiente ou do .env. Se algum ativo vier sem setor, não grava nada.

Uso: uv run python scripts/gravar_setores.py
"""

import asyncio
import json
import os
import sys
from datetime import date
from pathlib import Path

from fluxo_carteira.leitor import ler_carteira
from fluxo_carteira.mcp_b3 import cliente_do_ambiente
from fluxo_carteira.setores import buscar_setores, fixture_de

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "tests" / "fixtures" / "setores_exemplo.json"


def carregar_env(arquivo: Path) -> None:
    """Põe no ambiente as variáveis do .env que ainda não estão lá."""
    if not arquivo.exists():
        return
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        chave, _, valor = linha.partition("=")
        if chave and not chave.startswith("#") and valor:
            os.environ.setdefault(chave.strip(), valor.strip())


async def main() -> int:
    carregar_env(RAIZ / ".env")
    tickers = [p.ticker for p in ler_carteira(RAIZ / "carteiras" / "exemplo.yaml").posicoes]
    async with cliente_do_ambiente().sessao() as sessao:
        setores = await buscar_setores(sessao, tickers)
    for achado in setores.values():
        for aviso in achado.avisos:
            print(aviso, file=sys.stderr)
    try:
        fixture = fixture_de(setores, date.today().isoformat())
    except ValueError as erro:
        print(f"nada gravado: {erro}", file=sys.stderr)
        return 1
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(json.dumps(fixture, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"gravado em {DESTINO.relative_to(RAIZ)}: {len(tickers)} ativos")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
