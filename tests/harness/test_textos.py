# cobre: 2026-12-07-harness-de-desenvolvimento CA4
import re
import subprocess

from conftest import arquivos_de_texto

# Escritos por código para o próprio teste não conter o que ele proíbe.
TRAVESSAO = chr(0x2014)
MEIA_RISCA = chr(0x2013)
CERTO_E_ERRADO = (chr(0x2713), chr(0x2717))
DOCUMENTO_DA_RAIZ = "ARQUITETURA" + ".md"
PLUGIN = "super" + "powers"


def test_sem_travessao_nem_meia_risca(raiz):
    for arquivo in arquivos_de_texto(raiz):
        texto = arquivo.read_text(encoding="utf-8")
        assert TRAVESSAO not in texto, f"travessão em {arquivo.relative_to(raiz)}"
        assert MEIA_RISCA not in texto, f"meia-risca em {arquivo.relative_to(raiz)}"


def test_sem_simbolos_de_certo_e_errado(raiz):
    for arquivo in arquivos_de_texto(raiz):
        texto = arquivo.read_text(encoding="utf-8")
        for simbolo in CERTO_E_ERRADO:
            assert simbolo not in texto, f"{simbolo} em {arquivo.relative_to(raiz)}"


def test_nenhum_arquivo_cita_o_documento_da_raiz(raiz):
    pastas = ["src", "tests", "scripts", "docs", ".agents", ".claude", ".githooks"]
    candidatos = [raiz / "AGENTS.md", raiz / "CLAUDE.md", raiz / "pyproject.toml"]
    for pasta in pastas:
        candidatos += [p for p in (raiz / pasta).rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    for arquivo in candidatos:
        try:
            texto = arquivo.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        assert DOCUMENTO_DA_RAIZ not in texto, f"citação em {arquivo.relative_to(raiz)}"


def test_docs_e_agents_nao_citam_o_plugin(raiz):
    for arquivo in arquivos_de_texto(raiz):
        if arquivo.name == "CLAUDE.md":
            continue
        texto = arquivo.read_text(encoding="utf-8").lower()
        assert PLUGIN not in texto, f"{arquivo.relative_to(raiz)} cita o plugin"


def test_carteira_real_fica_fora_do_git(raiz):
    def ignorado(caminho: str) -> bool:
        resultado = subprocess.run(
            ["git", "check-ignore", "-q", caminho], cwd=raiz, capture_output=True, check=False
        )
        assert resultado.returncode in (0, 1), resultado.stderr
        return resultado.returncode == 0

    assert ignorado("carteiras/minha.yaml")
    assert not ignorado("carteiras/exemplo.yaml")


def test_harness_nao_esta_no_gitignore(raiz):
    for caminho in ("AGENTS.md", "CLAUDE.md", ".gitignore", ".agents/skills/x/SKILL.md", ".claude/agents/x.md"):
        resultado = subprocess.run(
            ["git", "check-ignore", "-q", caminho], cwd=raiz, capture_output=True, check=False
        )
        assert resultado.returncode == 1, f"{caminho} está ignorado pelo git"
    assert re.search(r"settings\.local\.json", (raiz / ".gitignore").read_text(encoding="utf-8"))
