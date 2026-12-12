"""Abre o Qdrant local do Mem0 num processo novo e imprime as memórias do investidor.

Roda sozinho, fora do notebook: o que aparece aqui veio do disco, não da sessão que gravou.
"""

import sys

import comum
from memoria_mem0 import USUARIO, configuracao, preparar_ambiente, textos_das_memorias


def main() -> int:
    pasta = comum.caminho_de_dados("mem0")
    if not (pasta / "qdrant").exists():
        print("Memórias não gravadas: a pasta do Qdrant não existe.")
        return 1

    preparar_ambiente(pasta)
    # Import depois de preparar_ambiente: a telemetria do mem0 é lida no import.
    from mem0 import Memory

    sessao = comum.nova_sessao("mem0-leitura")
    print("Sessão de leitura:", sessao)
    llm = comum.criar_llm_do_estudo(sessao)
    embeddings = comum.criar_embeddings(sessao)
    memoria = Memory.from_config(configuracao(llm, embeddings, pasta))
    try:
        # A assinatura instalada aceita só filters: user_id solto em kwargs é recusado pelo mem0.
        resultado = memoria.get_all(filters={"user_id": USUARIO})
        textos = textos_das_memorias(resultado)
        print(f"Memórias lidas do disco: {len(textos)}")
        for texto in textos:
            print("-", texto)
        return 0
    finally:
        memoria.vector_store.client.close()


if __name__ == "__main__":
    sys.exit(main())
