# Spec: harness de desenvolvimento

Status: aprovada (Igor, 2026-12-07)
Data: 2026-12-07
Plano: `docs/planos/2026-12-07-laboratorio-de-harness.md`

## Problema

O trabalho neste repositório é feito com Claude Code e Antigravity. Sem um harness, cada sessão recomeça do contexto geral, repete erros já vistos (um fato errado sobre um vizinho, uma linguagem de recomendação no relatório) e não deixa prova de que o uso de IA foi eficiente.

## Objetivo

Ter, versionado e visível no repositório, o conjunto de contexto, skills, agentes, regras determinísticas e memória do projeto que torna as duas ferramentas eficientes, e um registro com número que demonstre isso.

## Fora do escopo

- O harness dos outros repositórios do ecossistema (`docs/decisoes/2026-12-07-harness-so-da-carteira.md`).
- Eval com LLM no portão de merge (`docs/decisoes/2026-12-07-sem-eval-no-merge.md`).
- A memória do investidor, que é de runtime.

## Restrições

- Fonte única em `.agents/`, que o Antigravity lê direto. O Claude Code lê `.claude/skills` e `.claude/agents`, que são cópias geradas.
- Regra determinística vive onde as duas ferramentas passam: hook do git, pytest e ruff. Hook próprio do Claude Code só acelera o feedback.
- Portão bloqueante só com sensor determinístico.
- Texto em português, sem travessão, sem referência a pasta de plugin e sem citar documentos fora do repositório.

## Critérios de aceite

1. `CLAUDE.md` importa o `AGENTS.md`, e as duas ferramentas leem o mesmo texto de regras.
2. `.claude/skills` e `.claude/agents` são gerados por `scripts/gerar_harness.py`, e um teste falha se divergirem de `.agents/` ou se sobrar arquivo gerado sem fonte.
3. O hook `commit-msg` recusa mensagem fora de `tipo: descrição`, com mais de uma linha ou com linha de coautoria, e aceita as válidas.
4. Testes falham se algum texto de prosa tiver travessão, meia-risca, símbolo de certo ou errado, citação ao documento de arquitetura da raiz ou citação a pasta de plugin.
5. Um teste falha se um caminho citado entre crases, dentro deste repositório, não existir.
6. Spec, plano e decisão têm cabeçalho com status e data, e todo plano aponta para uma spec existente.
7. Todo arquivo de `docs/memoria/` aparece no `INDEX.md`.
8. O hook `pre-merge-commit` roda `ruff` e a suíte completa, e barra o merge se algo falhar.
9. O detector de linguagem de recomendação pega as construções de aconselhamento e deixa passar termos como "receita de vendas" e "venda de ativos", provado com casos nos dois sentidos.
10. O método de medição de eficiência está documentado em `docs/registro/eficiencia.md`, com o conjunto fixo de tarefas escolhido antes de medir, o mínimo de execuções por condição e a exigência de informar a dispersão.
11. Cada barramento de hook é anotado em `.harness/barramentos.jsonl`, fora do git, e um resumo conta por hook e por regra.
12. Todo critério de aceite de uma spec fora do rascunho é citado por pelo menos um teste, no formato `# cobre: <spec> CA<n>`.
13. O `AGENTS.md` traz a seção de como trabalhar com o Igor e a regra de precedência entre documentos.
14. Pendente: as medições do registro de eficiência, rodadas depois que as tarefas fixas existirem no plano das fases (fase 2), com o resultado preenchido na tabela.

## Perguntas em aberto

1. A periodicidade das medições. Fica para quando as tarefas fixas rodarem pela primeira vez.
2. Se o harness e os documentos podem ficar públicos como estão. Nada fica público antes de um push, que só acontece quando o Igor pedir.
