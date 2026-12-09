# Registro de eficiência

Status: sem medições. O método está definido, e nenhuma tarefa foi rodada ainda.

## O que se mede

Uma tarefa de desenvolvimento, repetida em duas condições:

- Sem harness: o repositório sem `AGENTS.md`, `.agents/`, hooks e `docs/memoria/`.
- Com harness: o repositório como está.

Por execução, anote:

- Rodadas de correção até a tarefa passar nos testes.
- Barramentos dos hooks por regra (`uv run python scripts/barramentos.py resumo`).
- Tokens e tempo da sessão, separados por papel (planejar, implementar, revisar) e com o modelo de cada um.
- Falhas que o harness pegou e que a execução sem harness deixou passar.

## Regras para o número valer

- Um conjunto fixo de tarefas, escolhido antes de medir (ver abaixo).
- No mínimo 3 execuções por tarefa e por condição, com a dispersão informada. Uma execução só é anedota e não entra.
- Mesma ferramenta e mesmo modelo nas duas condições.
- O critério de passar é o mesmo nas duas: os testes da spec.

## Tarefas fixas

Escolhidas em 2026-12-07, antes de qualquer medição, todas da fase 2 do plano das fases. Nenhuma depende de rede.

1. Leitor de `carteiras/*.yaml`, com recusa de ticker inválido, repetido e quantidade não positiva.
2. Função pura do peso por ativo, com aviso para posição sem cotação.
3. Função pura do peso por setor, com o grupo "sem setor informado".

A tarefa do cliente do gateway (fase 1) fica de fora porque custa chamadas de API e depende de rede, e não por falta de chave. O critério de passar é o dos critérios de aceite da spec do diagnóstico.

## Resultados

| Tarefa | Condição | Execuções | Rodadas de correção (mín, mediana, máx) | Barramentos | Observações |
| :--- | :--- | :--- | :--- | :--- | :--- |
| ainda não medido | | | | | |

## Limitações conhecidas

- O harness foi montado olhando as falhas deste projeto, então ele tende a ir bem nas tarefas escolhidas. Tarefas de outro tipo mostram o ganho real.
- Barramento alto pode querer dizer harness útil ou agente descuidado. O número sozinho não decide.
