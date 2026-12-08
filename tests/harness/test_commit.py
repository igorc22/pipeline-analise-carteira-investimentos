# cobre: 2026-12-07-harness-de-desenvolvimento CA3
import pytest


@pytest.mark.parametrize(
    "mensagem",
    [
        "feat: leitor de carteiras em YAML\n",
        "fix: peso por setor ignora ativo sem cotação",
        "docs: spec do diagnóstico de carteira\n\n",
        "merge: feat/leitor\n# comentário do git",
    ],
)
def test_mensagem_valida_passa(validar_commit, mensagem):
    assert validar_commit.validar(mensagem) == []


@pytest.mark.parametrize(
    "mensagem",
    [
        "",
        "ajusta o leitor",
        "Feat: maiúscula no tipo",
        "feat:sem espaço",
        "feat: uma linha\n\ncorpo explicando",
        "feat: uma linha\nsegunda linha",
        "feat: leitor\n\nCo-Authored-By: alguém <a@b.c>",
        "feat: leitor\n\nGenerated with uma ferramenta",
    ],
)
def test_mensagem_invalida_e_recusada(validar_commit, mensagem):
    assert validar_commit.validar(mensagem)
