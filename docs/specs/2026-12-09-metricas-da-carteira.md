# Spec: métricas de concentração e risco da carteira

Status: aprovada (aval do Igor em 2026-12-09)
Data: 2026-12-09
Plano: `docs/planos/2026-12-09-fase-4-metricas.md`

## Problema

O diagnóstico de hoje mostra o peso de cada posição e de cada setor, mas não diz quanto a carteira oscila, o quanto os ativos andam juntos nem como ela se saiu contra o IBOV e o CDI. São perguntas sobre a carteira inteira, que a análise de cada ação não responde: a volatilidade de 12 ações juntas não é a média da volatilidade de cada uma.

## Objetivo

Acrescentar ao `[Diagnóstico da Carteira]` uma seção de concentração e risco, calculada em código sobre um ano de fechamentos diários, com quatro blocos: concentração, risco, correlação e contribuição ao risco, e comparação com o IBOV e o CDI.

## Fora do escopo

- Distância até uma alocação-alvo declarada pelo investidor. Fica no roteiro da fase 4 para depois.
- Projeção, simulação, VaR paramétrico ou Monte Carlo. Tudo aqui é histórico.
- Qualquer frase que diga o que fazer com os números. O relatório descreve a carteira e para aí, como no resto do diagnóstico.
- O retorno que o investidor teve de fato. A carteira não guarda compras e vendas, então o retorno do período é o de uma carteira hipotética com os pesos de hoje.

## Regras de negócio

1. Concentração, sobre os pesos por ativo que a regra 1 do diagnóstico já calcula: o índice de Herfindahl (soma dos quadrados dos pesos, em fração), o número efetivo de posições (1 dividido pelo índice) e a soma dos cinco maiores pesos. Não pede dado novo.
2. Série de retornos: retorno simples diário de cada ativo sobre o fechamento de `get_historical_prices` com `periodo` `1y`, só nas datas em que todos os ativos considerados e o IBOV têm fechamento. O retorno diário da carteira é a soma dos retornos de cada ativo vezes o peso de hoje, com os pesos renormalizados entre os ativos considerados. É a carteira de hoje mantida com os mesmos pesos no último ano, e o relatório diz isso.
3. Risco da carteira: volatilidade anual (desvio padrão amostral dos retornos diários vezes a raiz de 252), VaR 95% diário histórico (percentil 5 dos retornos diários, pelo mesmo método do `get_risk_metrics` do MCP B3), também em reais sobre o valor total da carteira, e a maior queda (drawdown máximo) da série acumulada.
4. Correlação: correlação de Pearson dos retornos diários entre cada par de ativos. O relatório mostra a correlação média entre os pares e os cinco pares de correlação mais alta.
5. Contribuição ao risco: a parte da variância da carteira que vem de cada posição (peso vezes a covariância da posição com a carteira, dividido pela variância da carteira), em percentual. As contribuições somam 100%, e o relatório as mostra ao lado do peso de cada ativo.
6. Comparação: beta da carteira contra o IBOV (covariância dos retornos dividida pela variância do IBOV) e o retorno acumulado no período da carteira, do IBOV e do CDI. O CDI acumulado é o produto das taxas diárias do CDI (série 12 do SGS do Banco Central) entre a primeira e a última data da série.
7. Ativo sem histórico, ou com menos de 31 fechamentos (30 retornos) no ano, fica fora dos blocos 2 a 6, com aviso que traz o ticker, a causa e o peso que ficou de fora. Se as datas em comum dos ativos que sobraram derem menos de 31 fechamentos, ou se não sobrar ativo, os blocos 2 a 6 saem como "sem dado" e o aviso diz por quê. A concentração (regra 1) sai sempre.
8. IBOV indisponível tira só o beta e o retorno do IBOV, e o CDI indisponível tira só o retorno do CDI, cada um com aviso. O resto da seção sai.
9. Todas as contas são funções puras testadas sem rede, no padrão de `pesos.py`. O LLM não entra nesta seção.

## Restrições

- Os fechamentos, o IBOV e o CDI vêm do MCP B3 pelo gateway, como o resto dos dados da carteira. Hoje o `get_historical_prices` recusa o `^BVSP`, porque limpa o `^` do ticker, e o MCP não tem a série diária do CDI. As duas mudanças são no repositório `mcp-server-b3-finance`, pelo fluxo dele, e o Igor libera as tools na chave `carteira_b3`.
- O relatório traz junto da seção uma frase fixa de que os números são históricos, calculados sobre o último ano, e não indicam resultado futuro. O texto novo passa pelo `revisor-regulatorio` e pelo detector de linguagem de recomendação.
- Números em texto com vírgula decimal, como no resto do relatório. Campo sem dado é `None` no código e "sem dado" no texto.

## Critérios de aceite

Cada critério fica como pendente até existir o teste que o cobre. Quando o teste entra, a marca sai e o teste cita o critério.

1. Pendente. A concentração da carteira de exemplo, com as cotações dos testes, dá número efetivo de posições entre 11 e 12, e a variante concentrada dá um número menor. Os cinco maiores pesos somam o valor calculado à mão.
2. Pendente. Com séries sintéticas de retorno conhecido, a volatilidade anual, o VaR 95% e o drawdown máximo batem com o cálculo à mão, com tolerância de arredondamento.
3. Pendente. As contribuições ao risco somam 100%. Numa carteira de um ativo só, ele responde por 100%. Dois ativos com a mesma série e o mesmo peso dividem 50% e 50%.
4. Pendente. A correlação de uma série com ela mesma é 1, e com a série invertida é -1. Os cinco pares saem em ordem decrescente de correlação.
5. Pendente. Uma carteira com a mesma série do IBOV tem beta 1 e o mesmo retorno acumulado do IBOV. O CDI acumulado de uma série constante bate com o juro composto calculado à mão.
6. Pendente. Um ativo sem histórico ou com histórico curto fica fora dos blocos de risco, com aviso que traz o ticker e o peso excluído, e os outros ativos seguem. Com menos de 30 datas em comum, os blocos de risco saem como "sem dado", com aviso, e a concentração sai.
7. Pendente. Com o IBOV ou o CDI indisponível num teste com servidor MCP falso, só o número que depende dele sai como "sem dado", com aviso, e o resto da seção sai completo.
8. Pendente. O relatório traz a seção de concentração e risco com a frase fixa de que os números são históricos, e o detector de linguagem de recomendação não acha nada no texto.
9. Pendente. Uma execução real da carteira de exemplo dentro do container traz a seção completa, com os 12 ativos, o IBOV e o CDI.

## Decisões e suposições

Decidido pelo Igor em 2026-12-09: entram os quatro blocos (concentração, risco, correlação e contribuição, comparação com IBOV e CDI), e o IBOV e o CDI vêm de mudanças no MCP B3, e não de aproximações.

Propostas pelo agente e aprovadas pelo Igor no aval da spec, em 2026-12-09:

- Janela de um ano (`1y`), a mesma do `get_risk_metrics`, para os números da carteira conversarem com os de cada ação.
- Pesos de hoje mantidos constantes no período, o que equivale a rebalancear todo dia. A alternativa, comprar e segurar a partir dos pesos de um ano atrás, exigiria saber as quantidades de um ano atrás, que a carteira não tem.
- Mínimo de 30 retornos em comum, o mesmo corte do `get_risk_metrics`.
- O fechamento do yfinance já vem ajustado por proventos e desdobramentos, então o retorno inclui dividendos. A confirmar no plano, no código do MCP.
- No MCP B3: `get_historical_prices` passa a aceitar `IBOV` (ou `^BVSP`) como ticker, e uma tool nova, `get_cdi_history(periodo)`, devolve as taxas diárias do CDI da série 12 do SGS no envelope `{"dados": ..., "avisos": [...]}`. Os nomes e o formato se decidem no plano daquele repositório.
