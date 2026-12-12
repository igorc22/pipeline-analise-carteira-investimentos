# syntax=docker/dockerfile:1
# Imagem do fluxo de carteira. Uso: docker compose run --rm carteira.
# As chaves vêm do .env em tempo de execução, nunca da imagem.

ARG PYTHON_VERSION=3.12

# --- builder: monta o .venv com o uv --------------------------------------------------------------
FROM python:${PYTHON_VERSION}-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.11.12 /uv /bin/uv

# Bytecode compilado no build, cópia em vez de link (o cache é um mount e não existe no estágio
# final) e o Python da imagem, sem baixar outro.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app

# Só as dependências, antes do código: mexer no código não reinstala nada. O grupo dev fica de fora.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --frozen --no-install-project --no-default-groups

# --- runtime: o .venv e o código, sem o uv --------------------------------------------------------
FROM python:${PYTHON_VERSION}-slim AS runtime

# Usuário sem privilégio, com home para as bibliotecas que gravam cache em ~/.cache
RUN groupadd --system app && useradd --system --gid app --create-home app

WORKDIR /app

# O pacote não é instalado no .venv: o PYTHONPATH aponta para o src copiado
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1

COPY --from=builder --chown=app:app /app/.venv /app/.venv
COPY --chown=app:app src ./src
COPY --chown=app:app dashboard ./dashboard

USER app

# Sem argumento, o container confere se alcança o gateway. O painel troca o comando no compose.
CMD ["python", "-m", "fluxo_carteira"]
