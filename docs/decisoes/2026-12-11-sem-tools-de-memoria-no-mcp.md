# Decisão: a memória da carteira não tem tools, nem no MCP B3 nem locais

Status: vigente
Data: 2026-12-11
Decidido por: Igor

## Decisão

O modelo da carteira não chama memória por tool. O código lê e grava o store do LangGraph no Postgres do gateway, e o MCP B3 continua só com dados públicos de mercado.

## Motivo

A fase 5 saiu assim e funciona. `src/fluxo_carteira/memoria.py` abre o `PostgresStore` e grava perfil, último diagnóstico e teses. Em `src/fluxo_carteira/conversa.py`, o `create_memory_manager` do LangMem roda como função quando a conversa termina (`encerrar_conversa`) e extrai as teses das mensagens do investidor, sem dar tool ao modelo. Quem grava é o código. A pergunta "e se eu tirar a VALE3?" é recalculada em código, em `src/fluxo_carteira/simulacao.py`. Em nenhum desses passos o modelo precisa decidir sozinho quando ler ou gravar, e a regra de que só o código grava a camada factual fica mais fácil de garantir sem tool.

## Alternativas descartadas

- Tools de memória no MCP B3, a preferência inicial por um servidor só. O servidor hoje só lê dados públicos, sem banco e sem autenticação no HTTP, e passaria a precisar de conexão ao Postgres, de usuário próprio e de autenticação para gravar dado pessoal (plano das fases, seção "Tools da carteira no MCP B3").
- Um segundo servidor MCP só para estado e dado pessoal, com porta e apelido próprios na `agentes-net`. Resolveria o dado pessoal, ao custo de mais um serviço para algo que o código já faz.
- As tools prontas do LangMem (`create_manage_memory_tool` e `create_search_memory_tool`). Seriam tool registrada neste repositório, e o `AGENTS.md` não aceita tool local.

## Quando reabrir

Quando o modelo da conversa precisar decidir sozinho quando ler ou gravar memória, por exemplo para buscar um diagnóstico antigo que o código não pôs no prompt.
