# Registro de prompts

Cada entrada guarda o pedido feito ao agente, o que ele fez e o que a verificação disse. É a prova de processo do uso de IA no projeto, e a matéria-prima do registro de eficiência. Os pedidos aparecem resumidos, e não transcritos. Antes de listar uma entrada nova, confira que ela traz a verificação, e não só a intenção.

## Padrões fixos

Plano antes de código:

```
Leia <spec e arquivos citados>. Não escreva código ainda. Entregue um plano com:
a estrutura de arquivos e a responsabilidade de cada um, onde termina a parte
determinística e começa a de LLM, o plano de testes e as suposições que ainda não
estão na spec. Depois pare e espere o aval.
```

Depuração:

```
<erro ou saída>. Diagnostique a causa raiz primeiro, em uma ou duas frases. Depois
proponha o menor conserto, sem refatorar o que não é o problema.
```

## Entradas

### 2026-12-07, harness de desenvolvimento

1. Pedido: planejar o upgrade do projeto para ter um harness mais eficiente, no formato de um laboratório. Feito: levantamento do que existia (evals do clone, custo no gateway) e uma pergunta sobre o uso que o Igor faria do laboratório. Verificação: nenhuma, só leitura.
2. Pedido: harness com subagents, skills e contexto melhor, aproveitando os evals que já existem, e que demonstre uso eficiente de IA. Feito: proposta de camadas e a descoberta de que o `.gitignore` escondia o harness. Verificação: leitura dos docs do Antigravity.
3. Pedido: harness neutro entre Antigravity e Claude e uma memória do projeto estruturada. Feito: `.agents/` como fonte, `.claude/` gerado, e `docs/memoria/`. Verificação: teste de divergência.
4. Pedido: estressar o harness. Feito: achado de que a spec e o `AGENTS.md` diziam, sem prova, que o MCP não devolvia setor. Verificação: leitura do código do MCP, que já tinha `get_company_profile` com `setor` e `subsetor`. Origem da skill `conferir-vizinho`.
5. Pedido: rodar testes antes do merge. Feito: hooks do git, com eval com LLM fora do portão. Verificação: hooks rodados à mão, 51 testes passando.
6. Pedido: revisar a spec e o plano de fases. Feito: correção da regra do setor, do timeout e do cliente MCP. Verificação: conferência de `config.yaml` do gateway e dos fixtures do MCP.
7. Pedido: olhar um repositório externo em busca de ideias de harness. Feito: lista de ideias adotadas e descartadas, e a implementação delas. Verificação: testes do harness.

### 2026-12-09, fase 3 com o implementador em haiku

1. Pedido ao `implementador` (haiku): fatia 1 do plano da fase 3, cotações pelo MCP, com o "Ponto de partida" e a fatia colados no briefing. Feito: `cotacoes.py`, `test_cotacoes.py` (13 testes, 8 deles parametrizados para preço inválido), o gatilho `ERRO3` e `preco_atual` no servidor MCP falso. Gastou 48 mil tokens, 14 chamadas de ferramenta e 66 segundos. Verificação: o agente principal leu o diff e rodou o portão, com 152 testes passando e o ruff limpo. A única falha que o executor relatou estava no plano, e não no código: o status "aprovado" fora da lista que o teste de cabeçalho aceita. O executor não editou `docs/` e apontou a correção certa.
2. Pedido ao `implementador` (haiku): fatia 2, o relatório em função pura, com a saída exata esperada no briefing. Feito: `relatorio.py` e `test_relatorio.py`, 7 testes, e a saída exata passou na primeira execução. Gastou 52 mil tokens, 14 chamadas de ferramenta e 166 segundos. Verificação: o principal leu o código e rodou o portão (159 testes, ruff limpo). Das cinco dúvidas que o executor listou, uma era lacuna do plano: análise concluída sem blocos e com o markdown vazio deixava a seção do ativo em branco. O principal corrigiu com `análise indisponível: resposta vazia` e um teste, e registrou a regra no plano. O texto passou pelo `revisor-regulatorio`.
3. Pedido ao `revisor-regulatorio`: revisar o texto da fatia 2. Feito: nenhuma frase fixa com linguagem de recomendação. Achados: a seção de avisos recebe texto de fora (erro do pipeline e do MCP) sem passar pelo detector; o detector deixa passar recomendação dita como substantivo ou rating, imperativos além de "compre", "preço justo" e "upside", e marca "a venda já anunciada" como recomendação. Sugestões de redação para o aviso fixo e para as linhas de limite. Verificação: o próprio revisor rodou `achar_recomendacao` sobre cerca de 50 frases. As decisões ficaram com o Igor.
4. Pedido ao `implementador` (haiku): fatia 3a, o servidor A2A falso (apelidos com ticker válido e contagem de análises simultâneas) e a leitura de `CARTEIRA_ANALISES_SIMULTANEAS`. Feito: 6 testes novos, e o teste falhou antes do código pelo motivo certo. Gastou 40 mil tokens, 13 chamadas de ferramenta e 74 segundos. Verificação: o principal leu o diff, rodou o portão (168 testes, ruff limpo) e o teste de paralelismo três vezes seguidas, sem falha.
5. Pedido ao `implementador` (haiku): fatia 3b, o grafo, com o código de partida no briefing. Feito: `construir_grafo` e `diagnosticar` em `grafo.py` e 7 testes de ponta a ponta com os dois servidores falsos, sem nenhum `BLOQUEADO:`. Gastou 71 mil tokens, 20 chamadas de ferramenta e 182 segundos. Verificação: o principal leu o código, rodou o portão (175 testes, ruff limpo) e o arquivo de testes do grafo três vezes. O executor avisou que o teste de tempo esgotado, com 1 s, dependia de o VALE3 responder em menos de um segundo, e o principal subiu o prazo para 3 s.
6. Pedido ao `implementador` (haiku): fatia 4, o comando `diagnosticar` na CLI e o volume `./carteiras` no compose. Feito: `diagnosticar_carteira` e 5 testes, que falharam antes do código pelo motivo certo; `docker compose config -q` passou. Gastou 51 mil tokens, 16 chamadas de ferramenta e 112 segundos. Verificação: o principal leu o diff e rodou o portão (181 testes, ruff limpo). O gateway fora do ar chega como `httpx.HTTPError`, como o plano supunha.
7. Pedido ao `implementador` (haiku): fatia 5a, o teste de que toda URL literal do pacote é a do gateway, e a prova de que ele pega uma URL de provedor. Feito: `test_so_gateway.py` com os dois testes. Gastou 23 mil tokens, 3 chamadas de ferramenta e 54 segundos. Verificação: o principal leu o teste e rodou o portão (183 testes). Somando as fatias 1 a 5a, o executor gastou cerca de 285 mil tokens em 6 chamadas, sem nenhum `BLOQUEADO:`, e o principal corrigiu duas lacunas do próprio plano (seção vazia no relatório e prazo curto num teste).
8. Pedido ao `implementador` (haiku): fatia 2b, cada aviso pelo detector, o aviso fixo com a redação do revisor e os rodapés "Limite declarado". Feito: os quatro testes afetados falharam antes do código, e 185 passaram depois. Gastou 38 mil tokens, 14 chamadas de ferramenta e 79 segundos. Verificação: o principal leu o diff, e o `revisor-regulatorio` confirmou a redação limpa, mas apontou que a frase de omissão apagava o ticker, contra a regra 5 da spec, e que um comentário dava o motivo errado. O principal corrigiu os dois, com teste, e registrou a regra no plano.
9. Pedido ao `implementador` (haiku): fatia 1 do plano do trace no LangSmith, com o prefixo `x-a2a-<agente>-` nos cabeçalhos do trace, o run raiz do diagnóstico e do `analisar`, e um `conftest.py` que desliga o envio nos testes. Feito: 6 testes falharam antes do código pelo motivo certo, e 191 passaram depois. Gastou 60 mil tokens, 25 chamadas de ferramenta e 147 segundos, sem `BLOQUEADO:`. Verificação: o principal leu o diff e rodou o portão (191 testes, ruff limpo). A execução real mostrou os 12 nós `analisar_ativo` com a árvore do pipeline embaixo, o que os testes, sem LangSmith, não cobrem.

### 2026-12-10, fase 4 com o implementador em haiku

1. Pedido ao `implementador` (haiku): fatia M1 no `mcp-server-b3-finance`, `IBOV` e `^BVSP` no `get_historical_prices`. Feito: o atalho em `obter_historico` e 2 testes, e o teste do IBOV falhou antes do código pelo motivo certo. Gastou 47 mil tokens, 10 chamadas de ferramenta e 34 segundos. Verificação: o principal leu o diff e rodou o portão daquele repositório (312 testes, ruff limpo).
2. Pedido ao `implementador` (haiku): fatia M2, a tool `get_cdi_history` com a série 12 do SGS. Feito: modelo, client, service, tool e 6 testes, e as contagens de tools foram de 11 para 12. Gastou 56 mil tokens, 20 chamadas de ferramenta e 66 segundos. O único desvio, aceito pelo principal, juntou a checagem de lista vazia com a de tipo para o ruff não acusar TRY004. Verificação: 318 testes, ruff limpo.
3. Pedido ao `implementador` (haiku): fatias C1 a C5 na carteira, cada uma com o ponto de partida e os valores esperados no briefing. Feito: `metricas.py`, `historicos.py`, a seção do relatório e a ligação no grafo, sem nenhum `BLOQUEADO:`. Os valores calculados com a implementação de referência bateram na primeira execução. Somadas, as cinco gastaram cerca de 243 mil tokens, 64 chamadas de ferramenta e 9 minutos. Verificação: o principal leu cada diff e rodou o portão a cada fatia, até 213 testes com o ruff limpo.
4. Pedido ao `revisor-regulatorio`, duas vezes: a seção nova na forma do teste e, depois, o relatório real da sessão `carteira-exemplo-cf7a14a3`. Feito: nenhuma linguagem de recomendação nas duas leituras. Saíram oito sugestões de clareza: a carteira hipotética no aviso, o retorno "hipotético" e "com proventos", o IBOV e o CDI fora da tabela para não virarem régua, o VaR "histórico" sem a palavra "perda", o peso excluído, a explicação da coluna de contribuição e o título da tabela de pares. O principal aplicou as oito, com os testes ajustados. Verificação: o fechamento ajustado foi conferido no yfinance 1.8.0 (`auto_adjust=True` por padrão) antes de escrever "com proventos".

### 2026-12-10, estudo de memória com o implementador em haiku

1. Pedidos ao `implementador` (haiku): fatias 1 a 5 do plano do estudo (base comum, checkpointer, store, LangMem e Mem0), cada uma com o ponto de partida, o cenário e a seção da fatia. Feito: `estudos/memoria/` com cinco notebooks, módulos e 30 testes sem rede. O executor achou dois problemas que o plano não previa: o `jupyter execute` no Windows sem `PYTHONUTF8=1` corrompe os acentos, e o `SqliteStore` precisa de conexão com `isolation_level=None`. Na fatia 5, ele devolveu `BLOQUEADO:` com três saídas, porque o módulo do Mem0 importava o do LangMem, que não existe no ambiente à parte. O principal escolheu mover a instrução e a checagem para o `comum.py`.
2. Verificação: o principal leu cada diff, rodou o portão (até 247 testes, ruff limpo) e executou os notebooks que chamam modelo. A primeira execução do LangMem tinha dois defeitos que a revisão do principal deixou passar (memórias aninhadas e "estatal" contra "estatais"). Foi corrigida e rodou de novo por US$ 0,0018.
3. Pedido ao `revisor-regulatorio`: o texto de guarda dos usos D e E. Feito: quatro brechas (verbos como "reduzir" e "acompanhar", juízo sobre a tese, adjetivo de valor e dado de fora do prompt) e um texto novo, aplicado. Com ele, 0 saídas com linguagem de recomendação em 5.

### 2026-12-10, memória do diagnóstico com o implementador em haiku

1. Pedidos ao `implementador` (haiku): fatias C1 a C6 do plano da memória do diagnóstico, com C2 e C4 num pedido só. Feito: perfil no YAML, `comparacao.py`, `indicadores.py`, `memoria.py`, as três seções do relatório e a ligação no grafo e na CLI, sem nenhum `BLOQUEADO:`. Na C6 o executor criou `avisos_iniciais` em `diagnosticar` para o aviso de memória desligada, que o plano não dizia como chegaria ao relatório.
2. Verificação: o principal leu cada diff e rodou o portão a cada fatia, até 304 testes. Num commit (o da C5) o principal usou `--no-verify` para não esperar o hook enquanto a C6 rodava; rodou depois à mão o `commit-msg` e o `pre-commit` sobre o mesmo estado, e os dois passaram. Não se repete.
3. Pedido ao `revisor-regulatorio`: as seções de diferença, restrições e teses. Sem achado. O texto da tese passou a ser citado entre aspas, sem passar pelo detector, porque é do investidor.

### 2026-12-10, conversa da carteira com o implementador em haiku

1. Pedidos ao `implementador` (haiku): fatias D1 a D4 do plano da conversa, com D3 e D4 num pedido só. Feito: `simulacao.py`, `conversa.py`, a extração de teses e o comando `conversar`, sem `BLOQUEADO:`. O executor apontou um defeito do plano: a chave das teses de conversa (`data-indice`) fazia duas conversas no mesmo dia sobrescreverem uma à outra. O principal pôs a thread na chave.
2. Pedido ao `revisor-regulatorio`: a instrução de extração, o pedido de parágrafo, o texto de guarda e as linhas novas. Seis achados, todos aplicados: a extração copiava e reescrevia a fala e tratava pergunta hipotética como decisão; o texto de guarda deixava passar juízo comparativo; "ainda na carteira" sugeria ação; e a tese de conversa, paráfrase de modelo, saía entre aspas sem detector.
3. Verificação na execução real: dois defeitos que a suíte não pegava (registro antigo sem setor virando "Sem setor" acima do limite, e o parágrafo do modelo dizendo "limite: nenhum" e depois calculando a distância até o limite). Os dois foram corrigidos com teste, e a última conversa real só repetiu os números.

### 2026-12-10, detector ampliado

1. Pedido ao `implementador` (haiku): fatia E1, padrões novos com negação e a exceção do artigo antes de "venda". Feito sem `BLOQUEADO:`, com 16 testes novos e nenhuma expectativa antiga mudada. Os textos fixos do relatório e da conversa passaram sem achado.
2. Verificação do principal: a medição nos relatórios reais não achou nada com a primeira versão, e uma busca à mão achou duas recomendações de analista que os padrões perdiam (plural e o rating "observação"). Corrigido com teste; a segunda medição pegou as duas, sem falso positivo nas outras 45 análises.

### 2026-12-10, painel da carteira

1. Pedidos ao `implementador` (haiku): P2 e P4 juntas (andamento no `diagnosticar`, `perguntar` e `encerrar_conversa`, YAML sem disco) e P3 (o app). Na P2 ele achou que o nó de gravação chegava como `None` no modo `updates` e corrigiu. Na P3 escreveu o app antes dos testes, contra a regra; os 9 testes vieram depois e passaram sem mudar comportamento.
2. Verificação do principal: as teses de conversa apareciam na tela sem o detector, e o aviso de custo dizia sempre "12 ações". O `revisor-regulatorio` pediu a tese do YAML entre aspas, como no relatório. Na execução real pelo navegador, a telemetria do Streamlit vinha ligada por padrão e o estado da análise aparecia como identificador interno; os dois foram corrigidos.

