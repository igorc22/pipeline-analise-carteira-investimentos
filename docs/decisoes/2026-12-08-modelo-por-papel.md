# Decisão: modelo forte planeja e revisa, modelo barato implementa

Status: vigente
Data: 2026-12-08
Decidido por: Igor

## Decisão

O desenvolvimento neste repositório se divide em três papéis:

- Planejar e revisar: o agente principal, no modelo mais forte que a sessão estiver usando. Ele detalha a fatia (arquivos, assinaturas, testes, trecho de código do vizinho a copiar), delega, lê o diff e roda o portão.
- Implementar: o agente `implementador`, no modelo `haiku`, uma fatia por vez, com teste antes do código e sem commit.
- Verificar: os sensores determinísticos (`pytest`, `ruff` e os hooks). Eles não dependem de modelo nenhum.

O agente principal só delega uma fatia quando o plano dela já diz o que fazer sem exigir decisão de desenho. Fatia que gasta chamada real de API, que mexe em texto de relatório ou que exige conferir um vizinho fica com o agente principal.

## Motivo

- Um modelo barato escreve bem o que está especificado e erra no que precisa de julgamento. Planejar e revisar é onde o julgamento pesa, e implementar com plano detalhado é onde ele pesa menos.
- Os portões determinísticos pegam o erro de implementação sem custo de modelo: a rede de proteção já existe.
- Cada fatia começa num contexto limpo, e o contexto da conversa principal fica para o que decide.

## Alternativas descartadas

- Tudo no agente principal. É o que foi feito até a fatia 1 da fase 1, e o custo e o contexto crescem com cada fatia.
- Revisão por um terceiro agente a cada fatia. Fica para fatia que mexe em texto de relatório, pelo `revisor-regulatorio`.

## Quando reabrir

Se o registro de eficiência mostrar que as rodadas de correção das fatias do `implementador` custam mais do que implementar direto, ou se o plano detalhado de cada fatia der mais trabalho do que a própria implementação.
