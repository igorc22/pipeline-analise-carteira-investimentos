"""Cliente de LLM da carteira: o gateway LiteLLM é o único caminho, pelo alias de modelo.

Trocar de modelo é trocar o alias no gateway ou em CARTEIRA_LLM_ALIAS. O fallback e o retry de 429 e
5xx são do gateway, então aqui `max_retries=0`.
"""

import os

import httpx
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from fluxo_carteira.rastreio import cabecalhos_de_rastreio

URL_PADRAO = "http://localhost:4000"
ALIAS_PADRAO = "gemini-flash"
# O juiz do gateway (guardrails.yaml do litellm) só roda quando a chamada o pede: ligar guardrail a uma
# chave exige LiteLLM Enterprise. Por ora ele só registra o veredito, sem bloquear.
GUARDRAILS_DO_GATEWAY = ["juiz-de-recomendacao"]

# Sem a chave o ChatOpenAI nem nasce. Com o placeholder, o erro aparece só na primeira chamada ao gateway.
CHAVE_AUSENTE = "LITELLM_API_KEY-nao-configurada"

# Os padrões do SDK da OpenAI, repetidos porque um http_client próprio substitui os do SDK.
_TIMEOUT_OPENAI = httpx.Timeout(600.0, connect=5.0)


def _aplicar_rastreio_sincrono(requisicao: httpx.Request) -> None:
    requisicao.headers.update(cabecalhos_de_rastreio())


async def _aplicar_rastreio_assincrono(requisicao: httpx.Request) -> None:
    requisicao.headers.update(cabecalhos_de_rastreio())


def _criar_clientes_http(
    transporte_sincrono: httpx.BaseTransport | None = None,
    transporte_assincrono: httpx.AsyncBaseTransport | None = None,
) -> tuple[httpx.Client, httpx.AsyncClient]:
    """Par de clientes httpx que mandam os cabeçalhos de rastreio a cada requisição.

    O hook roda na requisição, e não em `default_headers`, porque a sessão muda de uma execução para outra.
    Os transportes só existem para os testes trocarem a rede por um falso.
    """
    sincrono = httpx.Client(
        follow_redirects=True,
        timeout=_TIMEOUT_OPENAI,
        transport=transporte_sincrono,
        event_hooks={"request": [_aplicar_rastreio_sincrono]},
    )
    assincrono = httpx.AsyncClient(
        follow_redirects=True,
        timeout=_TIMEOUT_OPENAI,
        transport=transporte_assincrono,
        event_hooks={"request": [_aplicar_rastreio_assincrono]},
    )
    return sincrono, assincrono


def criar_llm(alias: str | None = None) -> ChatOpenAI:
    """Único ponto que instancia o LLM. Lê LITELLM_BASE_URL, LITELLM_API_KEY e CARTEIRA_LLM_ALIAS na hora."""
    url_base = os.getenv("LITELLM_BASE_URL", URL_PADRAO).rstrip("/")
    sincrono, assincrono = _criar_clientes_http()
    return ChatOpenAI(
        model=alias or os.getenv("CARTEIRA_LLM_ALIAS", ALIAS_PADRAO),
        base_url=f"{url_base}/v1",
        api_key=os.getenv("LITELLM_API_KEY") or CHAVE_AUSENTE,
        max_retries=0,
        # None = padrão do modelo: o gateway e o provedor recomendam não mexer na temperatura.
        temperature=None,
        http_client=sincrono,
        http_async_client=assincrono,
        extra_body={"guardrails": GUARDRAILS_DO_GATEWAY},
    )


def criar_embeddings(dimensoes: int = 1536) -> OpenAIEmbeddings:
    """Embeddings do alias `embedding` pelo gateway, com a mesma regra de retry e rastreio do LLM."""
    url_base = os.getenv("LITELLM_BASE_URL", URL_PADRAO).rstrip("/")
    sincrono, assincrono = _criar_clientes_http()
    return OpenAIEmbeddings(
        model="embedding",
        dimensions=dimensoes,
        base_url=f"{url_base}/v1",
        api_key=os.getenv("LITELLM_API_KEY") or CHAVE_AUSENTE,
        max_retries=0,
        # Texto cru: o tokenizador do SDK não conhece o modelo que o gateway roteia.
        check_embedding_ctx_length=False,
        http_client=sincrono,
        http_async_client=assincrono,
    )
