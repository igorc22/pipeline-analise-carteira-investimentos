"""Notebooks do estudo de memória: sem travessão no markdown e sem chave nas saídas."""

import json
import re

# Escritos por código para o próprio teste não conter o que ele proíbe.
TRAVESSAO = chr(0x2014)
MEIA_RISCA = chr(0x2013)
PROIBIDOS_NA_SAIDA = ("sk-", "lsv2_", "LITELLM_API_KEY=", "LITELLM_MASTER_KEY")
# UTF-8 lido como cp1252 (jupyter execute no Windows sem PYTHONUTF8=1): "não" vira "nÃ£o".
ACENTO_CORROMPIDO = re.compile("Ã[ -¿]")


def _juntar(valor) -> str:
    """O nbformat guarda texto como string ou como lista de linhas."""
    if isinstance(valor, list):
        return "".join(valor)
    return str(valor)


def _textos_da_saida(saida: dict) -> list[str]:
    textos = []
    if "text" in saida:
        textos.append(_juntar(saida["text"]))
    for valor in saida.get("data", {}).values():
        textos.append(_juntar(valor))
    if "traceback" in saida:
        textos.append(_juntar(saida["traceback"]))
    return textos


def problemas_no_notebook(notebook: dict) -> list[str]:
    """Lista de problemas de um notebook já lido como dicionário. Vazia quando está limpo."""
    problemas = []
    for indice, celula in enumerate(notebook.get("cells", [])):
        if ACENTO_CORROMPIDO.search(_juntar(celula.get("source", ""))):
            problemas.append(f"célula {indice}: acento corrompido na fonte")
        if celula.get("cell_type") == "markdown":
            fonte = _juntar(celula.get("source", ""))
            if TRAVESSAO in fonte:
                problemas.append(f"célula {indice}: travessão no markdown")
            if MEIA_RISCA in fonte:
                problemas.append(f"célula {indice}: meia-risca no markdown")
        for saida in celula.get("outputs", []):
            for texto in _textos_da_saida(saida):
                for proibido in PROIBIDOS_NA_SAIDA:
                    if proibido in texto:
                        problemas.append(f"célula {indice}: saída com o marcador {proibido!r}")
    return problemas


def test_notebooks_do_estudo_sem_travessao_e_sem_chave(raiz):
    problemas = []
    for caminho in sorted((raiz / "estudos").glob("**/*.ipynb")):
        notebook = json.loads(caminho.read_text(encoding="utf-8"))
        for problema in problemas_no_notebook(notebook):
            problemas.append(f"{caminho.relative_to(raiz)}: {problema}")
    assert problemas == []


def test_checagem_pega_chave_falsa_na_saida():
    notebook = {
        "cells": [
            {
                "cell_type": "code",
                "source": ["print('x')"],
                "outputs": [{"output_type": "stream", "name": "stdout", "text": ["chave sk-falsa-123\n"]}],
            }
        ]
    }
    problemas = problemas_no_notebook(notebook)
    assert len(problemas) == 1
    assert "sk-" in problemas[0]


def test_checagem_pega_acento_corrompido():
    notebook = {"cells": [{"cell_type": "markdown", "source": ["nÃ£o roda"]}]}
    assert problemas_no_notebook(notebook) == ["célula 0: acento corrompido na fonte"]
