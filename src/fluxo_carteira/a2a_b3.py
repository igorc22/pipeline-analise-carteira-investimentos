"""Cliente A2A da análise por ação, pelo gateway LiteLLM (`/a2a/<agente>`).

O gateway é o único caminho: o cliente monta o cartão do agente com o endereço do gateway e não lê o
cartão que ele publica, porque esse traz `localhost` e não serve dentro da rede do Docker. Falha de
análise vira resultado tipado, e uma carteira com um ativo ruim segue com os outros.
"""

import asyncio
import os
import uuid
from dataclasses import dataclass
from typing import Any, Literal, Self

import httpx
from a2a.client import A2AClientError, ClientConfig, create_client, minimal_agent_card
from a2a.helpers import get_data_parts, get_text_parts
from a2a.types import Message, Part, Role, SendMessageRequest, TaskState

from fluxo_carteira.rastreio import cabecalhos_de_rastreio, cabecalhos_langsmith

URL_PADRAO = "http://localhost:4000"
AGENTE_PADRAO = "pipeline-b3-mcp"
TIMEOUT_PADRAO_S = 180.0
NOME_ARTEFATO = "relatorio"

Estado = Literal["concluida", "recusada", "falhou", "tempo_esgotado", "erro_de_comunicacao", "resposta_invalida"]


@dataclass(frozen=True)
class ResultadoAnalise:
    ticker: str
    estado: Estado
    markdown: str | None = None
    relatorio: dict | None = None
    mensagem: str | None = None


def _texto_da_mensagem(mensagem: Message) -> str:
    return " ".join(get_text_parts(list(mensagem.parts))).strip()


def _resultado_da_tarefa(ticker: str, tarefa: Any) -> ResultadoAnalise:
    estado = TaskState.Name(tarefa.status.state)
    frase = _texto_da_mensagem(tarefa.status.message)
    if estado == "TASK_STATE_REJECTED":
        return ResultadoAnalise(ticker, "recusada", mensagem=frase or "o agente recusou o pedido")
    if estado == "TASK_STATE_FAILED":
        return ResultadoAnalise(ticker, "falhou", mensagem=frase or "o agente falhou na análise")
    if estado != "TASK_STATE_COMPLETED":
        return ResultadoAnalise(ticker, "resposta_invalida", mensagem=f"estado da tarefa não tratado: {estado}")
    artefato = next((a for a in tarefa.artifacts if a.name == NOME_ARTEFATO), None)
    textos = get_text_parts(list(artefato.parts)) if artefato is not None else []
    if not textos:
        return ResultadoAnalise(ticker, "resposta_invalida", mensagem="tarefa concluída sem o artefato do relatório")
    relatorio = None
    for dados in get_data_parts(list(artefato.parts)):
        if isinstance(dados, dict) and isinstance(dados.get("relatorio"), dict):
            relatorio = dados["relatorio"]
    return ResultadoAnalise(ticker, "concluida", markdown="\n".join(textos), relatorio=relatorio)


class ClienteA2A:
    """Uso: `async with ClienteA2A(...) as cliente: await cliente.analisar("VALE3")`."""

    def __init__(self, url_base: str, agente: str, chave: str | None, timeout_s: float):
        self.endereco = f"{url_base.rstrip('/')}/a2a/{agente}"
        self.agente = agente
        self.chave = chave
        self.timeout_s = timeout_s
        self._http: httpx.AsyncClient | None = None
        self._cliente: Any = None

    async def _aplicar_rastreio(self, requisicao: httpx.Request) -> None:
        # Sem o prefixo do agente, o gateway descarta o `langsmith-trace`.
        requisicao.headers.update({**cabecalhos_de_rastreio(), **cabecalhos_langsmith(self.agente)})

    async def __aenter__(self) -> Self:
        cabecalhos = {"Authorization": f"Bearer {self.chave}"} if self.chave else {}
        # O limite de cada análise é do `timeout_s`; o do httpx só precisa ser maior que ele.
        self._http = httpx.AsyncClient(
            headers=cabecalhos,
            timeout=httpx.Timeout(self.timeout_s + 30.0, connect=5.0),
            event_hooks={"request": [self._aplicar_rastreio]},
        )
        cartao = minimal_agent_card(url=self.endereco, transports=["JSONRPC"])
        self._cliente = await create_client(cartao, ClientConfig(httpx_client=self._http, streaming=False))
        return self

    async def __aexit__(self, *_) -> None:
        if self._cliente is not None:
            await self._cliente.close()
        if self._http is not None:
            await self._http.aclose()

    async def _enviar(self, ticker: str) -> ResultadoAnalise:
        mensagem = Message(message_id=str(uuid.uuid4()), role=Role.ROLE_USER, parts=[Part(text=ticker)])
        tarefa = None
        async for resposta in self._cliente.send_message(SendMessageRequest(message=mensagem)):
            if resposta.HasField("task"):
                tarefa = resposta.task
        if tarefa is None:
            return ResultadoAnalise(ticker, "resposta_invalida", mensagem="o agente não devolveu uma tarefa")
        return _resultado_da_tarefa(ticker, tarefa)

    async def analisar(self, ticker: str) -> ResultadoAnalise:
        """Pede a análise de um ticker. Não levanta por falha da análise, do gateway ou de tempo."""
        tempo = f"sem resposta em {self.timeout_s:g} s"
        try:
            return await asyncio.wait_for(self._enviar(ticker), self.timeout_s)
        except TimeoutError:
            return ResultadoAnalise(ticker, "tempo_esgotado", mensagem=tempo)
        except (A2AClientError, httpx.HTTPError) as erro:
            # Só o tipo: a mensagem de erro de rede pode trazer a URL inteira.
            return ResultadoAnalise(ticker, "erro_de_comunicacao", mensagem=type(erro).__name__)


def cliente_a2a_do_ambiente() -> ClienteA2A:
    """Monta o cliente com LITELLM_BASE_URL, LITELLM_API_KEY, CARTEIRA_AGENTE_A2A e CARTEIRA_TIMEOUT_ATIVO_S."""
    return ClienteA2A(
        url_base=os.getenv("LITELLM_BASE_URL", URL_PADRAO),
        agente=os.getenv("CARTEIRA_AGENTE_A2A", AGENTE_PADRAO),
        chave=os.getenv("LITELLM_API_KEY") or None,
        timeout_s=float(os.getenv("CARTEIRA_TIMEOUT_ATIVO_S", TIMEOUT_PADRAO_S)),
    )
