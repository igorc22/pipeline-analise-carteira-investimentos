"""Gera a pasta .claude/ a partir de .agents/, que é a fonte única do harness.

O Antigravity lê .agents/ direto. O Claude Code lê .claude/skills e .claude/agents,
então esses dois diretórios são cópias geradas e nunca se editam à mão.
"""

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

MARCA = "<!-- Gerado por scripts/gerar_harness.py a partir de .agents/. Não edite aqui. -->"

# Restrição de ferramentas só existe no Claude Code. Fica aqui porque o formato do
# Antigravity para agentes não foi conferido, e campo desconhecido no arquivo-fonte é risco.
FERRAMENTAS_CLAUDE = {
    "revisor-regulatorio": "Read, Grep, Glob, Bash",
    "curador-memoria": "Read, Grep, Glob, Bash",
    "implementador": "Read, Grep, Glob, Bash, Edit, Write",
}

# Modelo por papel, também só do Claude Code. Quem planeja e revisa usa o modelo da sessão; o implementador
# recebe uma fatia já detalhada e roda num modelo mais barato (docs/decisoes/2026-12-08-modelo-por-papel.md).
MODELOS_CLAUDE = {
    "implementador": "haiku",
}


def separar_frontmatter(texto: str) -> tuple[dict[str, str], str]:
    """Separa o frontmatter simples (chave: valor) do corpo de um arquivo Markdown."""
    texto = texto.replace("\r\n", "\n")
    if not texto.startswith("---\n"):
        raise ValueError("arquivo sem frontmatter")
    fim = texto.index("\n---\n", 4)
    campos = {}
    for linha in texto[4:fim].split("\n"):
        chave, _, valor = linha.partition(":")
        campos[chave.strip()] = valor.strip()
    return campos, texto[fim + 5 :].lstrip("\n")


def gerar(raiz: Path = RAIZ) -> dict[Path, str]:
    """Devolve o conteúdo esperado de cada arquivo gerado, com caminho relativo à raiz."""
    saida: dict[Path, str] = {}
    for fonte in sorted((raiz / ".agents" / "skills").glob("*/SKILL.md")):
        campos, corpo = separar_frontmatter(fonte.read_text(encoding="utf-8"))
        cabecalho = f"---\nname: {campos['name']}\ndescription: {campos['description']}\n---\n"
        destino = Path(".claude") / "skills" / fonte.parent.name / "SKILL.md"
        saida[destino] = f"{cabecalho}{MARCA}\n\n{corpo}"
    for fonte in sorted((raiz / ".agents" / "agents").glob("*.md")):
        campos, corpo = separar_frontmatter(fonte.read_text(encoding="utf-8"))
        nome = campos["name"]
        cabecalho = f"---\nname: {nome}\ndescription: {campos['description']}\n"
        if nome in FERRAMENTAS_CLAUDE:
            cabecalho += f"tools: {FERRAMENTAS_CLAUDE[nome]}\n"
        if nome in MODELOS_CLAUDE:
            cabecalho += f"model: {MODELOS_CLAUDE[nome]}\n"
        destino = Path(".claude") / "agents" / fonte.name
        saida[destino] = f"{cabecalho}---\n{MARCA}\n\n{corpo}"
    return saida


def sobrando(raiz: Path = RAIZ) -> list[Path]:
    """Arquivos em .claude/skills e .claude/agents com a marca de gerado e sem fonte."""
    esperados = set(gerar(raiz))
    achados = []
    for pasta in (raiz / ".claude" / "skills", raiz / ".claude" / "agents"):
        for arquivo in pasta.rglob("*.md") if pasta.exists() else []:
            relativo = arquivo.relative_to(raiz)
            if relativo not in esperados and MARCA in arquivo.read_text(encoding="utf-8"):
                achados.append(relativo)
    return achados


def main() -> None:
    for relativo, conteudo in gerar().items():
        destino = RAIZ / relativo
        destino.parent.mkdir(parents=True, exist_ok=True)
        with open(destino, "w", encoding="utf-8", newline="\n") as arquivo:
            arquivo.write(conteudo)
    for relativo in sobrando():
        (RAIZ / relativo).unlink()


if __name__ == "__main__":
    main()
