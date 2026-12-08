# Decisão: specs, planos e decisões versionados em docs/

Status: vigente
Data: 2026-12-07
Decidido por: Igor

## Decisão

O desenvolvimento é guiado por especificação, com os documentos versionados no repositório:

- `docs/specs/`: o quê e por quê, com critérios de aceite que dão para virar teste.
- `docs/planos/`: como, com tarefas, ordem e testes de cada tarefa.
- `docs/decisoes/`: uma decisão por arquivo, com contexto, motivo e quando reabrir.
- `docs/memoria/`: estado atual, armadilhas e glossário.

Spec e plano têm cabeçalho fixo com status (rascunho, aprovada, implementada ou substituída), data e a spec de origem. Plano só começa depois de a spec estar aprovada.

## Motivo

O fluxo precisa ser legível por qualquer pessoa e funcionar com qualquer ferramenta de desenvolvimento, sem depender de pasta de plugin. Cada fato tem um dono só: a regra fica no `AGENTS.md`, a decisão em `docs/decisoes/` e o estado em `docs/memoria/`.

## Alternativas descartadas

- Usar as pastas de rascunho que plugins de ferramenta gravam por padrão. Ficam presas a uma ferramenta, e as duas pastas passam a ser ignoradas pelo git de propósito, para nada escapar para lá.
