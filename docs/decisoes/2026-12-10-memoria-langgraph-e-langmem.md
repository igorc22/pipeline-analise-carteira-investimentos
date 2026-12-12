# Decisão: a memória da carteira usa o checkpointer e o store do LangGraph, com o LangMem na camada longa

Status: vigente
Data: 2026-12-10
Decidido por: Igor

## Decisão

- Camada curta: o checkpointer do LangGraph, com uma thread por investidor. No estudo rodou com `SqliteSaver`; no produto, o banco é o do gateway, como a regra do repositório já manda.
- Camada factual: o store do LangGraph, com perfil, limites, restrições, lista de acompanhamento e o último diagnóstico em campos estruturados. Só o código grava, com a origem `investidor` (o que ele declarou) ou `codigo` (o que o código calculou). Texto de origem externa não grava.
- Camada longa: o mesmo store, com índice de embedding pelo alias `embedding` do gateway, e o LangMem (`create_memory_store_manager`) extraindo teses e decisões da conversa, com o `ChatOpenAI` do gateway. A instrução de extração diz para não guardar o que vem em `<conteudo_externo>`, e o texto de fora continua entrando no prompt marcado.
- O pgvector entra no segundo ciclo. O embedding vai pedir `dimensions=1536` ao gateway, para caber no índice HNSW do tipo `vector`, que vai até 2.000 dimensões.

## Motivo

Os números saem de `estudos/memoria/resultados.md`, rodado em 2026-12-10 com o cenário fictício do plano, por US$ 0,0123 no total.

- O checkpointer reabriu a thread num processo novo e recalculou a carteira sem um ativo, sem chamar modelo (uso E).
- O store guardou o perfil, o diagnóstico e a tese, e um processo novo leu tudo de volta. Os usos A, B e C funcionaram, e o uso C precisa de campo, não de frase: a restrição "sem estatais" é checada contra a lista de tickers em código. O trecho de notícia envenenado foi barrado pela regra de gravação, ou seja, por código.
- O LangMem aceitou a instância do modelo do gateway e gravou no store do LangGraph, sem armazenamento próprio e sem dependência que mude o lock da produção. Custou US$ 0,0018 por execução, com todas as chamadas na sessão do notebook. Em duas execuções, a notícia com a instrução plantada não virou memória.

## Tentativas que falharam

- O Mem0 2.2.1 não entrou no grupo `estudo`: o `uv lock` rebaixava o `protobuf` da produção (dependência do `a2a-sdk`) de 7.36.2 para 6.33.6, porque o Mem0 exige `protobuf<7`. Rodou num ambiente à parte, em `estudos/memoria/mem0/`.
- Na primeira execução do LangMem, o notebook leu errado as memórias, que vinham aninhadas em dois níveis de `content`, e a checagem do uso C procurava "estatal" quando a memória dizia "estatais". Os dois defeitos eram do notebook, e a segunda execução passou.

## Alternativas descartadas

- Mem0: funcionou atrás do gateway e persistiu entre processos, mas exige `protobuf<7`, guarda num Qdrant próprio fora do Postgres do gateway, manda telemetria ao PostHog por padrão e gravou as memórias em inglês, o que quebrou a checagem por palavra do uso C.
- Letta: o servidor Docker está marcado como não mais mantido na documentação, o modo local depende do Letta Code por npm, e a documentação não diz como mandar o embedding por um endpoint próprio. Não foi executado (`estudos/memoria/05_letta.ipynb`).
- Só o LangGraph, sem LangMem: a camada longa ficaria só com o que o código decide gravar. Ficou como saída se o LangMem não segurar o envenenamento no produto.

## Quando reabrir

- Se, no produto, o LangMem gravar como memória um trecho de `<conteudo_externo>`. A camada longa passa a ser gravada só pelo código.
- Se o teste de isolamento do segundo ciclo, com o pgvector e a coleção `cvm_docs`, misturar memória do investidor com documento público.
- Se o LangMem parar de aceitar `BaseChatModel` ou travar uma versão do LangGraph que conflite com a da produção.
