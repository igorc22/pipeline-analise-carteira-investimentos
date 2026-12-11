"""Desliga o envio ao LangSmith antes de qualquer import do projeto.

Com LANGSMITH_TRACING=true no ambiente, os testes tentariam falar com a API do LangSmith, e o
pytest-socket barraria a conexão.
"""

import os

os.environ["LANGSMITH_TRACING"] = "false"
