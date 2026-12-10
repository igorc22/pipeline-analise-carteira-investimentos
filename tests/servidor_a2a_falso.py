"""Agente A2A falso no loopback, montado com o próprio a2a-sdk, no mesmo caminho que o gateway usa.

Responde conforme o texto recebido: VALE3 conclui com markdown e JSON, SEMJSON3 (ou SEMJ3) conclui só
com markdown, dois tickers são recusados, FALH3 falha, VAZIO3 (ou VAZI3) conclui sem artefato e LENTA3
(ou LENT3) não termina. Ticker que começa com DEMO espera 0,3 s e conta as análises em andamento, para
o teste de paralelismo. Guarda os cabeçalhos de cada requisição.
"""

import asyncio
import socket
import threading
import time
from typing import Self

import uvicorn
from a2a.helpers import new_data_part, new_task_from_user_message, new_text_part
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import AgentCapabilities, AgentCard, AgentInterface
from starlette.applications import Starlette

AGENTE = "pipeline-b3-mcp"
CAMINHO = f"/a2a/{AGENTE}"


class _Executor(AgentExecutor):
    def __init__(self, servidor: "ServidorA2AFalso"):
        self.servidor = servidor

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        tarefa = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(tarefa)
        atualizador = TaskUpdater(event_queue, tarefa.id, tarefa.context_id)
        texto = context.get_user_input().strip()

        def frase(conteudo: str):
            return atualizador.new_agent_message([new_text_part(conteudo)])

        async def concluir(com_json: bool):
            await atualizador.start_work(frase("Etapa concluída: Analyzer"))
            partes = [new_text_part(f"# Análise de {texto}\n\nDiagnóstico.", media_type="text/markdown")]
            if com_json:
                dados = {"ticker": texto, "relatorio": {"resumo": "Resumo", "riscos": ["liquidez"]}}
                partes.append(new_data_part(dados, media_type="application/json"))
            await atualizador.add_artifact(partes, name="relatorio")
            await atualizador.complete()

        if len(texto.split()) > 1:
            await atualizador.reject(frase(f"Envie um ticker por mensagem: encontrei {', '.join(texto.split())}."))
        elif texto == "FALH3":
            await atualizador.failed(frase("Erro ao analisar FALH3: RuntimeError"))
        elif texto in ("LENTA3", "LENT3"):
            await asyncio.sleep(30)
        elif texto in ("VAZIO3", "VAZI3"):
            await atualizador.complete()
        elif texto.startswith("DEMO"):
            self.servidor.em_andamento += 1
            self.servidor.maximo_simultaneo = max(self.servidor.maximo_simultaneo, self.servidor.em_andamento)
            try:
                await asyncio.sleep(0.3)
                await concluir(com_json=True)
            finally:
                self.servidor.em_andamento -= 1
        else:
            await concluir(com_json=texto not in ("SEMJSON3", "SEMJ3"))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError


def _porta_livre() -> int:
    with socket.socket() as soquete:
        soquete.bind(("127.0.0.1", 0))
        return soquete.getsockname()[1]


class _Espiao:
    def __init__(self, app, servidor: "ServidorA2AFalso"):
        self.app = app
        self.servidor = servidor

    async def __call__(self, escopo, receber, enviar):
        if escopo["type"] == "http":
            self.servidor.cabecalhos.append({k.decode().lower(): v.decode() for k, v in escopo["headers"]})
        await self.app(escopo, receber, enviar)


class ServidorA2AFalso:
    def __init__(self):
        self.cabecalhos: list[dict[str, str]] = []
        self.em_andamento = 0
        self.maximo_simultaneo = 0
        self.porta = _porta_livre()
        self.url_base = f"http://127.0.0.1:{self.porta}"
        cartao = AgentCard(
            name="Falso",
            description="Agente falso dos testes",
            version="1.0.0",
            supported_interfaces=[
                AgentInterface(url=self.url_base + CAMINHO, protocol_binding="JSONRPC", protocol_version="1.0")
            ],
            capabilities=AgentCapabilities(streaming=True),
            default_input_modes=["text/plain"],
            default_output_modes=["text/markdown", "application/json"],
        )
        tratador = DefaultRequestHandler(
            agent_executor=_Executor(self), task_store=InMemoryTaskStore(), agent_card=cartao
        )
        app = Starlette(routes=[*create_jsonrpc_routes(tratador, CAMINHO)])
        config = uvicorn.Config(_Espiao(app, self), host="127.0.0.1", port=self.porta, log_level="error")
        self._servidor = uvicorn.Server(config)
        self._thread = threading.Thread(target=self._servidor.run, daemon=True)

    def __enter__(self) -> Self:
        self._thread.start()
        for _ in range(100):
            if self._servidor.started:
                return self
            time.sleep(0.05)
        raise RuntimeError("o agente A2A falso não subiu")

    def __exit__(self, *_) -> None:
        self._servidor.should_exit = True
        self._thread.join(timeout=5)
