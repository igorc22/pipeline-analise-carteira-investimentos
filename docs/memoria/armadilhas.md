# Armadilhas

- O `Path.read_text` do Python 3.12 não aceita o argumento `newline`. Para ler CSV sem converter quebra de linha, use `open(caminho, newline="")`. Origem: sessão de setup do repositório, 2026-11-16.
- O `--disable-socket` do `pytest-socket` derruba todo teste assíncrono no Windows, porque o event loop do asyncio abre um par de sockets locais ao iniciar. A saída é `--allow-hosts=127.0.0.1,::1`, já no `pyproject.toml`. Origem: `pyproject.toml`.
- Dentro do container, `LITELLM_BASE_URL` precisa ser `http://litellm:4000`, e fora dele `http://localhost:4000`. O compose sobrescreve o valor do `.env` para isso. Origem: `docker-compose.yml`.
- O `docker compose` exige a rede externa `agentes-net`, criada uma vez com `docker network create agentes-net`. Sem ela, o compose falha ao subir. Origem: `docker-compose.yml`.
- O `init` do Postgres do gateway só roda com o volume vazio, e recriar o volume apaga chaves, gastos e cadastros. Papel e schema novos entram por script em `postgres/migracoes/`, rodado à mão. Origem: `litellm`, `postgres/migracoes/02-carteira-memoria.sql`.
- Texto afirmado sobre um vizinho envelhece. Em 2026-12-07 o `AGENTS.md` dizia que o MCP B3 não devolvia o setor e que o destino era o `pipeline-b3`, e os dois estavam errados. Antes de escrever um fato sobre outro projeto, confira o código dele. Origem: skill `conferir-vizinho`.
- No Windows, `jupyter execute --inplace` sem `PYTHONUTF8=1` grava as fontes do notebook com o acento corrompido (`não` vira `nÃ£o`). O `tests/harness/test_notebooks.py` barra isso. Origem: estudo de memória, 2026-12-10.
- O `mem0ai` 2.2.1 exige `protobuf<7`, e no lock principal isso rebaixa o `protobuf` da produção, que chega pelo `a2a-sdk`. Por isso o Mem0 roda em `estudos/memoria/mem0/`, com lock próprio. Origem: `uv lock` em 2026-12-10.
- Pedir ao modelo um número que não está no prompt faz ele calcular. O texto de guarda da conversa pedia "quantos pontos acima ou abaixo do limite" sem a tabela trazer a distância, e o modelo calculou "0,5% abaixo". Todo número que o texto pede tem de estar no prompt. Origem: execução real de 2026-12-10, `docs/planos/2026-12-10-conversa-da-carteira.md`.
