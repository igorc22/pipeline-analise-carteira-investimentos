# Spec: guardrail de recomendação no gateway e configuração reproduzível

Status: implementada (2026-12-10)
Data: 2026-12-10
Plano: `docs/planos/2026-12-10-guardrail-no-gateway.md`

## Problema

O detector em código pega construções de recomendação por padrão, mas não pega juízo dito de outro jeito. Nos relatórios reais apareceram "exigindo cautela na alocação de capital" e "exigindo monitoramento da alavancagem", e na conversa o modelo já tentou comparar ("fica mais diversificada"). Padrão não pega isso sem marcar texto legítimo.

## Objetivo

Uma segunda camada, não determinística, no gateway: um modelo juiz que avalia as respostas dos modelos chamados pela chave da carteira e registra o que leria como recomendação. Primeiro só registrando, para medir antes de deixar bloquear.

Junto com isso, tirar do banco do gateway tudo o que foi configurado pela interface ao longo dos projetos (servidor MCP, agentes A2A, chaves virtuais e o guardrail) e deixar a criação em arquivo e script, para quem clonar o ecossistema subir o gateway igual sem refazer cadastro à mão.

## Fora do escopo

- Trocar o detector em código. Ele continua sendo a barreira obrigatória, porque só ele vê o relatório final e omite o trecho mantendo o ticker no aviso.
- A chave do pipeline. Lá o juiz rodaria em cada uma das cerca de 120 chamadas de um diagnóstico.
- Bloquear resposta nesta etapa.

## Regras

1. O guardrail é do tipo `llm_as_a_judge` do LiteLLM, rodando sobre a resposta, no modo que só registra (`logging_only`), pedido pela carteira em cada chamada de modelo dela. A ligação à chave `carteira_b3` era o plano, mas exige LiteLLM Enterprise (`docs/decisoes/2026-12-10-juiz-de-recomendacao-no-gateway.md`).
2. O juiz usa o alias `gemini-flash` do próprio gateway.
3. A instrução do juiz marca recomendação de compra, venda ou manutenção, preço-alvo, carteira sugerida e juízo de que a carteira ou a posição fica melhor ou pior, mais ou menos arriscada ou diversificada. Descrição de números, fatos e da tese que o investidor declarou não é marcada.
4. O guardrail é montado direto em arquivo (`guardrails.yaml` do `litellm`, incluído no `config.yaml`), a pedido do Igor, para não ter de refazer depois o que fosse cadastrado pela interface.
5. Reprodução do gateway: o que hoje mora só no banco (cadastros e chaves) é levantado nos projetos vizinhos e no gateway, e cada item vai para o `config.yaml` quando o LiteLLM aceitar a forma de arquivo, ou para um script de bootstrap idempotente quando só a API de administração cria. O script lê a master key do `.env` do `litellm`, não imprime chave e pode rodar de novo sem duplicar nada.
6. As chaves virtuais nascem com o valor que cada projeto já tem no próprio `.env`, para nenhum `.env` precisar mudar depois do bootstrap.

## Critérios de aceite

1. O guardrail aparece na listagem do gateway em modo que só registra, uma chamada da carteira que o pede recebe o veredito, e uma chamada que não o pede não passa por ele.
2. Um conjunto de textos com resposta conhecida (as recomendações que o detector pega, o juízo implícito dos relatórios reais e textos neutros do relatório e da conversa) passa pelo juiz, e o resultado (marcou, não marcou, custo e latência a mais) fica registrado no plano, ao lado do que o detector em código achou nos mesmos textos.
3. A configuração está no `config.yaml` do `litellm`, e o gateway sobe com ela sem o cadastro da interface.
4. Existe um inventário, com a origem de cada item (interface, API ou arquivo), de tudo o que o gateway precisa para os projetos funcionarem: servidores MCP e a lista de tools de cada um, agentes A2A, chaves com aliases de modelo, tools, agentes e orçamento, o guardrail e a migração do Postgres.
5. Num gateway limpo, subido à parte com outro nome de projeto do compose e volume próprio (sem tocar no de uso), o bootstrap deixa tudo igual ao inventário, e uma segunda execução não muda nada.
6. O README do `litellm` tem a sequência para quem clona: `.env`, `up`, migração do Postgres e bootstrap, com o que cada projeto vizinho precisa ter no próprio `.env`.

## Decisões e suposições

Decidido pelo Igor em 2026-12-10: duas camadas, a determinística em código e a não determinística no gateway; o guardrail só na chave `carteira_b3`; a montagem pela interface primeiro, para aprender, e a passagem para código depois.

Decidido pelo Igor em 2026-12-10: levantar o que foi feito pela interface nos projetos vizinhos (MCP, A2A, chaves) e deixar a criação em YAML ou script, pensando em quem clona e executa.

Proposto pelo agente: o juiz em `logging_only` antes de qualquer bloqueio, com o `gemini-flash` como modelo; as chaves criadas com o valor que já está no `.env` de cada projeto; o teste do bootstrap num gateway à parte, para não arriscar o banco em uso.
