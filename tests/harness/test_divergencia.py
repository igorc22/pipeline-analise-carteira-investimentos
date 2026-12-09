# cobre: 2026-12-07-harness-de-desenvolvimento CA2
def test_claude_gerado_bate_com_a_fonte(raiz, gerar_harness):
    esperado = gerar_harness.gerar(raiz)
    assert esperado, "nenhuma skill ou agente em .agents/"
    for relativo, conteudo in esperado.items():
        arquivo = raiz / relativo
        assert arquivo.exists(), f"{relativo} não foi gerado: rode scripts/gerar_harness.py"
        atual = arquivo.read_text(encoding="utf-8").replace("\r\n", "\n")
        assert atual == conteudo, f"{relativo} divergiu de .agents/: rode scripts/gerar_harness.py"


def test_nao_sobra_arquivo_gerado_sem_fonte(raiz, gerar_harness):
    assert gerar_harness.sobrando(raiz) == []


def test_agente_restrito_no_claude_tem_ferramentas(raiz, gerar_harness):
    gerados = gerar_harness.gerar(raiz)
    for relativo, conteudo in gerados.items():
        if relativo.parts[:2] == (".claude", "agents"):
            assert "\ntools: " in conteudo, f"{relativo} sem restrição de ferramentas"


def test_so_o_implementador_pode_editar_arquivos(raiz, gerar_harness):
    # Revisor e curador só leem e propõem. Quem escreve é o implementador, e só ele.
    for relativo, conteudo in gerar_harness.gerar(raiz).items():
        if relativo.parts[:2] != (".claude", "agents"):
            continue
        ferramentas = next(l for l in conteudo.split("\n") if l.startswith("tools: "))
        pode_editar = "Edit" in ferramentas or "Write" in ferramentas
        assert pode_editar == (relativo.stem == "implementador"), relativo


def test_implementador_roda_em_modelo_mais_barato(raiz, gerar_harness):
    conteudo = gerar_harness.gerar(raiz)[gerar_harness.Path(".claude/agents/implementador.md")]
    assert "\nmodel: haiku\n" in conteudo
