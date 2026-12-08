# cobre: 2026-12-07-harness-de-desenvolvimento CA3, CA8, CA11
import pytest

HOOKS = ("commit-msg", "pre-commit", "pre-merge-commit")


def _ler(raiz, nome: str) -> str:
    return (raiz / ".githooks" / nome).read_text(encoding="utf-8")


@pytest.mark.parametrize("nome", HOOKS)
def test_hook_existe_e_e_script_de_shell(raiz, nome):
    assert _ler(raiz, nome).startswith("#!/bin/sh\n")


def test_commit_msg_chama_o_validador(raiz):
    assert "scripts/validar_commit.py" in _ler(raiz, "commit-msg")


def test_pre_merge_roda_lint_e_a_suite_completa(raiz):
    texto = _ler(raiz, "pre-merge-commit")
    assert "ruff check" in texto
    assert "pytest -q" in texto
    assert "not lento" not in texto


def test_pre_commit_pula_os_testes_lentos(raiz):
    assert 'pytest -q -m "not lento"' in _ler(raiz, "pre-commit")


@pytest.mark.parametrize("nome", ["pre-commit", "pre-merge-commit"])
def test_hook_registra_o_barramento(raiz, nome):
    assert "scripts/barramentos.py registrar" in _ler(raiz, nome)


def test_portao_de_merge_nao_roda_eval_com_llm(raiz):
    codigo = [
        linha for linha in _ler(raiz, "pre-merge-commit").splitlines() if not linha.lstrip().startswith(("#", "echo"))
    ]
    assert not any("eval" in linha for linha in codigo)
