"""Valida a mensagem de commit: uma linha, formato `tipo: descrição`, sem coautoria."""

import re
import sys
from pathlib import Path

TIPOS = ("feat", "fix", "test", "chore", "docs", "merge")
PADRAO = re.compile(rf"^({'|'.join(TIPOS)}): \S.*$")
COAUTORIA = re.compile(r"co-authored-by|generated with|gerado com", re.IGNORECASE)

MENSAGENS = {
    "coautoria": "a mensagem não leva linha de coautoria nem atribuição",
    "corpo": "a mensagem tem de ter uma linha só, sem corpo",
    "formato": f"o formato é `tipo: descrição`, com tipo em {', '.join(TIPOS)}",
    "vazia": "a mensagem está vazia",
}


def regras_violadas(mensagem: str) -> list[str]:
    """Devolve o nome de cada regra que a mensagem quebra. Lista vazia quer dizer válida."""
    linhas = [
        linha for linha in mensagem.replace("\r\n", "\n").split("\n") if not linha.startswith("#")
    ]
    while linhas and not linhas[-1].strip():
        linhas.pop()
    violadas = []
    if COAUTORIA.search("\n".join(linhas)):
        violadas.append("coautoria")
    if len(linhas) > 1:
        violadas.append("corpo")
    if not linhas:
        violadas.append("vazia")
    elif not PADRAO.match(linhas[0]):
        violadas.append("formato")
    return violadas


def validar(mensagem: str) -> list[str]:
    """Devolve os problemas da mensagem em texto. Lista vazia quer dizer que está válida."""
    return [MENSAGENS[regra] for regra in regras_violadas(mensagem)]


def main() -> int:
    mensagem = Path(sys.argv[1]).read_text(encoding="utf-8")
    violadas = regras_violadas(mensagem)
    for regra in violadas:
        print(f"commit recusado: {MENSAGENS[regra]}", file=sys.stderr)
    if violadas:
        from barramentos import registrar

        for regra in violadas:
            registrar("commit-msg", regra)
    return 1 if violadas else 0


if __name__ == "__main__":
    sys.exit(main())
