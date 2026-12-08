# Decisão: o peso por setor usa o campo `setor`

Status: vigente
Data: 2026-12-07
Decidido por: Igor

## Decisão

A regra 2 da carteira (peso por setor) agrupa pelo campo `setor` que `get_company_profile` devolve. O `subsetor` aparece no relatório só como informação, ao lado do setor. Ativo sem `setor` entra num grupo "sem setor informado", que vira aviso no relatório e não é comparado com nenhum limite.

## Motivo

- O `setor` da Brapi segue a classificação setorial da B3, que tem cerca de 10 setores econômicos. É o nível em que o investidor declara limite ("não mais de 30% em financeiro").
- Com `subsetor` os grupos seriam dezenas e pequenos, e o limite por setor quase nunca dispararia.
- Uma carteira de 12 ações cai em menos de 12 setores, então pares no mesmo setor são esperados. Dois papéis de 12 em pesos parecidos somam perto de 16,7%, abaixo do limite de 30% do perfil de exemplo.

## Tentativas que falharam

A primeira versão do plano afirmava que o MCP B3 não devolvia setor e que a carteira de exemplo tinha um papel por setor. As duas afirmações estavam erradas: `get_company_profile` já devolvia `setor` e `subsetor`, e a B3 tem menos setores do que os 12 papéis do exemplo. O erro apareceu em 2026-12-07, ao ler o código do MCP. A skill `conferir-vizinho` nasceu disso.

## Alternativas descartadas

- Agrupar por `subsetor`: grupos pequenos demais para o limite por setor disparar.

## Verificação pendente

Com a chave virtual da carteira já criada (2026-12-08), um script grava o `setor` e o `subsetor` dos 12 tickers da carteira de exemplo num fixture, e um teste de contrato confere que nenhum vem vazio. Se o dado real contrariar o motivo acima, a decisão volta para a spec.
