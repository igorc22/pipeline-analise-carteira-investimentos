# Decisão: o juiz de recomendação do gateway é pedido pela carteira em cada chamada e só registra

Status: vigente
Data: 2026-12-10
Decidido por: Igor

## Decisão

- A camada não determinística contra recomendação é um guardrail `llm_as_a_judge` do LiteLLM, o `juiz-de-recomendacao`, definido em arquivo (`guardrails.yaml` do `litellm`, incluído no `config.yaml`), com o `gemini-flash` como juiz e um critério em português.
- Ele roda em `logging_only` com `on_failure: log`: julga a resposta depois de ela sair, sem atrasar nem bloquear, e o veredito vai para os logs de gasto da chamada, no campo `guardrail_information`.
- A carteira pede o juiz no corpo de cada chamada de modelo (`extra_body={"guardrails": ["juiz-de-recomendacao"]}` em `criar_llm`), o que cobre a conversa e a extração de teses. A chave do pipeline não usa o juiz.
- A camada determinística continua sendo o detector em código, que é a barreira obrigatória.

## Motivo

Numa medição de 2026-12-10 com 20 textos de resposta conhecida (`docs/planos/2026-12-10-guardrail-no-gateway.md`), depois de um ajuste no critério, o juiz marcou as 5 recomendações explícitas e os 5 juízos implícitos ("exige cautela na alocação de capital", "a carteira fica mais diversificada e menos arriscada", "a tese de dividendos segue de pé") e não marcou nenhum dos 10 textos neutros, entre eles o aviso fixo do relatório e as respostas da conversa. O detector em código, nos mesmos textos, marcou só as 5 explícitas. O juiz levou de 0,7 a 1,2 s por texto, depois da resposta.

## Tentativas que falharam

- Ligar o juiz à chave `carteira_b3`, pela API ou pela interface: o gateway responde 403, porque guardrail por chave é recurso do LiteLLM Enterprise.
- O critério com peso 1: a versão 1.109.1 exige que os pesos somem 100 e, sem isso, sobe sem o guardrail, só com um aviso no log.
- O primeiro critério deixava passar "exige cautela", "exige monitoramento" e "a tese segue de pé". Ele passou a proibir aconselhar postura e avaliar a tese.

## Alternativas descartadas

- Licença Enterprise (inclusive a de teste): pede conta e chave de licença, fora do escopo de um projeto de estudo.
- `default_on: true`: o juiz rodaria em toda chamada do gateway, inclusive nas cerca de 120 do pipeline por diagnóstico.
- Montar pela interface: o cadastro ficaria só no banco e teria de ser refeito em arquivo.

## Limites conhecidos

- O juiz depende de a carteira pedir: o gateway não o impõe. Um cliente que não mande o campo fica sem o juiz.
- O gasto da chamada do próprio juiz não aparece nos logs de gasto do gateway, nem na sessão nem fora dela; ele só aparece na conta do provedor.

## Quando reabrir

- Se o Igor quiser que o juiz bloqueie: aí ele passa de `logging_only` para `post_call` com `on_failure: block`, e a escolha entre licença e `default_on` volta à mesa.
- Se uma versão nova do LiteLLM liberar guardrail por chave sem licença.
- Se o juiz marcar texto neutro no uso real.
