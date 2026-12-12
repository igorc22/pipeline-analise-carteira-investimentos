"""Abre o SqliteStore num processo novo e imprime perfil, último diagnóstico e teses gravadas.

Roda sozinho, fora do notebook: o que aparece aqui veio do arquivo, não da sessão que gravou.
"""

import sys

import comum
from memoria_store import NS_DIAGNOSTICOS, NS_PERFIL, NS_TESES, abrir_store


def formatar(valor) -> str:
    """Número com uma casa e vírgula decimal, lista separada por vírgula, o resto como está."""
    if valor is None:
        return "não informado"
    if isinstance(valor, float):
        return f"{valor:.1f}".replace(".", ",")
    if isinstance(valor, list):
        return ", ".join(str(item) for item in valor)
    return str(valor)


def main() -> int:
    store = abrir_store(comum.caminho_de_dados("store.sqlite"))
    try:
        perfil = store.get(NS_PERFIL, "perfil")
        if perfil is None:
            print("Perfil não gravado.")
            return 1
        print("Perfil:")
        for campo, valor in perfil.value.items():
            print(f"  {campo}: {formatar(valor)}")

        ultimo = store.get(NS_DIAGNOSTICOS, "ultimo")
        if ultimo is None:
            print("Último diagnóstico: não gravado")
        else:
            print("Último diagnóstico, peso por ativo:")
            for ticker, peso in ultimo.value["ativos"].items():
                print(f"  ativo {ticker}: {formatar(peso)}%")

        print("Teses:")
        for item in store.search(NS_TESES):
            print(f"  {item.key}: {item.value['texto']}")
        return 0
    finally:
        store.conn.close()


if __name__ == "__main__":
    sys.exit(main())
