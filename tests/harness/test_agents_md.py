# cobre: 2026-12-07-harness-de-desenvolvimento CA1, CA13


def test_claude_md_importa_o_agents_md(raiz):
    assert (raiz / "CLAUDE.md").read_text(encoding="utf-8").strip() == "@AGENTS.md"


def test_agents_md_traz_a_forma_de_trabalhar_e_a_precedencia(raiz):
    texto = (raiz / "AGENTS.md").read_text(encoding="utf-8")
    assert "## Como trabalhar com o Igor" in texto
    assert "## Precedência entre documentos" in texto
    assert "entregue o plano e pare" in texto
