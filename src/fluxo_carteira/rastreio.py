"""Sessão, agente e metadados da execução em `ContextVar`, para os clientes mandarem
`x-litellm-session-id`, `x-litellm-tags` e `x-litellm-spend-logs-metadata` em cada chamada ao gateway.

O gateway agrupa o custo pela sessão, então uma carteira inteira (e as análises que ela dispara) cai
num grupo só. Padrão copiado do pipeline-b3-mcp e adaptado.
"""

import json
import re
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

_MAX_SESSAO = 100
_CARACTERE_INVALIDO = re.compile(r"[^A-Za-z0-9_-]")

_sessao_atual: ContextVar[str | None] = ContextVar("sessao_da_execucao", default=None)
_agente_atual: ContextVar[str | None] = ContextVar("agente_ativo", default=None)
_metadados_atuais: ContextVar[dict[str, str | int] | None] = ContextVar("metadados_da_execucao", default=None)


def _normalizar_identificador(identificador: str) -> str:
    """Deixa só [A-Za-z0-9_-], que é o que o proxy aceita num session_id, e corta em 100 caracteres."""
    return _CARACTERE_INVALIDO.sub("-", identificador or "")[:_MAX_SESSAO]


@contextmanager
def sessao_da_execucao(identificador: str) -> Iterator[None]:
    """Define a sessão no contexto atual e restaura a anterior ao sair. Id vazio não muda nada."""
    sessao = _normalizar_identificador(identificador)
    if not sessao:
        yield
        return
    token = _sessao_atual.set(sessao)
    try:
        yield
    finally:
        _sessao_atual.reset(token)


@contextmanager
def agente_ativo(nome: str) -> Iterator[None]:
    """Define o agente (a tag do gateway) no contexto atual e restaura o anterior ao sair."""
    token = _agente_atual.set((nome or "").strip() or None)
    try:
        yield
    finally:
        _agente_atual.reset(token)


@contextmanager
def metadados_da_execucao(**campos: str | int) -> Iterator[None]:
    """Mescla os campos aos metadados do contexto atual e restaura os anteriores ao sair.

    Grava sempre um dicionário novo: o do contexto anterior pode estar em uso por outra tarefa.
    """
    token = _metadados_atuais.set({**(_metadados_atuais.get() or {}), **campos})
    try:
        yield
    finally:
        _metadados_atuais.reset(token)


def sessao_atual() -> str | None:
    """Id da sessão do contexto atual, ou `None` fora de uma sessão."""
    return _sessao_atual.get()


def cabecalhos_de_rastreio() -> dict[str, str]:
    """Cabeçalhos de sessão, tag e metadata do gateway para o contexto atual. Sem sessão, nenhum."""
    sessao = _sessao_atual.get()
    if not sessao:
        return {}
    cabecalhos = {"x-litellm-session-id": sessao}
    agente = _agente_atual.get()
    if agente:
        cabecalhos["x-litellm-tags"] = agente.lower()
    metadados = _metadados_atuais.get()
    if metadados:
        # ensure_ascii: o valor de um cabeçalho HTTP precisa caber em ASCII
        cabecalhos["x-litellm-spend-logs-metadata"] = json.dumps(
            metadados, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        )
    return cabecalhos


def cabecalhos_langsmith(agente: str | None = None) -> dict[str, str]:
    """`langsmith-trace` e `baggage` da execução do LangSmith em curso, para o trace atravessar o gateway.

    Com `agente`, cada nome ganha o prefixo `x-a2a-<agente>-`: o gateway só repassa ao agente
    os cabeçalhos com esse prefixo, e tira o prefixo antes de entregar.
    Fora de uma execução, ou com o LangSmith desligado, não há nada a propagar.
    """
    try:
        from langsmith.run_helpers import get_current_run_tree

        execucao = get_current_run_tree()
        if execucao is None:
            return {}
        cabecalhos = dict(execucao.to_headers())
    except (ImportError, AttributeError, ValueError):
        return {}
    nome_do_agente = (agente or "").strip().lower()
    if not nome_do_agente:
        return cabecalhos
    prefixo = f"x-a2a-{nome_do_agente}-"
    return {f"{prefixo}{nome}": valor for nome, valor in cabecalhos.items()}
