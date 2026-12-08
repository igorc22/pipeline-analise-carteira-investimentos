# Plano: laboratório de harness

Status: em andamento (fatias 1 a 4 feitas em 2026-12-07; a 5 tem o método e as tarefas fixas, falta medir)
Data: 2026-12-07
Spec de origem: `docs/specs/2026-12-07-harness-de-desenvolvimento.md`. Decisões em `docs/decisoes/`.

Este plano complementa o plano das fases da carteira e não muda as fases dele.

## Objetivo

Montar, neste repositório, o harness de desenvolvimento que deixa Claude Code e Antigravity eficientes no trabalho da carteira, e deixá-lo visível. Harness aqui é tudo o que fica ao redor do modelo que escreve o código: contexto, skills, papéis especializados, regras determinísticas, portões de verificação e memória do projeto. O laboratório também precisa mostrar com número que o uso de IA neste projeto é eficiente, e não só afirmar isso.

## O que é e o que não é

- É o harness de desenvolvimento. Claude Code e Antigravity usam o provedor de cada um e não passam pelo gateway LiteLLM.
- O código de produto da carteira continua com o gateway como único caminho para LLM, MCP e agentes. Um teste do harness garante isso (ver a fatia 2).
- Não é a memória do investidor. Essa fica no estudo de frameworks do Igor (fase 5 do plano das fases), e este plano não cria banco, tabela nem dependência de memória de runtime.
- Os evals de produto (qualidade do diagnóstico) seguem o modelo do `pipeline-b3-mcp` e entram com o grafo. Aqui ficam só os evals do próprio harness.

## Decisões do Igor

- O harness aparece no repositório. Isso exige versionar `AGENTS.md`, `CLAUDE.md`, `.agents/`, `.claude/` (menos arquivos locais) e o próprio `.gitignore`.
- Neutro entre Claude Code e Antigravity: uma fonte única em `.agents/`, e a pasta `.claude/` gerada por script, com um teste que falha se as duas divergirem.
- Memória do projeto em Markdown versionado, separada da memória do investidor, com um agente curador que propõe e o Igor aprova.
- Portão de merge feito de sensores determinísticos. O pytest roda no hook.
- Eval com LLM não entra no portão de merge. Registro em `docs/decisoes/2026-12-07-sem-eval-no-merge.md`.
- Specs, planos e decisões ficam versionados em `docs/`, em português e sem depender de pasta de ferramenta (ver `docs/decisoes/2026-12-07-specs-e-planos-em-docs.md`).

## Fatias

A ordem é a do Igor, e cada fatia só começa depois da anterior estar pronta e com os testes passando.

### Fatia 1: o harness visível e neutro

- Versionar o `.gitignore`, o `AGENTS.md` e o `CLAUDE.md`. O `CLAUDE.md` importa o `AGENTS.md` com `@AGENTS.md`, para as duas ferramentas lerem o mesmo texto. Seguem ignorados `.claude/settings.local.json`, `.env` e `carteiras/*` (menos `carteiras/exemplo.yaml`).
- Specs e planos já estão em `docs/`. O `.gitignore` passa a deixar de fora só `.claude/settings.local.json`, `.env` e `carteiras/*`,. As pastas de rascunho que plugins gravam por padrão continuam ignoradas, para nada escapar para o repositório sem passar por `docs/`.
- Criar `.agents/skills/` e `.agents/agents/`, e um script (`scripts/gerar_harness.py`) que gera `.claude/skills` e `.claude/agents`, com restrição de ferramentas para os agentes do Claude Code. Não há `rules/` nem `workflows/`: as regras ficam no `AGENTS.md`, e os docs do Antigravity marcam workflows como depreciados em favor de skills.
- Teste de divergência: falha se `.claude/` gerado não bater com `.agents/`.
- Conferido nos docs do Antigravity em 2026-12-07: o frontmatter de skill tem `name` e `description`, e `description` é obrigatória; ele lê `AGENTS.md` na raiz e `.agents/skills/`; agentes customizados são arquivos Markdown em `.agents/agents/`; os docs não falam de link simbólico, então fica a cópia gerada. O formato do frontmatter dos agentes do Antigravity não foi lido, por isso o arquivo-fonte só usa `name` e `description`.

Pronto quando um agente do Claude Code e um do Antigravity, abrindo o repositório, leem o mesmo `AGENTS.md` e enxergam as mesmas skills.

### Fatia 2: regras determinísticas e portões

Onde a regra vive: nas camadas por onde as duas ferramentas passam (hook do git, pytest, ruff). O hook do Claude Code entra só como atalho de feedback rápido.

- `.githooks/` versionado, ativado por `git config core.hooksPath .githooks` num comando único (`make harness` ou script).
- `commit-msg`: uma linha, formato `tipo: descrição` com `feat`, `fix`, `test`, `chore` ou `docs`, sem corpo e sem `Co-Authored-By` nem linha de coautoria.
- `pre-commit`: `ruff` e `pytest -m "not lento"`.
- `pre-merge-commit`: suíte completa e os testes de regra abaixo. Esse hook roda no `merge --no-ff`, o que dá à regra "sempre `--no-ff`" um motivo técnico.
- Aviso, sem bloqueio: se o merge toca arquivo de prompt, de grafo ou de skill, o hook imprime um aviso para rodar o eval manual.

Testes de regra (pytest, marcados como regra do harness):

- Texto: sem travessão nem meia-risca em arquivos de prosa, sem os símbolos de certo e errado, e nenhuma referência ao documento de arquitetura da raiz.
- Dado pessoal: só `carteiras/exemplo.yaml` é versionado.
- Caminhos: todo caminho entre crases em `AGENTS.md`, em `.agents/` e em `docs/memoria/` existe.
- Código: nenhum cliente de produto chama provedor, pipeline ou MCP direto, só o endereço de `LITELLM_BASE_URL`; todo cliente usa `max_retries=0`; campo sem dado é `None`, nunca `0`.
- Linguagem regulatória: o teste mira construções de recomendação (imperativo de compra ou venda, "recomendamos", "preço-alvo", "carteira sugerida") e não palavras soltas, porque "vendas" aparece em texto financeiro legítimo. Vale nos dois sentidos, com fixtures que ele deve pegar e fixtures que deve deixar passar. Os casos que ele deve pegar também servem como falhas plantadas para medir o próprio sensor.

Cuidado de escopo: a carteira tem poucos testes hoje. Cada sensor entra junto com o código que ele vigia, e a primeira versão do portão é `ruff`, a suíte e os testes de texto.

Quando houver remote, o mesmo conjunto roda no GitHub Actions, porque o hook local se contorna com `--no-verify`.

Pronto quando um commit com mensagem fora do padrão e um merge com teste quebrado são barrados, e um commit válido passa.

### Fatia 3: memória do projeto

- `docs/memoria/` com um `INDEX.md` curto, lido primeiro, e arquivos por tipo: decisões, estado atual, armadilhas e glossário. O agente carrega os demais só quando a tarefa pede.
- Cada decisão tem status (vigente, ou substituída por outra), data e origem. Entrada sem origem não entra.
- Fato que vem de outro repositório leva "conferido em data, repositório e commit", para saber o que revalidar.
- Um dono por fato: o `AGENTS.md` guarda a regra, a memória guarda o porquê e quando, e nenhum copia o outro.
- Os arquivos já nascem com conteúdo real, por exemplo: o `Path.read_text` do Python 3.12 não aceita `newline`; `--disable-socket` do pytest-socket derruba o asyncio no Windows; o gateway é o único caminho e a flag `LITELLM_ENABLED` foi descartada; o setor vem de `get_company_profile`.
- Sem banco vetorial. Para dezenas de arquivos, índice e bons nomes bastam, e o formato é legível para humanos e para as duas ferramentas.

Casos reais de fato envelhecido, que servem de motivo e de teste: o `AGENTS.md` dizia que o MCP não tinha setor e apontava o agente `pipeline-b3`, e o documento de arquitetura da raiz ainda descreve o bypass por flag.

Pronto quando o teste de caminhos passa sobre `docs/memoria/` e o `INDEX.md` cobre todos os arquivos.

### Fatia 4: o agente curador

- Procedimento neutro, em `.agents/skills/curar-memoria/`. O subagent do Claude Code é só um invólucro dele.
- Ao fim de uma sessão ele lê o que mudou, propõe entradas novas, marca entradas que ficaram falsas, sugere poda do que o código já diz, e mostra o diff. Nada é gravado sem aprovação do Igor.
- Roda no provedor da ferramenta de desenvolvimento, fora do gateway, então o custo dele não aparece no painel do LiteLLM.

Pronto quando uma sessão real termina com um diff de memória aprovado ou recusado por ele, e o teste de caminhos continua passando.

### Fatia 5: skills e evals do harness

- Cada skill nasce de uma falha observada e o arquivo diz qual. Skill sem falha de origem não entra. Candidatas, a confirmar quando a falha ocorrer: novo cliente do gateway (padrão com `max_retries=0` e chave virtual), novo eval, e revisão de linguagem de diagnóstico.
- Evals do harness medem se a skill dispara quando deveria e se o agente passa nos sensores de primeira, com quantas rodadas de correção. Antes de montar máquina nova de avaliação, a primeira tentativa usa os laços de avaliação e benchmark de skills que as ferramentas já trazem.
- Demonstração de eficiência: um conjunto pequeno e fixo de tarefas, várias execuções por condição (sem e com o harness), registrando tokens, tempo, rodadas de correção e falhas pegas pelos sensores, com a dispersão. Uma execução só é anedota e não entra no registro.
- Registro em `docs/`, linkado do README. O hook de merge alimenta o registro: cada barramento vira uma linha com a tarefa, a regra que pegou e as rodadas até passar.

## Decisões descartadas

O harness vale só para a carteira (`docs/decisoes/2026-12-07-harness-so-da-carteira.md`).


- Eval com LLM no portão de merge. Registro completo, com o motivo e a condição para reabrir, em `docs/decisoes/2026-12-07-sem-eval-no-merge.md`.
- Revisão por subagent como portão bloqueante. Ela pode errar nos dois sentidos, e um portão que barra por palpite acaba contornado. Fica como informação anexada ao merge.
- Cada ferramenta com a sua pasta escrita à mão. Diverge em semanas.
- Banco vetorial para a memória do projeto. Sem ganho na escala atual.

## Em aberto

1. Confirmar com o Igor que a spec e os planos migrados podem ficar públicos como estão.
2. O formato do frontmatter dos agentes customizados do Antigravity, para confirmar que os arquivos de `.agents/agents/` são lidos como estão.
3. O documento de arquitetura da raiz ainda descreve o bypass por flag no princípio 2. Corrigir é decisão do Igor.
4. Onde mora o registro de eficiência e com que periodicidade ele é refeito.
