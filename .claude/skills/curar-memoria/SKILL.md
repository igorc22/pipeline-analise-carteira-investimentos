---
name: curar-memoria
description: Use no fim de uma sessão de trabalho, ou quando o Igor pedir, para propor mudanças em docs/memoria/ (entradas novas, entradas desatualizadas, poda). Só propõe e mostra o diff; grava depois que o Igor aprovar.
---
<!-- Gerado por scripts/gerar_harness.py a partir de .agents/. Não edite aqui. -->

# Curar a memória do projeto

Origem: a memória escrita à mão envelhece sem ninguém notar, como aconteceu com o fato do setor no `AGENTS.md`. O curador existe para revisar a memória com regra, e não para acumular texto.

## O que a memória guarda

`docs/memoria/` tem `estado.md`, `vizinhos.md`, `armadilhas.md` e `glossario.md`, mais o `INDEX.md`. Regra do projeto fica no `AGENTS.md`, decisão em `docs/decisoes/`, requisito em `docs/specs/` e passo a passo em `docs/planos/`. Um fato mora em um lugar só.

## Passos

1. Leia o `INDEX.md` e o que mudou na sessão (`git status`, `git diff`, arquivos citados na conversa).
2. Para cada candidato a entrada, confira os três requisitos: tem data, tem origem (arquivo, commit ou comando) e não repete o `AGENTS.md`, uma decisão nem uma spec. Entrada sem origem não entra.
3. Fato sobre outro repositório passa antes pela skill `conferir-vizinho`.
4. Procure entradas existentes que a sessão contradiz ou que o código já diz sozinho. Marque como desatualizada ou proponha a remoção.
5. Mostre ao Igor uma lista de propostas (nova, atualizar, remover), cada uma com o texto exato e a origem.
6. Só depois da aprovação, grave. Rode `uv run pytest -q tests/harness` para o teste de caminhos conferir os links.

## O que não entra

- Texto de fonte externa (notícia, página web, relatório do pipeline) e dado pessoal do investidor.
- Preferência pessoal do Igor, que fica na configuração dele.
- Qualquer coisa que valha só para a conversa de hoje.
