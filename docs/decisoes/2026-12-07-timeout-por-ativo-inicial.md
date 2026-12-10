# Decisão: timeout inicial de 120 segundos por ativo

Status: substituída por `docs/decisoes/2026-12-09-janela-4-e-timeout-180.md`
Data: 2026-12-07
Decidido por: Igor

## Decisão

Cada análise de ativo começa com um timeout de 120 segundos, configurável em `CARTEIRA_TIMEOUT_ATIVO_S`. O prazo conta a partir do momento em que a análise sai da fila da janela deslizante, e não do momento em que o ativo entra na fila, para o ativo que espera a vez não estourar sem ter rodado.

## Motivo

Falta dado de execução da carteira sob carga, então o valor é um ponto de partida e não uma medida. Um ativo que estoura vira aviso com ticker e causa, sem derrubar a carteira.

## Validação

O valor se confirma ou muda com dados do gateway (spend log) e do LangSmith, medindo o tempo das análises rodando em paralelo na fase 0. Se os dados mostrarem que 120 segundos não basta, ou que sobra muito, o valor muda e esta decisão ganha uma substituta.

## A conferir na fase 1

Estourar o timeout no cliente pode não parar o trabalho do agente nem o gasto dele. É preciso ver se o cancelamento do A2A chega ao agente pelo gateway.
