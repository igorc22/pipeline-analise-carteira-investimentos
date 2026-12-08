"""Registro local dos barramentos dos hooks, para alimentar o registro de eficiência.

Cada vez que um hook recusa uma mudança, uma linha vai para .harness/barramentos.jsonl
(fora do git). O resumo conta barramentos por hook e por regra, e o resultado entra à mão
em docs/registro/eficiencia.md.
"""

import json
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO = RAIZ / ".harness" / "barramentos.jsonl"


def registrar(hook: str, regra: str, arquivo: Path = ARQUIVO) -> None:
    """Acrescenta uma linha ao registro de barramentos."""
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    linha = {
        "quando": datetime.now(UTC).isoformat(timespec="seconds"),
        "hook": hook,
        "regra": regra,
    }
    with open(arquivo, "a", encoding="utf-8", newline="\n") as destino:
        destino.write(json.dumps(linha, ensure_ascii=False) + "\n")


def resumir(arquivo: Path = ARQUIVO) -> Counter[tuple[str, str]]:
    """Conta barramentos por (hook, regra). Registro ausente conta como vazio."""
    contagem: Counter[tuple[str, str]] = Counter()
    if not arquivo.exists():
        return contagem
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        if linha.strip():
            dado = json.loads(linha)
            contagem[(dado["hook"], dado["regra"])] += 1
    return contagem


def main(argumentos: list[str]) -> int:
    if len(argumentos) == 3 and argumentos[0] == "registrar":
        registrar(argumentos[1], argumentos[2])
        return 0
    if argumentos == ["resumo"]:
        contagem = resumir()
        if not contagem:
            print("nenhum barramento registrado")
        for (hook, regra), total in sorted(contagem.items()):
            print(f"{hook}\t{regra}\t{total}")
        return 0
    print("uso: barramentos.py registrar HOOK REGRA | resumo", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
