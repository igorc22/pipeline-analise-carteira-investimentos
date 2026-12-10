# Decisão: quatro análises por vez e timeout de 180 segundos por ativo

Status: vigente
Data: 2026-12-09
Decidido por: Igor

## Decisão

O grafo da carteira roda no máximo 4 análises ao mesmo tempo (`CARTEIRA_ANALISES_SIMULTANEAS`, padrão 4), e cada análise tem 180 segundos (`CARTEIRA_TIMEOUT_ATIVO_S`, padrão 180). O prazo continua contando a partir do momento em que a análise pega a vaga na janela, e não de quando o ativo entra na fila. Esta decisão substitui `docs/decisoes/2026-12-07-timeout-por-ativo-inicial.md`.

## Motivo

A primeira execução real do grafo, em 2026-12-09 (sessão `carteira-exemplo-7636f1dd`), rodou com janela 12 e timeout de 120 segundos. As 11 análises aceitas começaram no mesmo segundo, e o pipeline, que roda num container só, levou de 96 a 165 segundos em cada uma, contra cerca de 22 segundos de uma análise sozinha. O gateway não foi o gargalo: 392 chamadas, nenhum 429, nenhum retry e nenhum fallback no `/spend/logs`.

## Tentativas que falharam

Janela 12 e timeout de 120 segundos: só a VALE3 voltou a tempo (96 s), e as outras 10 viraram aviso de tempo esgotado. Como o agente não suporta cancelamento, o pipeline terminou todas mesmo assim, e o gasto da execução inteira foi de US$ 0,1618 com 10 resultados perdidos.

## Alternativas descartadas

Manter a janela em 12 e só subir o timeout para 240 segundos: a execução terminaria, mas com o pipeline sobrecarregado, e uma carteira de 15 ativos voltaria a estourar. Reduzir a janela sem mexer no timeout: com 120 segundos, uma análise lenta ainda estoura sem margem. O Igor escolheu fazer as duas coisas.

## Quando reabrir

Quando uma execução real com estes valores mostrar análise acima de 120 segundos com janela 4, ou sobrar muito tempo (todas abaixo de 60 segundos, que permitiria janela maior). Também se o pipeline passar a rodar em mais de um container ou a suportar cancelamento.
