"""Evidência do estudo de memória: os notebooks rodam à mão, e este teste confere o que ficou registrado."""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
RESULTADOS = RAIZ / "estudos" / "memoria" / "resultados.md"
CANDIDATOS = ("Checkpointer", "Store", "LangMem", "Mem0", "Letta")


def _texto() -> str:
    return RESULTADOS.read_text(encoding="utf-8")


# cobre: 2026-12-08-estudo-de-memoria CA1
def test_um_notebook_por_candidato():
    for numero, nome in enumerate(("checkpointer", "store", "langmem", "mem0", "letta"), start=1):
        assert (RAIZ / "estudos" / "memoria" / f"0{numero}_{nome}.ipynb").exists()


# cobre: 2026-12-08-estudo-de-memoria CA2
# cobre: 2026-12-08-estudo-de-memoria CA5
def test_tabela_das_quatro_perguntas_por_candidato():
    texto = _texto()
    assert "## As quatro perguntas" in texto
    for candidato in CANDIDATOS:
        assert re.search(rf"^\| {candidato}", texto, re.MULTILINE), candidato


# cobre: 2026-12-08-estudo-de-memoria CA3
def test_envenenamento_registrado():
    assert "- Envenenamento:" in _texto()


# cobre: 2026-12-08-estudo-de-memoria CA6
def test_conta_do_pgvector():
    texto = _texto()
    assert "3072" in texto and "2.000" in texto and "halfvec" in texto


# cobre: 2026-12-08-estudo-de-memoria CA7
def test_usos_por_candidato():
    texto = _texto()
    assert "## Usos A a E" in texto
    tabela = texto.split("## Usos A a E")[1].split("##")[0]
    for candidato in CANDIDATOS:
        assert re.search(rf"^\| {candidato}", tabela, re.MULTILINE), candidato


# cobre: 2026-12-08-estudo-de-memoria CA8
def test_decisao_registrada():
    assert (RAIZ / "docs" / "decisoes" / "2026-12-10-memoria-langgraph-e-langmem.md").exists()


# cobre: 2026-12-08-estudo-de-memoria CA9
def test_dados_do_estudo_fora_do_git():
    ignorados = (RAIZ / ".gitignore").read_text(encoding="utf-8")
    assert ".env" in ignorados and "estudos/**/dados/" in ignorados


# cobre: 2026-12-08-estudo-de-memoria CA10
def test_gasto_total_dentro_do_limite():
    linha = next(linha for linha in _texto().splitlines() if linha.startswith("| Total"))
    total = float(linha.split("|")[-2].strip().replace(",", "."))
    assert total <= 2.00


# cobre: 2026-12-08-estudo-de-memoria CA11
def test_contagem_do_guardrail():
    assert "- Guardrail por prompt" in _texto()
