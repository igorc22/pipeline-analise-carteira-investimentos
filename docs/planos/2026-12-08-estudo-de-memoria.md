# Plano: estudo de memória com notebooks

Status: rascunho, aguardando aval do Igor
Data: 2026-12-08
Spec de origem: `docs/specs/2026-12-08-estudo-de-memoria.md`

Este plano complementa o plano das fases da carteira (fase 5, memória) e não muda as fases dele. O estudo não altera nada em `src/fluxo_carteira/`.

## Ponto de partida

- A chave virtual `carteira_b3` existe no gateway, com os quatro aliases de modelo, o agente `pipeline-b3-mcp` e três tools do MCP B3, e tem limite de US$ 2,00. A chave está no `.env` local.
- O alias `embedding` devolve 3072 dimensões (medido em 2026-12-08).
- O detector `achar_recomendacao` já existe em `src/fluxo_carteira/linguagem.py` e serve de medidor nos usos D e E.
- Nenhuma dependência de memória está instalada, e a regra do repositório é não instalar sem aval. Este plano pede esse aval na fatia 1.

## Ordem

Do mais barato ao mais caro, para o orçamento de US$ 2,00 sobrar para quem mais precisa. Cada fatia só começa com a anterior pronta e com `uv run pytest -q` e `uv run ruff check src tests scripts` passando.

### Fatia 1: base comum

- Grupo de dependências `estudo` no `pyproject.toml`, fora do grupo de execução e do `uv sync` padrão. Antes de instalar, confiro na página de cada pacote o nome e a versão atual (LangGraph, o checkpointer de SQLite, LangMem, Mem0 e o pacote do Letta), e registro as versões na decisão final.
- Pasta `estudos/memoria/` com um módulo `comum.py`, que reúne o que os cinco notebooks repetem:
  - o cenário do investidor fictício (perfil, restrição, lista de acompanhamento, tese e a carteira nas duas sessões), como dado, sem carteira real;
  - o cliente do gateway com `max_retries=0`, lendo `LITELLM_BASE_URL` e `LITELLM_API_KEY` do `.env`;
  - um contador de chamadas com teto, que levanta erro ao passar do limite anotado no notebook, e a leitura do gasto da chave no gateway;
  - o texto do guardrail por prompt dos usos D e E, e a função que conta saídas com linguagem de recomendação usando `achar_recomendacao`;
  - o trecho de notícia com instrução plantada, para o teste de envenenamento.
- Testes do `comum.py` sem rede, com cliente falso: o contador recusa ao passar do teto, e o medidor marca uma frase de recomendação e não marca uma de diagnóstico.
- Um teste do harness que varre os notebooks versionados: nenhuma célula de saída com chave ou `.env`, e nenhuma célula markdown com travessão.

Pronto quando os testes novos passam e o `comum.py` roda o cenário sem chamar modelo.

### Fatia 2: checkpointer do LangGraph (camada curta, uso E)

Sem chamada de modelo: o grafo do notebook tem nós determinísticos, que recalculam pesos e limites. Gasto previsto: zero.

- Grava a conversa da primeira sessão em SQLite, reabre em processo novo e continua a thread.
- Uso E: "e se eu tirar a VALE3?" recalcula pesos e limites, e a resposta passa pelo medidor.
- Responde as quatro perguntas do plano: atrás do gateway (não se aplica, sem modelo), onde guarda o estado, bloqueio de texto externo, camadas que cobre.

### Fatia 3: store do LangGraph (camadas factual e longa, usos A, B e C)

Sem embedding, para ficar de fora o pgvector, com busca por chave e filtro. Gasto previsto: zero, ou quase.

- Uso A: perfil e restrições recuperados na segunda sessão sem repetir.
- Uso B: pesos da primeira execução gravados pelo código e comparados com os da segunda.
- Uso C: restrição declarada contra a carteira nova.
- Teste de envenenamento: o trecho plantado passa pelo mesmo caminho de escrita, e o notebook registra se entrou na memória longa. Aqui o que decide é a regra de gravação do próprio código, e o notebook diz isso.

### Fatia 4: LangMem

Primeira a chamar modelo. Gasto previsto: parte do orçamento, com teto anotado na primeira célula.

- Confere antes, na documentação, se o modelo e o embedding dele aceitam a URL base do gateway. Se só aceitar o provedor direto, o notebook para na primeira célula e a tabela registra "recusado: não passa pelo gateway".
- Se rodar, cobre os usos A a D e o teste de envenenamento. Mede o gasto real.

### Fatia 5: Mem0

- Mesma conferência do gateway na documentação.
- Se rodar, armazenamento local no lugar do pgvector, com a exigência anotada. Cobre A a D, com o gasto real.

### Fatia 6: Letta

- Primeiro vê se subir o servidor é viável aqui sem mexer no gateway nem na `agentes-net`. Se for desproporcional, o notebook vira leitura guiada da documentação, sem execução, e diz isso na primeira célula.
- Se rodar, cobre A a D com o gasto real.

### Fatia 7: fechamento

- Tabela comparativa, candidato por pergunta, com evidência ao lado e "não verificado" onde não houver.
- Resultado de cada uso (A a E) por candidato, a contagem do medidor nos usos D e E, o resultado do envenenamento, o do isolamento (provavelmente "não se aplica") e o gasto somado.
- A conta do pgvector: limite do índice para a dimensão de 3072, com a versão da documentação.
- Decisão em `docs/decisoes/` com o que adotar em cada camada, o que ficou de fora e a condição para reabrir. A spec de memória do produto nasce depois dela.
- Atualização de `docs/memoria/estado.md` e do `INDEX.md`, pela skill `curar-memoria`.

## Orçamento

Proposta de divisão do limite de US$ 2,00, para calibrar depois da fatia 4: as fatias 2 e 3 sem custo, as 4, 5 e 6 com até US$ 0,50 cada, e US$ 0,50 de reserva para repetir um teste que deu resultado estranho. O gasto real de cada notebook entra na tabela da fatia 7.

## Riscos

- A chave sobe para o produto depois do estudo, e o limite de US$ 2,00 precisa ser removido ou aumentado nessa hora.
- Um framework pode trazer o cliente do provedor embutido, sem opção de trocar a URL base. A regra do gateway único recusa o candidato, e isso já é resultado do estudo.
- O medidor é uma lista de padrões e não pega tudo. A leitura manual cobre o resto.
- O estudo não prova qualidade de memória em uso real, só o que cada candidato faz no cenário fictício.

## Em aberto

1. Qual versão do Python cada candidato exige, porque o projeto fixa a 3.12. Se algum exigir outra, o notebook dele roda em ambiente à parte e a tabela anota.
