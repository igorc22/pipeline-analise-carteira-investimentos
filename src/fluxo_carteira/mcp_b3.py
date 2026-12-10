"""Cliente do servidor MCP da B3, falado pelo gateway LiteLLM.

Assíncrono, porque o grafo da carteira roda análises em janela deslizante. Uma carteira abre uma sessão
e reaproveita para cotação, histórico e perfil dos 12 a 15 ativos: o pipeline-b3-mcp abre uma sessão por
chamada, e o SDK faz um `list_tools` por sessão. Adaptado de `mcp_b3/cliente.py` desse projeto.
"""

import asyncio
import json
import os
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.exceptions import McpError
from mcp.types import CallToolResult, TextContent

from fluxo_carteira.rastreio import cabecalhos_de_rastreio

PREFIXO_PADRAO = "b3_finance-"
URL_PADRAO = "http://localhost:4000"
TIMEOUT_PADRAO_S = 30.0

# O FastMCP põe "Error executing tool <nome>: " na frente da frase que a tool escreveu.
_PREFIXO_DO_FASTMCP = re.compile(r"^Error executing tool [^:\s]+: ")


class ErroMCP(Exception):
    """Erro devolvido pelo servidor MCP. As marcas vêm do texto que o MCP B3 escreve."""

    def __init__(self, mensagem: str, *, retryable: bool, ticker_nao_encontrado: bool, ferramenta: str):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.retryable = retryable
        self.ticker_nao_encontrado = ticker_nao_encontrado
        self.ferramenta = ferramenta


@dataclass(frozen=True)
class RespostaMCP:
    dados: Any
    avisos: list[str] = field(default_factory=list)


def _montar_erro(texto: str, ferramenta: str) -> ErroMCP:
    texto = _PREFIXO_DO_FASTMCP.sub("", texto.strip())
    return ErroMCP(
        texto,
        retryable="Vale tentar de novo" in texto,
        ticker_nao_encontrado="não encontrado" in texto and "icker" in texto,
        ferramenta=ferramenta,
    )


def _textos(resultado: CallToolResult) -> list[str]:
    return [bloco.text for bloco in resultado.content if isinstance(bloco, TextContent)]


def _json_ou_texto(texto: str) -> Any:
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        return texto


def _dados_do_resultado(resultado: CallToolResult) -> Any:
    """O `structuredContent` quando existe. Sem ele, um texto vira JSON (ou fica puro) e vários viram lista."""
    if resultado.structuredContent is not None:
        return resultado.structuredContent
    textos = _textos(resultado)
    if len(textos) > 1:
        return [_json_ou_texto(texto) for texto in textos]
    return _json_ou_texto(textos[0] if textos else "")


def _formatar_aviso(aviso: dict) -> str:
    detalhe = aviso.get("detalhe")
    complemento = f"{aviso['causa']}, {detalhe}" if detalhe else aviso["causa"]
    return f"Fonte parcial: {aviso['fonte']} ({complemento})."


def _separar_avisos(dados: Any) -> tuple[Any, list[str]]:
    """Tira o envelope {"dados": ..., "avisos": [...]} e o {"result": [...]} que o FastMCP põe em listas."""
    avisos: list[str] = []
    if isinstance(dados, dict) and set(dados) == {"dados", "avisos"} and isinstance(dados["avisos"], list):
        avisos = [_formatar_aviso(aviso) for aviso in dados["avisos"]]
        dados = dados["dados"]
    if isinstance(dados, dict) and set(dados) == {"result"} and isinstance(dados["result"], list):
        dados = dados["result"]
    return dados, avisos


def _erro_de_dentro(grupo: BaseExceptionGroup) -> BaseException:
    """A exceção real de um grupo do anyio, sem o CancelledError que o grupo usa para cancelar irmãs.

    O transporte do SDK põe o erro de conexão dentro de um TaskGroup, e quem chama quer o erro de verdade.
    """

    def folhas(erro: BaseException) -> list[BaseException]:
        if not isinstance(erro, BaseExceptionGroup):
            return [] if isinstance(erro, asyncio.CancelledError) else [erro]
        achadas: list[BaseException] = []
        for sub in erro.exceptions:
            achadas.extend(folhas(sub))
        return achadas

    achadas = folhas(grupo)
    return achadas[0] if achadas else grupo


class SessaoMCP:
    """Uma sessão MCP aberta. Cada chamada tem o próprio limite de tempo."""

    def __init__(self, sessao: ClientSession, prefixo: str, timeout_s: float):
        self._sessao = sessao
        self._prefixo = prefixo
        self._timeout_s = timeout_s

    async def chamar(self, ferramenta: str, argumentos: dict | None = None) -> RespostaMCP:
        """Chama a tool `ferramenta` (sem o prefixo do gateway). Levanta ErroMCP, ou TimeoutError ao estourar o tempo."""
        try:
            resultado = await asyncio.wait_for(
                self._sessao.call_tool(self._prefixo + ferramenta, argumentos or {}), self._timeout_s
            )
        except McpError as erro:
            raise _montar_erro(erro.error.message, ferramenta) from erro
        if resultado.isError:
            raise _montar_erro(" ".join(_textos(resultado)), ferramenta)
        dados, avisos = _separar_avisos(_dados_do_resultado(resultado))
        return RespostaMCP(dados, avisos)


class ClienteMCP:
    def __init__(self, url: str, chave: str | None, prefixo: str, timeout_s: float):
        self.url = url
        self.chave = chave
        self.prefixo = prefixo
        self.timeout_s = timeout_s

    @asynccontextmanager
    async def sessao(self) -> AsyncIterator[SessaoMCP]:
        """Abre o transporte HTTP do gateway e uma sessão MCP inicializada.

        Os cabeçalhos de rastreio são lidos aqui, uma vez: a sessão pertence a uma execução da carteira.
        O httpx fica com o padrão do SDK (30 s para conectar, 300 s para ler, porque o gateway mantém o
        stream aberto), e o limite de cada chamada é o `timeout_s`.
        """
        cabecalhos = cabecalhos_de_rastreio()
        if self.chave:
            cabecalhos["Authorization"] = f"Bearer {self.chave}"
        try:
            async with (
                httpx.AsyncClient(headers=cabecalhos, timeout=httpx.Timeout(30.0, read=300.0)) as http,
                streamable_http_client(self.url, http_client=http) as (leitura, escrita, _),
                ClientSession(leitura, escrita) as sessao,
            ):
                await asyncio.wait_for(sessao.initialize(), self.timeout_s)
                yield SessaoMCP(sessao, self.prefixo, self.timeout_s)
        except BaseExceptionGroup as grupo:
            raise _erro_de_dentro(grupo) from grupo


def cliente_do_ambiente() -> ClienteMCP:
    """Monta o cliente com LITELLM_BASE_URL, LITELLM_API_KEY e CARTEIRA_MCP_TIMEOUT_S, lidos na hora."""
    url_base = os.getenv("LITELLM_BASE_URL", URL_PADRAO).rstrip("/")
    return ClienteMCP(
        url=f"{url_base}/mcp/",
        chave=os.getenv("LITELLM_API_KEY") or None,
        prefixo=PREFIXO_PADRAO,
        timeout_s=float(os.getenv("CARTEIRA_MCP_TIMEOUT_S", TIMEOUT_PADRAO_S)),
    )
