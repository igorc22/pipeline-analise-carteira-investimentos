# cobre: 2026-12-07-harness-de-desenvolvimento CA10
import re


def test_metodo_de_eficiencia_esta_documentado(raiz):
    texto = (raiz / "docs" / "registro" / "eficiencia.md").read_text(encoding="utf-8")
    assert "## Tarefas fixas" in texto
    tarefas = re.findall(r"^\d+\. ", texto.split("## Tarefas fixas")[1].split("## Resultados")[0], re.MULTILINE)
    assert len(tarefas) >= 3
    assert "No mínimo 3 execuções" in texto
    assert "dispersão" in texto
