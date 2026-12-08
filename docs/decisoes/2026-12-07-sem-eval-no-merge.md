# Decisão: eval com LLM fora do portão de merge

Status: vigente
Data: 2026-12-07
Decidido por: Igor

## Contexto

O portão de merge roda sensores antes de a mudança chegar à `main`. Foi proposto incluir um eval com LLM-juiz nele.

## Decisão

Eval com LLM não entra no portão de merge. Entram só os sensores determinísticos: `pytest`, regras de texto, divergência entre `.agents/` e `.claude/`, caminhos da documentação.

## Motivo

- Cada tentativa custa dinheiro. Uma análise do pipeline custa cerca de US$ 0,016, e o juiz multiplica isso por casos e por repetições.
- O resultado varia entre execuções, e um portão que barra num dia e passa no outro com o mesmo código ensina a rodar de novo até passar.
- Atrasa o merge em minutos, porque cada análise leva de 20 a 30 segundos.
- O projeto é de estudo, e o gasto não se paga.

## Mantido no lugar

- Checagens determinísticas sobre respostas gravadas, que rodam de graça no merge.
- `make eval` manual quando a mudança tocar prompt, grafo ou skill.
- Aviso no hook de merge com a data do último eval real, sem bloquear.

## Quando reabrir

Se o projeto ganhar remote com CI e o custo de um conjunto mínimo de casos ficar abaixo de um teto que o Igor defina, ou se uma regressão de comportamento passar despercebida por falta desse portão.

## Alternativas descartadas

- Revisão por agente como portão bloqueante. Ela pode errar nos dois sentidos, e um portão que barra por palpite acaba contornado. Fica como informação anexada ao merge.
