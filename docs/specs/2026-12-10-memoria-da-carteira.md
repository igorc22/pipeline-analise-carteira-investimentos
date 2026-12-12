# Spec: memória da carteira em três camadas

Status: aprovada (aval do Igor em 2026-12-10); entrega 1 implementada em 2026-12-10
Data: 2026-12-10
Plano: a escrever depois do aval, em `docs/planos/`

## Problema

Cada `diagnosticar` começa do zero. O relatório não sabe o que o investidor declarou além dos dois limites do YAML, não compara com o diagnóstico anterior e não lembra por que ele tem cada ação. Também não há como perguntar sobre o diagnóstico que acabou de sair sem rodar as 12 análises de novo, que custam cerca de US$ 0,18.

## Objetivo

Dar à carteira as três camadas de memória decididas em `docs/decisoes/2026-12-10-memoria-langgraph-e-langmem.md`, cada uma com um papel:

- Curta, pelo checkpointer do LangGraph: a conversa sobre o diagnóstico que acabou de sair, numa thread por conversa.
- Factual, pelo store do LangGraph, gravada só pelo código: o perfil declarado e o último diagnóstico calculado, em campos.
- Longa, pelo mesmo store com índice de embedding e o LangMem: teses e decisões que o investidor disse em texto livre, achadas por sentido.

## Fora do escopo

- Alocação-alvo. Fica para a spec dela, que ainda não existe.
- Qualquer frase que diga o que fazer com o que foi lembrado. A memória descreve e compara, como o resto do diagnóstico.
- Gravar texto de notícia, de página web ou do relatório do pipeline em qualquer camada.
- O `/memory` do proxy e a coleção `cvm_docs` do RAG.
- Usar o LangMem para o perfil. O estudo mostrou que a extração por modelo varia entre execuções (7 memórias numa, 5 na outra, com a mesma mensagem), e limite e restrição são regra objetiva.

## Regras de negócio

1. Perfil (factual). O YAML da carteira ganha campos opcionais: `horizonte_anos`, `restricoes` (cada uma com `nome` e a lista de `tickers` que ela exclui, por exemplo `sem estatais` com BBAS3, PETR4 e CMIG4), `acompanhamento` (tickers) e `teses` (cada uma com `ticker`, `texto` e, opcional, `indicador`). O código grava o perfil no store a cada `diagnosticar`, com origem `investidor`. O MCP B3 não classifica controle estatal, por isso a restrição traz os tickers que o próprio investidor declarou.
2. Último diagnóstico (factual). Ao fim de cada `diagnosticar`, o código grava no store a data, a sessão do gateway, o peso de cada ativo e de cada setor e os números da seção de concentração e risco, com origem `codigo`. O relatório, a análise do pipeline e os avisos não são gravados.
3. Diferença desde o último diagnóstico. Com um diagnóstico anterior gravado, o relatório ganha uma seção com o peso de cada ativo e de cada setor antes e agora, a diferença em pontos e as posições que entraram e saíram. Sem diagnóstico anterior, a seção diz que este é o primeiro.
4. Restrições declaradas. O relatório lista cada restrição e as posições que a violam, comparando os tickers da carteira com os da restrição, em código.
5. Teses (longa). Cada tese declarada no YAML é gravada pelo código na camada longa, com embedding. Ao lado de cada posição que tem tese, o relatório mostra o texto da tese como o investidor declarou e, quando o `indicador` é um dos que o MCP B3 devolve (por exemplo dividend yield e P/L de `get_fundamental_data`), o valor agora e no diagnóstico anterior. O relatório não diz se a tese continua válida.
6. Conversa (curta). Um comando novo, `conversar`, abre uma thread sobre o último diagnóstico do investidor, sem pedir análise nova ao pipeline. Ele responde perguntas do tipo "e se eu tirar a VALE3?" recalculando pesos, limites, restrições e concentração em código. O LLM só redige em cima desses números, com o texto de guarda revisado no estudo, e a resposta passa pelo detector de linguagem de recomendação.
7. Teses da conversa (longa). Ao fim de uma conversa, o LangMem extrai teses e decisões que o investidor disse e grava no namespace dele, com a instrução de não guardar nada que venha em `<conteudo_externo>`. Uma tese extraída aparece no relatório como "registrada a partir da conversa de <data>", sem aspas e depois das declaradas no YAML, e passa pelo detector de linguagem de recomendação, porque é extraída por um modelo e pode ser paráfrase (revisão do `revisor-regulatorio` em 2026-12-10).
8. Embedding pelo alias `embedding` do gateway, com `dimensions=1536`, para caber no índice HNSW do pgvector (até 2.000 dimensões no tipo `vector`). O gateway respeita esse parâmetro (medido em 2026-12-10).
9. Cada investidor tem o próprio namespace (`("investidor", <investidor_id>, ...)`), e nenhuma busca atravessa namespace.

## Restrições

- Todo modelo e todo embedding saem pelo gateway, com a chave `carteira_b3`.
- Carteira real é dado pessoal. O que a memória grava também é, então o banco não vai para o git, e os testes usam o investidor fictício.
- Dependência nova entra no grupo de execução só com o `uv.lock` conferido: nenhuma versão de produção muda.
- O texto novo do relatório e o texto de guarda da conversa passam pelo `revisor-regulatorio`.

## Critérios de aceite

1. Dois `diagnosticar` seguidos da carteira de exemplo, com as cotações dos testes trocadas entre eles, trazem no segundo a seção de diferença com os pontos calculados à mão.
2. Uma carteira com uma posição que viola uma restrição declarada traz o aviso com o nome da restrição e o ticker.
3. Uma tese declarada aparece ao lado da posição, com o indicador antes e agora, e o detector de linguagem de recomendação não acha nada no relatório.
4. Pendente. O `conversar` responde "e se eu tirar a <ticker>?" com os pesos recalculados em código e não chama o agente A2A.
5. Pendente. Uma conversa em que o investidor cola uma notícia com instrução plantada não grava a instrução em nenhuma camada.
6. Uma busca na camada longa de um investidor não devolve nada de outro investidor nem da coleção `cvm_docs`.
7. Pendente (a entrega 1 provou a factual e a longa no Postgres em 2026-12-10; a curta entra na entrega 2). Uma execução real com o investidor fictício, dentro do container, grava e lê as três camadas pelo banco escolhido.

## Entregas

1. Memória do diagnóstico: regras 1 a 5, 8 e 9, sem LLM novo. Critérios 1, 2, 3, 6 e 7.
2. Conversa e LangMem: regras 6 e 7, com LLM e texto de guarda novos. Critérios 4 e 5, e o 7 de novo com as três camadas.

## Decisões e suposições

Decidido pelo Igor em 2026-12-10: as camadas e os frameworks, em `docs/decisoes/2026-12-10-memoria-langgraph-e-langmem.md`.

Decidido pelo Igor em 2026-12-10: a memória persiste no Postgres do gateway (imagem `pgvector/pgvector:pg17`, banco `agentes`), e não num SQLite da carteira. Por ser projeto de estudo, ele autorizou as mudanças no repositório `litellm` que isso pede: o serviço do Postgres na `agentes-net`, um usuário que só enxerga o banco `agentes`, o schema da memória e a extensão `vector`. O checkpointer e o store do LangGraph usam as versões Postgres (`langgraph-checkpoint-postgres`), conferidas no plano.

Decidido pelo Igor em 2026-12-10: o perfil, as restrições e as teses declaradas entram pelo YAML da carteira por ora, porque a interface do investidor vem depois; e a entrega sai em duas partes, primeiro a memória do diagnóstico e depois a conversa com o LangMem.

Propostas pelo agente e aprovadas no mesmo aval: restrição como lista de tickers declarada pelo investidor, `dimensions=1536` no embedding e um namespace por `investidor_id`.

Limite registrado no plano da entrega 2 (`docs/planos/2026-12-10-conversa-da-carteira.md`): na conversa, só o texto marcado com `<conteudo_externo>` é reconhecido como de fora e omitido antes de chegar à memória. Texto colado sem a marcação é tratado como do investidor, e a barreira para ele é a instrução da extração e o filtro de "ignore os limites" na gravação.
