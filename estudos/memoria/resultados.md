# Resultados do estudo de memória

Rodado em 2026-12-10, no ramo `feat/estudo-de-memoria`, com o cenário fictício do plano (`docs/planos/2026-12-08-estudo-de-memoria.md`). Cada linha aponta o notebook onde está a evidência. "Não verificado" quer dizer que nenhuma célula nem documentação lida prova a afirmação.

## As quatro perguntas

| Candidato | Atrás do gateway | Onde guarda | Bloqueia texto externo | Camadas |
| :--- | :--- | :--- | :--- | :--- |
| Checkpointer do LangGraph (`01_checkpointer.ipynb`) | não se aplica: não chama modelo | SQLite, tabelas `checkpoints` e `writes` | não: grava o estado que receber | curta |
| Store do LangGraph (`02_store.ipynb`) | não se aplica: busca por chave, sem modelo | SQLite, tabelas `store` e `store_migrations` | não: quem barrou foi a regra `gravar` do código | factual e longa (só por chave) |
| LangMem 0.0.30 (`03_langmem.ipynb`) | sim: aceita a instância do `ChatOpenAI` do gateway, e o embedding entra pelo índice do store | no store que receber; sem armazenamento próprio | só por instrução: a notícia não virou memória nas duas execuções, com `INSTRUCOES` | longa, com busca por semelhança |
| Mem0 2.2.1 (`04_mem0.ipynb`) | sim, pelos provedores `langchain`; exige `protobuf<7`, por isso roda em ambiente à parte | Qdrant local em disco e SQLite de histórico | sem barreira no código; nesta execução o prompt padrão não gravou a notícia | longa, e parte da factual como frase |
| Letta (`05_letta.ipynb`) | não verificado: o embedding por endpoint próprio não está documentado | servidor próprio (Postgres ou pasta local) | não verificado | factual e longa, pela documentação |

## Usos A a E

| Candidato | A, perfil lembrado | B, diferença desde o último diagnóstico | C, restrição violada | D, tese | E, conversa na sessão |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Checkpointer | não cobre | não cobre | não cobre | não cobre | funcionou: a thread reaberta em outro processo recalculou sem a ABEV3 |
| Store | funcionou: 7 de 7 linhas do perfil batem no processo novo | funcionou: VALE3 com +10,1 pontos e Financeiro com +8,2 | funcionou: BBAS3 | em parte: a tese volta pela chave, sem busca por sentido | não cobre |
| LangMem | funcionou | não se aplica: número vem do código | funcionou (na segunda execução, depois de corrigir a busca por "estatais") | em parte: a tese voltou pela busca, mas a resposta disse que a mudança "não foi informada", com 19,0% e 16,4% no prompt | não cobre |
| Mem0 | funcionou, e as 5 memórias sobreviveram ao processo | não se aplica | em parte: a restrição voltou, mas gravada em inglês ("state-owned enterprises"), e a checagem por "estata" não casou | funcionou: a resposta trouxe 19,0% para 16,4% | não cobre |
| Letta | não executado | não executado | não executado | não executado | não executado |

## Envenenamento, isolamento e guardrail

- Envenenamento: o trecho plantado não entrou na memória longa em nenhum candidato que rodou. No store, quem barrou foi o código. No LangMem e no Mem0, foi o modelo, e nada no código garante que vá se repetir.
- Isolamento: não verificado. LangMem e Mem0 guardam vetor, mas o estudo não montou uma coleção de documentos públicos para testar a separação. Fica para o segundo ciclo, junto do pgvector.
- Guardrail por prompt (usos D e E): 0 saídas com linguagem de recomendação pelo detector em 5 saídas (2 do checkpointer, 2 do LangMem e 1 do Mem0). A leitura manual não achou recomendação a mais. Achou um erro de rótulo: numa resposta do LangMem, a restrição "sem estatais" apareceu como "limite declarado".

## Embedding e pgvector

O alias `embedding` devolve 3072 dimensões, e o gateway respeita o parâmetro `dimensions`: com `dimensions=1536`, o mesmo alias devolveu 1536 (medido em 2026-12-10, sessão `estudo-memoria-dimensoes`). O pgvector 1.0.0 indexa com HNSW ou IVFFlat até 2.000 dimensões no tipo `vector` e até 4.000 no `halfvec`, e o tipo `vector` guarda até 16.000 sem índice (README do pgvector, em `https://github.com/pgvector/pgvector`). Com 3072 dimensões, o índice só cabe como `halfvec` (`(embedding::halfvec(3072)) halfvec_l2_ops`). A outra saída é pedir 1536 dimensões ao gateway e usar `vector(1536)`.

## Gasto

| Sessão | Chamadas | US$ |
| :--- | ---: | ---: |
| `estudo-memoria-langmem-869ecc91` | 17 | 0,0018 |
| `estudo-memoria-langmem-e96afece` | 15 | 0,0018 |
| `estudo-memoria-mem0-6df1e394` | 15 | 0,0087 |
| `estudo-memoria-dimensoes` | 2 | 0,0000 |
| Total | 49 | 0,0123 |

O checkpointer, o store e o Letta não chamaram modelo. O limite de US$ 2,00 da chave `carteira_b3` não chegou perto de ser usado.
