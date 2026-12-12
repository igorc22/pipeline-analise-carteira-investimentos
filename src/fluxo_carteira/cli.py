"""Linha de comando: `analisar VALE3` pede uma análise ao agente, `diagnosticar ARQUIVO` gera o relatório da carteira.

Ambos falam com o gateway LiteLLM, e `diagnosticar` gasta chamadas de LLM.
"""

import asyncio
import os
import sys
import uuid
from datetime import date
from pathlib import Path

import httpx
from langchain_core.messages import HumanMessage
from langsmith import traceable

from fluxo_carteira.a2a_b3 import ResultadoAnalise, cliente_a2a_do_ambiente
from fluxo_carteira.conversa import (
    abrir_checkpointer,
    construir_conversa,
    extrair_teses,
    mensagem_do_investidor,
)
from fluxo_carteira.grafo import analises_simultaneas_do_ambiente, diagnosticar
from fluxo_carteira.leitor import ler_carteira
from fluxo_carteira.llm import criar_embeddings, criar_llm
from fluxo_carteira.mcp_b3 import cliente_do_ambiente
from fluxo_carteira.memoria import abrir_store, gravar_teses_da_conversa
from fluxo_carteira.modelos import TICKER_B3
from fluxo_carteira.rastreio import metadados_da_execucao, sessao_da_execucao

VARIAVEL_MEMORIA = "CARTEIRA_MEMORIA_URL"
AVISO_MEMORIA_DESLIGADA = "memória desligada: CARTEIRA_MEMORIA_URL não definida"
SEM_MEMORIA_PARA_CONVERSA = "a conversa precisa da memória: defina CARTEIRA_MEMORIA_URL"
USO = (
    "uso: python -m fluxo_carteira [analisar TICKER | diagnosticar ARQUIVO | conversar ARQUIVO [--thread ID]]"
    "  (sem argumento, confere se o gateway responde)"
)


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


def conversar(caminho: str, thread: str | None) -> int:
    """Responde perguntas sobre o último diagnóstico, uma por linha da entrada padrão, até `sair` ou o fim da entrada.

    Sai com 2 se a carteira é inválida ou falta a memória, e com 1 se o gateway não responde.
    """
    try:
        carteira = ler_carteira(Path(caminho))
    except ValueError as erro:
        print(erro, file=sys.stderr)
        return 2
    url = os.getenv(VARIAVEL_MEMORIA)
    if not url:
        print(SEM_MEMORIA_PARA_CONVERSA, file=sys.stderr)
        return 2
    investidor = carteira.perfil.investidor_id
    # O id da thread também é a sessão do gateway, então o gasto da conversa fica agrupado por ele.
    thread = thread or f"conversa-{investidor}-{uuid.uuid4().hex[:8]}"
    print(f"thread da conversa: {thread}", file=sys.stderr)
    config = {"configurable": {"thread_id": thread}}
    llm = criar_llm()
    try:
        with sessao_da_execucao(thread), abrir_store(url, criar_embeddings()) as store, abrir_checkpointer(url) as saver:
            grafo = construir_conversa(llm, store, saver)
            for linha in sys.stdin:
                pergunta = linha.strip()
                if not pergunta:
                    continue
                if pergunta.casefold() == "sair":
                    break
                entrada = {"investidor_id": investidor, "mensagens": [mensagem_do_investidor(pergunta)]}
                estado = grafo.invoke(entrada, config=config)
                print(estado["mensagens"][-1].content)
                print()
            mensagens = grafo.get_state(config).values.get("mensagens", [])
            # Sem nenhuma fala do investidor na thread, não há o que extrair e não se chama o LLM.
            if any(isinstance(mensagem, HumanMessage) for mensagem in mensagens):
                textos = extrair_teses(llm, mensagens)
                gravadas = gravar_teses_da_conversa(store, investidor, textos, date.today().isoformat(), thread)
                print(f"teses gravadas: {gravadas}", file=sys.stderr)
    except httpx.HTTPError as erro:
        # Só o tipo: a mensagem de rede pode trazer a URL.
        print(f"o gateway não respondeu: {type(erro).__name__}", file=sys.stderr)
        return 1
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
    if len(argumentos) == 2 and argumentos[0] == "conversar":
        return conversar(argumentos[1], None)
    if len(argumentos) == 4 and argumentos[0] == "conversar" and argumentos[2] == "--thread":
        return conversar(argumentos[1], argumentos[3])
    print(USO, file=sys.stderr)
    return 2
