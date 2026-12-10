"""Confere que o pacote só conhece o endereço do gateway.

É um indício: a varredura lê URL escrita no código-fonte. Uma URL montada em tempo de execução não aparece aqui.
"""

import re
from pathlib import Path

PASTA_PACOTE = Path(__file__).parent.parent / "src" / "fluxo_carteira"


def _urls_literais(pasta: Path) -> set[str]:
    """Devolve as URLs http(s) escritas nos arquivos .py da pasta."""
    urls: set[str] = set()
    for arquivo in pasta.glob("*.py"):
        texto = arquivo.read_text(encoding="utf-8")
        urls.update(re.findall(r"https?://[^\s\"'/]+", texto))
    return urls


# cobre: 2026-11-16-carteira-diagnostico CA8
def test_toda_url_literal_do_pacote_e_o_gateway():
    assert _urls_literais(PASTA_PACOTE) == {"http://localhost:4000"}


def test_varredura_pega_url_de_provedor_direto(tmp_path: Path):
    (tmp_path / "vazamento.py").write_text(
        'URL = "https://api.openai.com/v1"\n', encoding="utf-8"
    )
    assert _urls_literais(tmp_path) == {"https://api.openai.com"}
