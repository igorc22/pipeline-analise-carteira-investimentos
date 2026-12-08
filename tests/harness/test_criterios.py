# cobre: 2026-12-07-harness-de-desenvolvimento CA12
import re

CITACAO = re.compile(r"#\s*cobre:\s*(\S+)\s+(CA\d+(?:\s*,\s*CA\d+)*)")


def criterios_da_spec(texto: str) -> dict[int, str]:
    """Critérios numerados da seção de aceite, com o texto de cada um."""
    inicio = texto.index("## Critérios de aceite")
    fim = texto.find("\n## ", inicio + 5)
    secao = texto[inicio : fim if fim != -1 else len(texto)]
    return {int(n): resto for n, resto in re.findall(r"^(\d+)\. (.+)$", secao, re.MULTILINE)}


def criterios_citados(raiz) -> dict[str, set[int]]:
    """Mapa spec -> números de critério citados em comentários dos testes."""
    citados: dict[str, set[int]] = {}
    for arquivo in (raiz / "tests").rglob("*.py"):
        for spec, lista in CITACAO.findall(arquivo.read_text(encoding="utf-8")):
            numeros = {int(n) for n in re.findall(r"CA(\d+)", lista)}
            citados.setdefault(spec, set()).update(numeros)
    return citados


def _status(texto: str) -> str:
    return re.search(r"^Status: (.+)$", texto, re.MULTILINE).group(1)


def _faltando(raiz, arquivo) -> list[int]:
    criterios = criterios_da_spec(arquivo.read_text(encoding="utf-8"))
    citados = criterios_citados(raiz).get(arquivo.stem, set())
    return [n for n, texto in criterios.items() if not texto.startswith("Pendente") and n not in citados]


def test_spec_fora_do_rascunho_tem_todos_os_criterios_citados(raiz):
    for arquivo in sorted((raiz / "docs" / "specs").glob("*.md")):
        if _status(arquivo.read_text(encoding="utf-8")).startswith("rascunho"):
            continue
        assert _faltando(raiz, arquivo) == [], f"{arquivo.name} tem critério sem teste que o cite"


def test_spec_do_harness_ja_esta_coberta(raiz):
    arquivo = raiz / "docs" / "specs" / "2026-12-07-harness-de-desenvolvimento.md"
    assert _faltando(raiz, arquivo) == []


def test_leitura_dos_criterios_e_das_citacoes(tmp_path):
    texto = "## Critérios de aceite\n\n1. Primeiro.\n2. Pendente: segundo.\n\n## Outra seção\n\n3. Fora."
    assert criterios_da_spec(texto) == {1: "Primeiro.", 2: "Pendente: segundo."}
    achado = CITACAO.findall("# cobre: minha-spec CA1, CA3\n")
    assert achado == [("minha-spec", "CA1, CA3")]
