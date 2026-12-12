import subprocess


def _ler(raiz, caminho: str) -> str:
    return (raiz / caminho).read_text(encoding="utf-8")


def _secao(texto: str, titulo: str) -> str:
    inicio = texto.index(titulo)
    fim = texto.find("\n## ", inicio + len(titulo))
    return texto[inicio : fim if fim != -1 else len(texto)]


# cobre: 2026-12-11-ajustes-da-revisao CA1
def test_agents_md_descreve_o_codigo_de_hoje(raiz):
    texto = _ler(raiz, "AGENTS.md")
    assert "`get_cdi_history` e `get_fundamental_data`" in texto
    assert "comandos analisar, diagnosticar e conversar" in texto
    assert "serviços carteira e painel" in texto
    assert "decisão final na fase 5" not in texto


# cobre: 2026-12-11-ajustes-da-revisao CA2
def test_lint_cobre_o_painel(raiz):
    for caminho in ("AGENTS.md", "README.md", ".githooks/pre-commit", ".githooks/pre-merge-commit"):
        linhas = [linha for linha in _ler(raiz, caminho).splitlines() if "ruff check" in linha]
        assert linhas, f"{caminho} sem ruff check"
        assert all("dashboard" in linha for linha in linhas), caminho


# cobre: 2026-12-11-ajustes-da-revisao CA3
def test_readme_descreve_o_codigo_de_hoje(raiz):
    texto = _ler(raiz, "README.md")
    assert "O fluxo previsto" not in texto
    como_rodar = _secao(texto, "## Como rodar")
    assert "conversar" in como_rodar
    assert "up -d --build painel" in como_rodar
    vizinhos = _secao(texto, "## Projetos vizinhos")
    assert "get_cdi_history" in vizinhos
    assert "get_fundamental_data" in vizinhos


# cobre: 2026-12-11-ajustes-da-revisao CA4
def test_plano_das_fases_fecha_o_que_estava_aberto(raiz):
    texto = _ler(raiz, "docs/planos/2026-11-16-fases-da-carteira.md")
    assert "get_fundamental_data" in texto
    em_aberto = _secao(texto, "## Em aberto")
    for decisao in (
        "docs/decisoes/2026-12-10-memoria-langgraph-e-langmem.md",
        "docs/decisoes/2026-12-11-sem-tools-de-memoria-no-mcp.md",
        "docs/decisoes/2026-12-09-janela-4-e-timeout-180.md",
    ):
        assert decisao in em_aberto, decisao


# cobre: 2026-12-11-ajustes-da-revisao CA5
def test_decisao_das_tools_de_memoria(raiz):
    caminho = raiz / "docs" / "decisoes" / "2026-12-11-sem-tools-de-memoria-no-mcp.md"
    assert caminho.exists()
    status = [linha for linha in caminho.read_text(encoding="utf-8").splitlines() if linha.startswith("Status:")]
    assert status and status[0].removeprefix("Status: ").startswith("vigente")


# cobre: 2026-12-11-ajustes-da-revisao CA8
def test_nenhum_commit_anterior_ao_pai(raiz):
    saida = subprocess.run(
        ["git", "log", "--format=%H %at %P", "main"], cwd=raiz, capture_output=True, text=True, check=True
    ).stdout
    datas, pais = {}, {}
    for linha in saida.splitlines():
        commit, data, *seus_pais = linha.split()
        datas[commit] = int(data)
        pais[commit] = seus_pais
    fora_de_ordem = [c[:7] for c, ps in pais.items() for p in ps if datas[c] < datas[p]]
    assert fora_de_ordem == []


# cobre: 2026-12-11-ajustes-da-revisao CA6
def test_memoria_sem_o_que_a_revisao_achou(raiz):
    assert "Conferido em 2026-12-09" not in _ler(raiz, "docs/memoria/estado.md")
    vizinhos = _ler(raiz, "docs/memoria/vizinhos.md")
    assert "mesmo commit" not in vizinhos
    assert "último `8ea709c`" not in vizinhos
    perfil = [linha for linha in _ler(raiz, "docs/memoria/glossario.md").splitlines() if linha.startswith("- Perfil:")]
    assert perfil and "horizonte_anos" in perfil[0]


# cobre: 2026-12-11-ajustes-da-revisao CA7
def test_rascunhos_da_revisao_removidos(raiz):
    specs = raiz / "docs" / "specs"
    assert list(specs.glob("2026-12-10-achados-*.md")) == []
    assert not (specs / "2026-12-10-revisao-memorias-e-incongruencias.md").exists()


# cobre: 2026-12-11-ajustes-da-revisao CA9
def test_fatias_dos_vizinhos_registradas(raiz):
    registro = _secao(_ler(raiz, "docs/planos/2026-12-11-ajustes-da-revisao.md"), "## Registro")
    for fatia in ("F2", "F3", "F4", "F5"):
        assert f"{fatia} feita: merge" in registro, fatia


# cobre: 2026-12-11-ajustes-da-revisao CA10
def test_imagens_da_revisao_registradas(raiz):
    registro = _secao(_ler(raiz, "docs/planos/2026-12-11-ajustes-da-revisao.md"), "## Registro")
    assert "Imagens, segunda parte" in registro
    for imagem in (
        "litellm/docs/img/litellm-arquitetura.png",
        "litellm/docs/img/litellm-ui-agents.png",
        "mcp-server-b3-finance/docs/imagens/arquitetura-mcp.png",
        "mcp-server-b3-finance/docs/imagens/litellm-mcp-tools.png",
        "pipeline-inteligencia-financeira-b3-mcp/docs/img/arquitetura.png",
        "docs/imagens/mapa-carteira.png",
    ):
        assert imagem in registro, imagem
