# cobre: 2026-12-07-harness-de-desenvolvimento CA5, CA7
import re

from conftest import arquivos_de_texto

# Só confere caminhos que apontam para dentro deste repositório. Arquivos de outros
# projetos citados nos textos (shared/llm.py, por exemplo) ficam de fora de propósito.
RAIZES = ("docs/", ".agents/", ".claude/", "src/", "tests/", "scripts/", ".githooks/")
NAO_CONFERIR = {".claude/settings.local.json"}
TRECHO = re.compile(r"`([^`\s]+)`")


def caminhos_citados(texto: str) -> list[str]:
    achados = []
    for trecho in TRECHO.findall(texto):
        trecho = trecho.rstrip(".,:;")
        if not trecho.startswith(RAIZES) or trecho in NAO_CONFERIR:
            continue
        if any(marca in trecho for marca in ("*", "<", ">", "...", "AAAA")):
            continue
        achados.append(trecho)
    return achados


def test_caminhos_citados_existem(raiz):
    for arquivo in arquivos_de_texto(raiz):
        for caminho in caminhos_citados(arquivo.read_text(encoding="utf-8")):
            assert (raiz / caminho).exists(), f"{arquivo.relative_to(raiz)} cita {caminho}, que não existe"


def test_filtro_ignora_o_que_nao_e_deste_repositorio():
    texto = "veja `shared/llm.py`, `docs/*.md`, `src/<pacote>/x.py` e `.env`"
    assert caminhos_citados(texto) == []


def test_filtro_pega_caminho_daqui():
    assert caminhos_citados("em `docs/specs/x.md`, e `tests/harness/`.") == [
        "docs/specs/x.md",
        "tests/harness/",
    ]


def test_todo_arquivo_de_memoria_esta_no_indice(raiz):
    pasta = raiz / "docs" / "memoria"
    indice = pasta / "INDEX.md"
    assert indice.exists(), "docs/memoria/INDEX.md não existe"
    texto = indice.read_text(encoding="utf-8")
    for arquivo in pasta.glob("*.md"):
        if arquivo.name != "INDEX.md":
            assert arquivo.name in texto, f"{arquivo.name} fora do INDEX.md"
