"""Linha de comando: `python -m fluxo_carteira analisar VALE3` pede uma análise ao agente pelo gateway."""

import asyncio
import sys
import uuid

from fluxo_carteira.a2a_b3 import cliente_a2a_do_ambiente
from fluxo_carteira.modelos import TICKER_B3
from fluxo_carteira.rastreio import metadados_da_execucao, sessao_da_execucao

USO = "uso: python -m fluxo_carteira [analisar TICKER]  (sem argumento, confere se o gateway responde)"


async def analisar(ticker: str) -> int:
    """Imprime o markdown da análise. Sai com 1 se o agente recusar, falhar ou não responder."""
    sessao = f"carteira-cli-{ticker}-{uuid.uuid4().hex[:8]}"
    # A sessão é o que agrupa o custo no gateway: quem rodou procura o gasto por ela.
    print(f"sessão no gateway: {sessao}", file=sys.stderr)
    with sessao_da_execucao(sessao), metadados_da_execucao(ticker=ticker, origem="cli"):
        async with cliente_a2a_do_ambiente() as cliente:
            resultado = await cliente.analisar(ticker)
    if resultado.estado != "concluida":
        print(f"{ticker}: {resultado.estado} ({resultado.mensagem})", file=sys.stderr)
        return 1
    print(resultado.markdown)
    return 0


def despachar(argumentos: list[str]) -> int:
    """Roda o comando pedido. Sem argumento não chega aqui: o `__main__` faz a conferência do gateway."""
    if len(argumentos) == 2 and argumentos[0] == "analisar":
        ticker = argumentos[1]
        if not TICKER_B3.match(ticker):
            print(f"ticker fora do formato da B3: {ticker!r}", file=sys.stderr)
            return 2
        return asyncio.run(analisar(ticker))
    print(USO, file=sys.stderr)
    return 2
