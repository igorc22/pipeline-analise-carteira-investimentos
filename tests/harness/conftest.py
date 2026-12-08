import importlib.util
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]


def _carregar_script(nome: str):
    caminho = RAIZ / "scripts" / f"{nome}.py"
    especificacao = importlib.util.spec_from_file_location(nome, caminho)
    modulo = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(modulo)
    return modulo


@pytest.fixture(scope="session")
def raiz() -> Path:
    return RAIZ


@pytest.fixture(scope="session")
def gerar_harness():
    return _carregar_script("gerar_harness")


@pytest.fixture(scope="session")
def barramentos():
    return _carregar_script("barramentos")


@pytest.fixture(scope="session")
def validar_commit():
    return _carregar_script("validar_commit")


def arquivos_de_texto(raiz: Path) -> list[Path]:
    """Arquivos de prosa que o harness vigia: AGENTS.md, CLAUDE.md, README.md, docs/ e .agents/."""
    fixos = [raiz / "AGENTS.md", raiz / "CLAUDE.md", raiz / "README.md"]
    return [p for p in fixos if p.exists()] + sorted(
        [*(raiz / "docs").rglob("*.md"), *(raiz / ".agents").rglob("*.md")]
    )
