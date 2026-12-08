# cobre: 2026-12-07-harness-de-desenvolvimento CA6
import re

import pytest

STATUS_VALIDOS = ("rascunho", "aprovada", "implementada", "substituída", "em andamento", "vigente")


def _cabecalho(arquivo) -> list[str]:
    linhas = arquivo.read_text(encoding="utf-8").split("\n")
    return linhas[:10]


def _documentos(raiz, pasta):
    return sorted((raiz / "docs" / pasta).glob("*.md"))


@pytest.mark.parametrize("pasta", ["specs", "planos", "decisoes"])
def test_cabecalho_tem_status_e_data(raiz, pasta):
    documentos = _documentos(raiz, pasta)
    assert documentos, f"docs/{pasta}/ está vazia"
    for documento in documentos:
        cabecalho = _cabecalho(documento)
        status = [linha for linha in cabecalho if linha.startswith("Status: ")]
        assert status, f"{documento.name} sem linha Status"
        assert status[0].removeprefix("Status: ").startswith(STATUS_VALIDOS), documento.name
        assert any(re.match(r"Data: \d{4}-\d{2}-\d{2}", linha) for linha in cabecalho), documento.name


def test_plano_aponta_para_spec_existente(raiz):
    for plano in _documentos(raiz, "planos"):
        origem = [linha for linha in _cabecalho(plano) if linha.startswith("Spec de origem: ")]
        assert origem, f"{plano.name} sem linha Spec de origem"
        caminho = re.search(r"`(docs/specs/[^`]+)`", origem[0])
        assert caminho, f"{plano.name} não cita o arquivo da spec"
        assert (raiz / caminho.group(1)).exists(), f"{plano.name} cita spec que não existe"
