# cobre: 2026-12-07-harness-de-desenvolvimento CA11
import json


def test_registrar_acrescenta_uma_linha_por_barramento(barramentos, tmp_path):
    arquivo = tmp_path / ".harness" / "barramentos.jsonl"
    barramentos.registrar("pre-commit", "ruff", arquivo)
    barramentos.registrar("commit-msg", "formato", arquivo)
    linhas = arquivo.read_text(encoding="utf-8").splitlines()
    assert len(linhas) == 2
    primeiro = json.loads(linhas[0])
    assert primeiro["hook"] == "pre-commit"
    assert primeiro["regra"] == "ruff"
    assert primeiro["quando"].endswith("+00:00")


def test_resumo_conta_por_hook_e_regra(barramentos, tmp_path):
    arquivo = tmp_path / "b.jsonl"
    for hook, regra in [("pre-commit", "ruff"), ("pre-commit", "ruff"), ("commit-msg", "corpo")]:
        barramentos.registrar(hook, regra, arquivo)
    contagem = barramentos.resumir(arquivo)
    assert contagem[("pre-commit", "ruff")] == 2
    assert contagem[("commit-msg", "corpo")] == 1


def test_resumo_sem_registro_e_vazio(barramentos, tmp_path):
    assert not barramentos.resumir(tmp_path / "nao-existe.jsonl")


def test_validador_de_commit_nomeia_a_regra_violada(validar_commit):
    assert validar_commit.regras_violadas("ajusta o leitor\n") == ["formato"]
    assert validar_commit.regras_violadas("feat: a\n\ncorpo") == ["corpo"]
    assert validar_commit.regras_violadas("feat: a\n\nCo-Authored-By: x") == ["coautoria", "corpo"]
    assert validar_commit.regras_violadas("feat: leitor de carteiras") == []
