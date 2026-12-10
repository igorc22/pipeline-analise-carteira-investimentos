"""Conferência do ambiente: o gateway LiteLLM responde no endereço configurado?

Uso: `uv run python -m fluxo_carteira` ou `docker compose run --rm carteira`.
Enquanto o grafo não existe, é o que o container roda, e serve para provar que ele alcança o gateway.
"""
import os
import sys
import urllib.error
import urllib.request

URL_PADRAO = "http://localhost:4000"
TEMPO_LIMITE_S = 5


def gateway_responde(url_base: str) -> tuple[bool, str]:
    """Consulta /health/liveliness do gateway. Devolve se respondeu e o detalhe para mostrar."""
    endereco = f"{url_base.rstrip('/')}/health/liveliness"
    try:
        with urllib.request.urlopen(endereco, timeout=TEMPO_LIMITE_S) as resposta:
            return resposta.status == 200, f"HTTP {resposta.status}"
    except (urllib.error.URLError, OSError) as erro:
        # Só o tipo: a mensagem de erro de rede pode trazer a URL inteira com credencial
        return False, type(erro).__name__


def main() -> int:
    url_base = os.getenv("LITELLM_BASE_URL", URL_PADRAO)
    respondeu, detalhe = gateway_responde(url_base)
    print(f"gateway LiteLLM em {url_base}: {'ok' if respondeu else 'sem resposta'} ({detalhe})")
    return 0 if respondeu else 1


if __name__ == "__main__":
    if len(sys.argv) > 1:
        from fluxo_carteira.cli import despachar

        sys.exit(despachar(sys.argv[1:]))
    sys.exit(main())
