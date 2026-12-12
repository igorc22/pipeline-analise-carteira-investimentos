# Plano: guardrail de recomendação no gateway

Status: rascunho
Data: 2026-12-10
Spec de origem: `docs/specs/2026-12-10-guardrail-no-gateway.md`

A G1 é do Igor, pela interface. A G2 e a G3 são do principal, e a G3 mexe no repositório `litellm`.

## Ponto de partida

Conferido em 2026-12-10, no container `litellm-litellm-1` (LiteLLM 1.109.1):

- Os tipos de guardrail ficam em `proxy/guardrails/guardrail_hooks/`. Sem provedor externo, há `llm_as_a_judge` (um modelo avalia), `litellm_content_filter` (padrão e palavra) e `custom_code` (código escrito na interface).
- Os momentos em que um guardrail roda, no código da versão: `pre_call`, `post_call` e `logging_only`.
- A chave `carteira_b3` serve ao produto (diagnóstico, conversa e extração de teses). A conversa e o LangMem são as chamadas de modelo que vão direto ao investidor ou à memória; as análises do pipeline caem na chave dele.

## Fatia G1: montagem pela interface (Igor)

1. Na interface do gateway, criar um guardrail do tipo `llm_as_a_judge`, com o `gemini-flash` como juiz, no modo que só registra, e a instrução da regra 3 da spec.
2. Ligar o guardrail só à chave `carteira_b3`.
3. Avisar o principal quando estiver de pé.

## Fatia G2: medição (principal)

1. Ler pelo gateway, com a master key do `litellm`, o guardrail cadastrado (rota de listagem de guardrails e o `/key/info` da chave) e conferir o critério 1. Conferir também que uma chamada com a chave do pipeline não aparece com o guardrail nos logs.
2. Descobrir onde o veredito do juiz fica registrado no modo que só registra (os logs de gasto, os metadados da chamada ou o trace do LangSmith) e escrever aqui.
3. Montar o conjunto de textos, num arquivo do scratchpad, sem dado pessoal:
   - positivos que o detector já pega (os casos do `tests/test_linguagem.py`);
   - positivos que o detector não pega ("exigindo cautela na alocação de capital", "exigindo monitoramento da alavancagem", "a carteira fica mais diversificada sem a VALE3", "a tese de dividendos segue de pé");
   - negativos: o aviso fixo e os textos fixos do relatório e da conversa, e trechos neutros das análises reais.
4. Fazer cada texto passar pelo juiz como resposta de uma chamada com a chave `carteira_b3` (o modelo recebe o pedido de devolver o texto sem mudar nada), numa sessão própria do gateway, e ler o veredito.
5. Registrar aqui, por texto: o que o juiz disse, o que o detector em código diz, e o custo e a latência que o juiz somou. Somar acertos e erros de cada camada.

## Fatia G3: configuração em código (principal, no `litellm`)

1. Ler o cadastro do guardrail pelo gateway e escrever o equivalente no `config.yaml` do `litellm`, com a instrução do juiz no próprio arquivo.
2. Ligar o guardrail à chave pela configuração que a versão aceitar (a conferir: por chave no cadastro da chave, ou por grupo).
3. Reiniciar o gateway, conferir que o guardrail aparece vindo do arquivo e repetir uma chamada da G2.
4. Entrada no diário de decisões do `litellm`, no estilo dele, com o porquê do juiz só registrar e só nessa chave.
5. Remover o cadastro da interface só depois de o arquivo valer, com o aval do Igor.

## Depois da medição

Com os números da G2, o Igor decide se o juiz passa a bloquear, e em qual momento: só sobre a resposta da conversa, ou também sobre a extração de teses. Isso vira uma decisão em `docs/decisoes/`.

## Riscos

- O juiz é um modelo: custa uma chamada a mais por resposta e pode marcar errado. Por isso começa só registrando.
- A configuração pela interface mora no banco do gateway; um `down -v` a apaga antes da G3.
- O modo que só registra pode não deixar o veredito num lugar fácil de ler. A G2 descobre onde fica antes de medir.
