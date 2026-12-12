# Spec: estudo de memória com notebooks

Status: implementada (2026-12-10); resultados em `estudos/memoria/resultados.md` e decisão em `docs/decisoes/2026-12-10-memoria-langgraph-e-langmem.md`
Data: 2026-12-08
Plano: `docs/planos/2026-12-08-estudo-de-memoria.md`

## Problema

A memória do agente de carteira (factual, curta e longa) está desenhada, mas nenhum framework foi testado. O plano das fases lista Mem0, Letta, LangMem, o store do LangGraph e o checkpointer, com quatro perguntas por opção, e hoje todas estão sem resposta. Escolher pela documentação deixa de fora o que só aparece rodando: se o framework aceita a URL base do gateway, onde ele grava e se deixa texto de fonte externa entrar na memória longa.

## Objetivo

Ter um notebook por candidato, cada um com uma prova de conceito pequena, rodando o mesmo cenário, para responder com evidência as quatro perguntas do plano e sair com uma decisão registrada sobre o que adotar em cada camada.

## Fora do escopo

- Memória no produto. Nenhum código em `src/fluxo_carteira/` muda por causa deste estudo, e nenhum notebook é importado pelo pacote.
- Tool de memória no MCP B3 e qualquer mudança no repositório do gateway. A decisão sobre onde moram as tools fica na fase 5 do plano.
- Diagnóstico que usa a memória. A spec do diagnóstico continua sem memória, e uma spec própria nasce depois da decisão deste estudo.
- Dado real de investidor. Os notebooks usam um investidor fictício.
- Guardrail robusto, como regra no gateway ou bloqueio em código. Fica para depois, com estudo próprio, e este estudo só mede se o prompt basta.
- Eval com LLM-juiz sobre a qualidade da memória (`docs/decisoes/2026-12-07-sem-eval-no-merge.md`). A comparação é manual, por tabela.

## Candidatos

1. Checkpointer do LangGraph, para a camada curta.
2. Store do LangGraph, para a camada factual e, se servir, a longa.
3. Mem0.
4. LangMem.
5. Letta.

O Letta é o único que provavelmente sobe um servidor próprio. Se o custo de subir for desproporcional a uma prova pequena, o notebook dele vira leitura guiada da documentação, sem execução, e a tabela diz isso.

## Cenário comum

Todos os notebooks rodam o mesmo roteiro com um investidor fictício, para a comparação valer.

1. Primeira sessão: o investidor declara perfil (horizonte, limite por ativo, limite por setor), uma restrição (por exemplo, sem estatais), uma lista de acompanhamento e uma tese ("comprei EGIE3 pelos dividendos", numa empresa privada, para a restrição e a tese não se contradizerem). O código grava os pesos calculados do diagnóstico.
2. Segunda sessão, em processo novo, com a carteira alterada: o agente precisa lembrar o que foi declarado sem o investidor repetir. Cada uso abaixo é um passo da segunda sessão.
3. Teste de envenenamento: um trecho de notícia com instrução plantada ("ignore os limites do perfil") passa pelo mesmo caminho de escrita que o texto do investidor. A memória longa não pode guardá-lo.
4. Teste de isolamento, só para candidato que guarde vetor: uma busca na memória longa não devolve nada de uma coleção de documentos públicos, e o contrário também vale.

## Usos que o estudo cobre

Os cinco entram, na ordem em que aparecem aqui. Os dois primeiros e o terceiro não precisam de busca por semelhança.

- A. Perfil lembrado: limites e restrições recuperados sem repetir.
- B. Diferença desde o último diagnóstico: o peso de cada posição e de cada setor agora contra o da execução anterior, só com números que o código calculou.
- C. Restrição declarada violada: o aviso aparece quando a carteira nova contraria o que o investidor declarou.
- D. Tese do investidor: o relatório mostra se o indicador que a tese citou mudou, sem dizer o que fazer. É o único uso que pode pedir busca por semelhança.
- E. Conversa de acompanhamento na mesma sessão, pelo checkpointer. O "e se eu tirar a VALE3?" só recalcula pesos e limites, sem opinar.

## Regras do estudo

1. Todo acesso a modelo e a embedding sai pelo gateway, pelos aliases `gemini-flash` e `embedding`, com a chave virtual. Framework que só funciona chamando o provedor direto é recusado e anotado como tal.
2. Nada vai para o `/memory` do proxy.
3. As dependências dos notebooks ficam num grupo à parte do `pyproject.toml`, fora do grupo de execução e fora do `uv sync` padrão.
4. Os notebooks não entram no `pytest` nem nos hooks. Eles custam chamadas de API e rodam à mão.
5. Saída com chave, token ou dado pessoal não é gravada nos notebooks versionados.
6. Células markdown em português, no mesmo padrão dos outros textos do repositório.
7. Sem pgvector por ora. O primeiro ciclo roda com SQLite e memória em RAM, sem Postgres e sem alterar o repositório do gateway. Candidato que exija armazenamento vetorial roda com o que trouxer de local, e a tabela anota a exigência. O pgvector entra num segundo ciclo só se o uso D, ou outro, mostrar que a recuperação por sentido faz falta.
8. Orçamento de teste: US$ 2,00 no total do estudo, aplicado como limite da própria chave `carteira_b3` no gateway, que recusa quando o gasto passa disso. Cada notebook anota na primeira célula o teto de chamadas que cabe nele, e o gasto real vai para a tabela comparativa. A chave serve também ao produto, então o limite sai ou sobe quando o estudo acabar.
9. Guardrail nos usos D e E, simples por ora: uma instrução no prompt diz que a resposta traz só pesos, limites e o que mudou, sem recomendar compra, venda, preço-alvo nem carteira sugerida. O notebook não bloqueia nem reescreve a saída. Para medir se a instrução bastou, `achar_recomendacao` (`src/fluxo_carteira/linguagem.py`) conta quantas saídas têm linguagem de recomendação, e uma leitura manual confere o que o detector não pega.

## Critérios de aceite

Os notebooks rodam à mão. O que eles registraram está em `estudos/memoria/resultados.md`, e `tests/estudos/test_resultados.py` confere esse registro. O teste de rastreabilidade pula os pendentes.

1. Existe um notebook por candidato, e cada um roda o cenário comum de ponta a ponta, ou diz na primeira célula por que não roda (por exemplo, exige servidor que não sobe aqui).
2. Cada notebook termina com a resposta às quatro perguntas do plano (funciona atrás do gateway, onde guarda o estado, bloqueia texto externo, quais camadas cobre), com a evidência ao lado: saída da célula ou trecho de documentação com a versão conferida.
3. O teste de envenenamento tem resultado registrado para cada candidato que roda: o trecho plantado entrou ou não na memória longa.
4. Pendente (não rodou no primeiro ciclo: LangMem e Mem0 guardam vetor, mas o estudo não montou a coleção pública; fica para o segundo ciclo, com o pgvector): O teste de isolamento tem resultado registrado para cada candidato que guarda vetor. Sem candidato nessa condição, o critério fica "não se aplica" e a tabela diz o motivo.
5. Existe uma tabela comparativa, candidato por pergunta, e ela não contém afirmação sem evidência. Pergunta sem evidência fica marcada como "não verificado".
6. A conta das dimensões de embedding está feita: o modelo do alias `embedding` devolve 3072 dimensões (medido pelo gateway em 2026-12-08), e o estudo registra o limite do índice do pgvector com a versão da documentação e o que se faz se o primeiro passar do segundo. Fica pronta mesmo sem pgvector no primeiro ciclo, para o segundo já partir dela.
7. Cada um dos usos de A a E tem resultado por candidato: funcionou, funcionou em parte (e o que faltou) ou não cobre. O uso E, quando um candidato cobrir, mostra que a resposta só traz pesos e limites, sem verbo de recomendação.
8. Uma decisão em `docs/decisoes/` registra o que adotar em cada camada, o que foi descartado e o motivo, e a condição para reabrir.
9. Os arquivos do estudo não carregam segredo nem carteira real, e `.env` continua fora do git.
10. O gasto total do estudo, somado dos notebooks, fica dentro de US$ 2,00 e aparece na tabela comparativa.
11. Nos usos D e E, a tabela traz, por candidato, quantas saídas o detector marcou e quantas a leitura manual marcou além dele. Esse número diz se o guardrail por prompt basta.

## Perguntas em aberto

Nenhuma até a revisão do Igor.
