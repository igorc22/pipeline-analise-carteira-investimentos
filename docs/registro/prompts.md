# Registro de prompts

Cada entrada guarda o pedido feito ao agente, o que ele fez e o que a verificação disse. É a prova de processo do uso de IA no projeto, e a matéria-prima do registro de eficiência. Os pedidos aparecem resumidos, e não transcritos. Antes de listar uma entrada nova, confira que ela traz a verificação, e não só a intenção.

## Padrões fixos

Plano antes de código:

```
Leia <spec e arquivos citados>. Não escreva código ainda. Entregue um plano com:
a estrutura de arquivos e a responsabilidade de cada um, onde termina a parte
determinística e começa a de LLM, o plano de testes e as suposições que ainda não
estão na spec. Depois pare e espere o aval.
```

Depuração:

```
<erro ou saída>. Diagnostique a causa raiz primeiro, em uma ou duas frases. Depois
proponha o menor conserto, sem refatorar o que não é o problema.
```

## Entradas

### 2026-12-07, harness de desenvolvimento

1. Pedido: planejar o upgrade do projeto para ter um harness mais eficiente, no formato de um laboratório. Feito: levantamento do que existia (evals do clone, custo no gateway) e uma pergunta sobre o uso que o Igor faria do laboratório. Verificação: nenhuma, só leitura.
2. Pedido: harness com subagents, skills e contexto melhor, aproveitando os evals que já existem, e que demonstre uso eficiente de IA. Feito: proposta de camadas e a descoberta de que o `.gitignore` escondia o harness. Verificação: leitura dos docs do Antigravity.
3. Pedido: harness neutro entre Antigravity e Claude e uma memória do projeto estruturada. Feito: `.agents/` como fonte, `.claude/` gerado, e `docs/memoria/`. Verificação: teste de divergência.
4. Pedido: estressar o harness. Feito: achado de que a spec e o `AGENTS.md` diziam, sem prova, que o MCP não devolvia setor. Verificação: leitura do código do MCP, que já tinha `get_company_profile` com `setor` e `subsetor`. Origem da skill `conferir-vizinho`.
5. Pedido: rodar testes antes do merge. Feito: hooks do git, com eval com LLM fora do portão. Verificação: hooks rodados à mão, 51 testes passando.
6. Pedido: revisar a spec e o plano de fases. Feito: correção da regra do setor, do timeout e do cliente MCP. Verificação: conferência de `config.yaml` do gateway e dos fixtures do MCP.
7. Pedido: olhar um repositório externo em busca de ideias de harness. Feito: lista de ideias adotadas e descartadas, e a implementação delas. Verificação: testes do harness.
