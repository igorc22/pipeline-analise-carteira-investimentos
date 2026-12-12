"""Linha de comando: `analisar VALE3` pede uma análise ao agente, `diagnosticar ARQUIVO` gera o relatório da carteira.

Ambos falam com o gateway LiteLLM, e `diagnosticar` gasta chamadas de LLM.
"""

import asyncio
import os
import sys
import uuid
from pathlib import Path

import httpx
from langsmith import traceable

from fluxo_carteira.a2a_b3 import ResultadoAnalise, cliente_a2a_do_ambiente
from fluxo_carteira.grafo import analises_simultaneas_do_ambiente, diagnosticar
from fluxo_carteira.leitor import ler_carteira
from fluxo_carteira.llm import criar_embeddings
from fluxo_carteira.mcp_b3 import cliente_do_ambiente
from fluxo_carteira.memoria import abrir_store
from fluxo_carteira.modelos import TICKER_B3
from fluxo_carteira.rastreio import metadados_da_execucao, sessao_da_execucao

VARIAVEL_MEMORIA = "CARTEIRA_MEMORIA_URL"
AVISO_MEMORIA_DESLIGADA = "memória desligada: CARTEIRA_MEMORIA_URL não definida"
USO = "uso: python -m fluxo_carteira [analisar TICKER | diagnosticar ARQUIVO]  (sem argumento, confere se o gateway responde)"


@traceable(name="analisar_acao")
async def _pedir_analise(ticker: str) -> ResultadoAnalise:
    """Um run do LangSmith por análise, com a chamada A2A dentro dele."""
    async with cliente_a2a_do_ambiente() as cliente:
        return await cliente.analisar(ticker)


async def analisar(ticker: str) -> int:
    """Imprime o markdown da análise. Sai com 1 se o agente recusar, falhar ou não responder."""
    sessao = f"carteira-cli-{ticker}-{uuid.uuid4().hex[:8]}"
    # A sessão é o que agrupa o custo no gateway: quem rodou procura o gasto por ela.
    print(f"sessão no gateway: {sessao}", file=sys.stderr)
    with sessao_da_execucao(sessao), metadados_da_execucao(ticker=ticker, origem="cli"):
        resultado = await _pedir_analise(ticker)
    if resultado.estado != "concluida":
        print(f"{ticker}: {resultado.estado} ({resultado.mensagem})", file=sys.stderr)
        return 1
    print(resultado.markdown)
    return 0


async def diagnosticar_carteira(caminho: str) -> int:
    """Imprime o relatório. Sai com 2 se a carteira ou a configuração é inválida e com 1 se o gateway não responde."""
    try:
        carteira = ler_carteira(Path(caminho))
        janela = analises_simultaneas_do_ambiente()
    except ValueError as erro:  # CarteiraInvalida é ValueError
        print(erro, file=sys.stderr)
        return 2
    investidor = carteira.perfil.investidor_id
    url = os.getenv(VARIAVEL_MEMORIA)
    sessao = f"carteira-{investidor}-{uuid.uuid4().hex[:8]}"
    print(f"sessão no gateway: {sessao}", file=sys.stderr)
    try:
        with sessao_da_execucao(sessao), metadados_da_execucao(investidor=investidor, origem="cli"):
            async with cliente_a2a_do_ambiente() as a2a:
                # Sem a URL, o relatório diz que a memória ficou de fora, em vez de parecer um diagnóstico sem histórico.
                if url:
                    with abrir_store(url, criar_embeddings()) as store:
                        texto = await diagnosticar(carteira, cliente_do_ambiente(), a2a, janela, store=store)
                else:
                    texto = await diagnosticar(
                        carteira, cliente_do_ambiente(), a2a, janela, avisos_iniciais=[AVISO_MEMORIA_DESLIGADA]
                    )
    except httpx.HTTPError as erro:
        # Só o tipo: a mensagem de rede pode trazer a URL.
        print(f"o gateway não respondeu: {type(erro).__name__}", file=sys.stderr)
        return 1
    print(texto)
    return 0


def despachar(argumentos: list[str]) -> int:
    """Roda o comando pedido. Sem argumento não chega aqui: o `__main__` faz a conferência do gateway."""
    if len(argumentos) == 2 and argumentos[0] == "analisar":
        ticker = argumentos[1]
        if not TICKER_B3.match(ticker):
            print(f"ticker fora do formato da B3: {ticker!r}", file=sys.stderr)
            return 2
        return asyncio.run(analisar(ticker))
    if len(argumentos) == 2 and argumentos[0] == "diagnosticar":
        return asyncio.run(diagnosticar_carteira(argumentos[1]))
    print(USO, file=sys.stderr)
    return 2
