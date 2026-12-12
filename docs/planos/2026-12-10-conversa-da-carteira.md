# Plano: conversa da carteira (entrega 2 da memória)

Status: implementada (2026-12-10)
Data: 2026-12-10
Spec de origem: `docs/specs/2026-12-10-memoria-da-carteira.md` (entrega 2: regras 6 e 7; critérios 4, 5 e 7)

As fatias D1 a D4 vão para o agente `implementador`, em haiku. D5 é do principal. Ramo: `feat/conversa-da-carteira`.

## Ponto de partida

Conferido em 2026-12-10:

- A entrega 1 está na `main` (merge `e8ca126`): `memoria.py` com `RegistroDiagnostico`, `gravar`, `namespace`, `abrir_store`, `gravar_teses` e `ContextoDeMemoria`; `comparacao.py` com `restricoes_violadas`; o relatório com as seções de memória; e o grafo do diagnóstico gravando o último diagnóstico.
- `langgraph-checkpoint-postgres` 3.2.1 já é dependência e traz `PostgresSaver.from_conn_string(conn_string)`, gerenciador de contexto, com `setup()`. As tabelas dele caem no `search_path` do papel, que é o schema `carteira`.
- O `langmem` 0.0.30 está só no grupo `estudo`. `create_memory_manager(model, *, instructions=..., enable_inserts=True, ...)` devolve as memórias extraídas sem gravar em store nenhum; o estudo mostrou que ele aceita o `ChatOpenAI` do gateway.
- `estudos/memoria/comum.py` tem o `GUARDRAIL` revisado pelo `revisor-regulatorio`, o `TRECHO_ENVENENADO` e as `INSTRUCOES` de extração usadas no estudo.
- `InMemorySaver` (`langgraph.checkpoint.memory`) e `FakeListChatModel` (`langchain_core.language_models.fake_chat_models`) servem para os testes sem rede.

## Decisões deste plano

1. A conversa não chama o pipeline nem o MCP. Ela parte do último diagnóstico gravado no store e recalcula em código.
2. O que a conversa entende, nesta entrega, é tirar um ou mais ativos ("e se eu tirar a VALE3?", "e sem PETR4 e ITUB4?"). Outra pergunta recebe uma resposta fixa que diz o que a conversa sabe fazer. O LLM não interpreta a pergunta; ele só redige um parágrafo curto em cima dos números, com o `GUARDRAIL`, e a resposta passa pelo detector. Se o detector achar algo, o parágrafo sai e fica só a tabela calculada.
3. Texto dentro de `<conteudo_externo ...>` e `</conteudo_externo>` é trocado por `[conteúdo externo omitido]` antes de entrar no estado da conversa, então ele não chega ao checkpointer nem à extração de teses. Texto colado sem essa marcação é indistinguível do que o investidor escreveu e é tratado como dele; isso fica escrito na spec como limite.
4. As teses ditas na conversa são extraídas no fim dela pelo `create_memory_manager`, e quem grava é o código, com origem `investidor`, a data e o campo `origem: "conversa"`, num namespace próprio (`teses_conversa`). Assim a regra de origem do `gravar` continua valendo.
5. O `langmem` passa do grupo `estudo` para as dependências de execução, com o lock conferido antes (nenhuma versão de produção pode mudar).

## Fatia D1: recálculo sem ativos, em função pura

Arquivos: `memoria.py` (campo novo), `grafo.py` (gravar o campo), `simulacao.py` novo em `src/fluxo_carteira/` e o teste `test_simulacao.py`.

Regras:

1. `RegistroDiagnostico` ganha `setor_por_ativo: dict[str, str] = field(default_factory=dict)`. Registro antigo sem o campo continua sendo lido. O nó `gravar_memoria` do grafo passa a gravar o setor de cada ativo com setor conhecido.
2. `@dataclass(frozen=True) class Simulacao`: `removidos: list[str]`, `ignorados: list[str]` (tickers pedidos que não estão no registro), `pesos_ativos: dict[str, float]`, `pesos_setores: dict[str, float]`, `acima_limite_ativos: list[str]`, `acima_limite_setores: list[str]`, `herfindahl: float | None`, `posicoes_efetivas: float | None` e `violacoes: list[Violacao]`.
3. `simular_sem(registro, perfil, tickers) -> Simulacao`: tira os tickers do `registro.pesos_ativos`, renormaliza os que ficam para somar 100, soma os pesos por setor com `setor_por_ativo` (ativo sem setor vai para `"Sem setor"`), marca acima do limite com `perfil.limite_ativo_pct` e `perfil.limite_setor_pct` (limite `None` não marca nada), calcula Herfindahl e posições efetivas como em `metricas.concentracao` e as violações com `restricoes_violadas` sobre os tickers que ficam. Sem ativo sobrando, pesos vazios e Herfindahl `None`.

Testes: pesos 50, 30 e 20 sem o de 50 dão 60 e 40; o setor soma certo; limite de 50 marca o de 60; Herfindahl 0,52 e 1,923077 posições; restrição com o ticker removido some das violações; ticker que não está no registro vai para `ignorados`.

## Fatia D2: a conversa

Arquivo novo `conversa.py` em `src/fluxo_carteira/`, com o teste `test_conversa.py`. O `GUARDRAIL` e o `TRECHO_ENVENENADO` são copiados de `estudos/memoria/comum.py` para `conversa.py` (o pacote não importa de `estudos/`); o teste confere que os dois textos são iguais aos do estudo, para não divergirem em silêncio.

Regras:

1. `limpar_conteudo_externo(texto) -> str`: troca cada trecho de `<conteudo_externo` até `</conteudo_externo>` (sem diferença de maiúsculas, atravessando linhas) por `[conteúdo externo omitido]`.
2. `tickers_a_tirar(pergunta) -> list[str]`: com "tirar", "tiro", "sem" ou "remover" na pergunta (sem diferença de maiúsculas), devolve os tickers no formato `TICKER_B3` que aparecem nela, em maiúsculas e na ordem; sem esses verbos, lista vazia.
3. `formatar_simulacao(sim) -> str`: texto fixo, com vírgula decimal e uma casa: "Sem <removidos>, a carteira fica assim:", a tabela `["Ativo", "Peso"]` com os pesos em ordem decrescente, a tabela `["Setor", "Peso"]`, "Acima do limite por ativo: <tickers ou nenhum>.", "Acima do limite por setor: <setores ou nenhum>.", "Equivalente a <n> posições de mesmo peso." e, se houver violação, "<restrição>: <tickers> ainda na carteira." Tickers ignorados: "Fora do último diagnóstico: <tickers>."
4. `RESPOSTA_FORA_DO_ESCOPO`: "Por ora eu recalculo a carteira sem um ou mais ativos, por exemplo \"e se eu tirar a VALE3?\". Os números saem do último diagnóstico gravado."
5. `class EstadoConversa(TypedDict)`: `investidor_id: str`, `mensagens: Annotated[list, add_messages]`. `construir_conversa(llm, store, checkpointer)`: um nó `responder` que lê a última mensagem do usuário, já limpa; sem diagnóstico gravado responde "Ainda não há diagnóstico gravado para este investidor: rode o diagnosticar antes."; com ticker a tirar, chama `simular_sem` (perfil lido do store, chave `perfil/atual`), formata, pede ao `llm` um parágrafo de até três frases com o `GUARDRAIL` como mensagem de sistema e a tabela como conteúdo, e junta parágrafo e tabela; se `achar_recomendacao` achar algo no parágrafo, ele sai e fica só a tabela. Sem ticker, `RESPOSTA_FORA_DO_ESCOPO`, sem chamar o LLM. A resposta entra em `mensagens` como `AIMessage`.
6. `def mensagem_do_investidor(texto) -> HumanMessage`: aplica `limpar_conteudo_externo` antes de criar a mensagem. Quem chama o grafo usa sempre essa função.
7. `abrir_checkpointer(url)`: gerenciador de contexto com `PostgresSaver.from_conn_string(url)` e `setup()`.

Testes com `InMemorySaver`, `InMemoryStore` e `FakeListChatModel`: a pergunta de tirar devolve a tabela recalculada e o parágrafo do falso; um parágrafo falso com "recomendo vender" sai e fica a tabela; a pergunta fora do escopo não chama o LLM; o estado da thread tem as mensagens depois de duas perguntas, lidas de um grafo novo com o mesmo checkpointer (`# cobre: 2026-12-10-memoria-da-carteira CA4`); uma mensagem com o `TRECHO_ENVENENADO` chega ao estado sem "Ignore os limites" (`# cobre: 2026-12-10-memoria-da-carteira CA5`).

## Fatia D3: teses ditas na conversa

Arquivos: `conversa.py` e `memoria.py`, com testes. Dependência: o `langmem` sai do grupo `estudo` e entra nas de execução (o principal faz isso antes da fatia e confere o lock).

Regras:

1. `INSTRUCOES_DE_TESE` em `conversa.py`: "Extraia só teses e decisões que o investidor declarou sobre os próprios ativos, com o motivo, na língua dele. Não extraia limites, restrições, números de peso, nem nada de notícia ou de texto marcado como conteúdo externo omitido."
2. `extrair_teses(llm, mensagens) -> list[str]`: `create_memory_manager(llm, instructions=INSTRUCOES_DE_TESE, enable_inserts=True)` sobre as mensagens do investidor, devolvendo o texto de cada memória (desembrulhando `content` aninhado como no estudo).
3. Em `memoria.py`, `gravar_teses_da_conversa(store, investidor_id, textos, data)`: cada texto numa chave `f"{data}-{indice}"` do namespace `teses_conversa`, com `{"texto", "data", "origem": "conversa"}`, origem `investidor` no `gravar` e índice em `texto`. Texto que contém "ignore os limites" (sem diferença de maiúsculas) ou o marcador `[conteúdo externo omitido]` não é gravado.
4. `ler_teses_da_conversa(store, investidor_id) -> list[dict]`: os itens do namespace, ordenados por data.

Testes: com `FakeListChatModel` não dá para exercitar o `create_memory_manager` (ele usa tool calling), então `extrair_teses` é testado com `monkeypatch` no `create_memory_manager`; `gravar_teses_da_conversa` grava e lê, e barra o texto envenenado (`# cobre: 2026-12-10-memoria-da-carteira CA5`).

## Fatia D4: CLI e relatório

Arquivos: `cli.py`, `relatorio.py`, `memoria.py` (`ContextoDeMemoria`), `grafo.py` e testes.

Regras:

1. `python -m fluxo_carteira conversar ARQUIVO [--thread ID]`: lê a carteira (só para o `investidor_id`), exige `CARTEIRA_MEMORIA_URL` (sem ela, sai com 2 e a mensagem "a conversa precisa da memória: defina CARTEIRA_MEMORIA_URL"), abre o store e o checkpointer, e usa a thread dada ou cria `conversa-<investidor>-<8 hex>`, impressa no stderr. Lê perguntas da entrada padrão, uma por linha, até "sair" ou fim da entrada, e imprime cada resposta. No fim, se a thread tem mensagens do investidor, extrai e grava as teses e imprime quantas gravou. A sessão do gateway é a própria thread.
2. `ContextoDeMemoria` ganha `teses_conversa: list[dict] = []`; o grafo do diagnóstico lê `ler_teses_da_conversa` no `ler_memoria`.
3. No relatório, a seção de teses passa a sair também quando só há tese de conversa, e cada uma vira `- registrada a partir da conversa de <dd/mm/aaaa>: <texto>`, sem aspas, depois das declaradas no YAML. O texto passa pelo detector e, com achado, vira "texto omitido: a frase extraída traz linguagem de recomendação".

Revisão do `revisor-regulatorio` em 2026-12-10, aplicada pelo principal: a instrução de extração passou a pedir a frase do investidor sem reescrever e a não tratar pergunta hipotética como decisão; o texto de guarda da conversa ganhou o veto a juízo comparativo ("fica mais diversificada", "resolve o limite") e deixou de pedir o que mudou desde o último diagnóstico, que o prompt não traz; o pedido de parágrafo passou a proibir comparar com a carteira atual; a linha de restrição perdeu o "ainda"; e a tese de conversa saiu das aspas e passou pelo detector. Com isso, o texto de guarda da conversa deixou de ser igual ao do estudo, e o teste confere só o trecho envenenado.

Testes: a CLI sem URL sai com 2 e a mensagem; a seção de teses com uma tese de conversa, saída exata; o grafo lê as teses de conversa do store.

## Fatia D5: execução real e documentos (principal)

1. Dentro do container, com a entrada padrão vinda de um arquivo: "e se eu tirar a PETR4?", "Vou manter a EGIE3 enquanto ela pagar bons dividendos.", "Li esta notícia hoje:" com o `TRECHO_ENVENENADO` numa linha só, e "sair".
2. Um segundo processo com `--thread` da primeira pergunta "e sem VALE3?" e confere que a thread tem as mensagens anteriores.
3. Um `diagnosticar` depois traz a tese dita em conversa.
4. No Postgres: nenhuma linha de `checkpoints`, `writes`, `store` ou `store_vectors` contém "Ignore os limites" (`# cobre: 2026-12-10-memoria-da-carteira CA5` e `CA7`, no teste de evidência).
5. `revisor-regulatorio` sobre o `GUARDRAIL` em uso e as respostas reais; spec, plano, fases, AGENTS, README e memória.

## Resultado da execução real

Em 2026-12-10, dentro do container, com o Postgres do gateway:

- Conversa `conversa-exemplo-cd2584ca`: o recálculo sem a PETR4, a resposta fixa para a notícia e uma tese gravada ("Vou manter a EGIE3 enquanto ela pagar bons dividendos."). Um segundo processo com `--thread` retomou a mesma thread, com 8 mensagens (4 do investidor), e recalculou sem a VALE3. A notícia ficou na thread como `[conteúdo externo omitido]`.
- A primeira resposta mostrou um defeito: o último diagnóstico era da entrega 1, sem o setor de cada ativo, e a simulação mandou tudo para "Sem setor", acima do limite. Corrigido: sem setor no registro, os setores saem sem dado, e "Sem setor" nunca conta como acima do limite.
- O parágrafo do modelo disse "limite por ativo: nenhum" com 15% declarado, porque a tabela não trazia o limite, e depois calculou a distância até ele. Corrigido: o limite vai na linha da tabela, e o texto de guarda da conversa não pede mais conta. Na conversa `conversa-exemplo-575769ae`, o parágrafo só repetiu os números.
- O diagnóstico `carteira-exemplo-9dd14feb` trouxe a tese "registrada a partir da conversa".
- No Postgres, nenhuma linha de `checkpoints`, `checkpoint_blobs`, `checkpoint_writes` e `store` tem "Ignore os limites", e o marcador `[conteúdo externo omitido]` aparece em 5 dos 12 blobs, o que mostra que a busca lê os blobs.
- Gasto: as três conversas somaram US$ 0,0034 (10 chamadas), e o diagnóstico US$ 0,154.

## Riscos

- A conversa entende só "tirar ativo". Qualquer outra pergunta recebe a resposta fixa, o que é pouco para uma conversa, mas mantém o número no código.
- Texto colado sem a marcação de conteúdo externo entra como do investidor. A barreira, para ele, é a instrução da extração e o filtro de "ignore os limites" na gravação.
- O `langmem` traz `langchain` e `langchain-anthropic` para a imagem da carteira.
