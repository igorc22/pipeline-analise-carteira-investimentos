# Plano: detector de linguagem de recomendação ampliado

Status: aprovada (2026-12-10)
Data: 2026-12-10
Spec de origem: `docs/specs/2026-12-10-detector-ampliado.md`

Uma fatia (E1) para o agente `implementador`, em haiku, e a medição (E2) pelo principal. Ramo: `feat/detector-ampliado`.

## Ponto de partida

- `src/fluxo_carteira/linguagem.py`: `PADROES` (dicionário rótulo → regex compilada) e `achar_recomendacao(texto) -> list[tuple[str, str]]`, que percorre todos os padrões. Usado em `relatorio.py` (análises do pipeline, avisos e teses de conversa) e em `conversa.py` (parágrafo do modelo).
- `tests/test_linguagem.py`: `test_pega_construcao_de_recomendacao` e `test_nao_acusa_texto_legitimo`, parametrizados.
- O aviso fixo do relatório (`AVISO_FIXO` em `relatorio.py`) diz "Não é recomendação de compra, venda ou manutenção de valor mobiliário." e vários testes do relatório conferem `achar_recomendacao(relatorio) == []`.

## Fatia E1: padrões novos

Arquivos: `linguagem.py` e `test_linguagem.py`.

Regras:

1. Os padrões novos entram em `PADROES` com rótulo próprio: "recomendação como substantivo", "rating", "preço de referência", "imperativo", "conselho de operação" e "oportunidade". Os padrões antigos ficam como estão, menos o "imperativo de venda", que ganha a regra 4.
2. "recomendação como substantivo": `recomendaç(ão|ões)` seguido de `de|para` e `compra|venda|manutenção`, ou seguido de `neutra`.
3. "rating": `(rating|recomendação|classificação)` seguido, até duas palavras depois, de `compra|venda|neutr[oa]|buy|sell|hold|outperform|underperform|overweight|underweight`.
4. "imperativo de venda" e os imperativos novos não contam quando a palavra anterior é `a|da|na|pela|uma|à` (substantivo: "a venda já anunciada").
5. "preço de referência": `preço justo`, `upside` e `potencial de valorização de \d+(,\d+)?\s?%`.
6. "imperativo": `mantenha|reduza|zere|evite|aproveite` como palavra inteira, `realize (o )?lucro` e `(aumente|reduza) (a |sua )?(posição|exposição|participação)`.
7. "conselho de operação": `considere (comprar|vender|reduzir|aumentar)` e `vale a pena (comprar|vender|manter)`.
8. "oportunidade": `oportunidade de compra` e `ponto de entrada`.
9. Negação: para os rótulos novos ("recomendação como substantivo" e "rating"), um achado com `não|nem|sem` nas três palavras antes do início dele não entra na lista. A checagem fica numa função `_negado(texto, inicio) -> bool`.
10. Tudo sem diferença de maiúsculas, com `\b` nas pontas.

Testes, cada um com `# cobre: 2026-12-10-detector-ampliado CA<n>`:

- CA1: um caso por construção das regras 2, 3, 5, 6, 7 e 8 (por exemplo "Mantemos recomendação de compra para ITUB4.", "rating neutro", "Rating: Buy", "preço justo de R$ 40", "upside de 25%", "potencial de valorização de 18%", "Mantenha a posição.", "Reduza a exposição ao setor.", "Realize lucro em WEGE3.", "Considere vender PETR4.", "Vale a pena comprar agora.", "oportunidade de compra", "ponto de entrada").
- CA2: o `AVISO_FIXO` do relatório, `RESPOSTA_FORA_DO_ESCOPO` e `SEM_DIAGNOSTICO` da conversa, "a venda já anunciada da subsidiária", "as vendas cresceram 10%", "venda de ativos", "a recomendação da CVM", "Não é recomendação de compra." e "sem recomendação de venda" não têm achado.

Pronto quando o portão passa e nenhum teste do relatório e da conversa muda de expectativa.

## Fatia E2: medição nos relatórios reais (principal)

1. Os relatórios reais de 2026-12-10 ficam no scratchpad da sessão (`diagnostico_fase4_logs.md`, `memoria_1.md`, `memoria_2.md` e `memoria_3.md`). Para cada um, separar a seção `## Análise por ação` em blocos por ticker e rodar o detector antigo (da `main`) e o novo em cada bloco.
2. Registrar aqui: quantos blocos cada versão marca, o rótulo e o trecho de cada achado novo, e a leitura manual de cada um (recomendação de verdade ou falso positivo).
3. Falso positivo vira caso negativo no teste e ajuste de padrão, e a medição roda de novo.

## Riscos

- Mais padrões omitem mais análises do pipeline no relatório. O efeito é medido na E2 antes do merge.
- Juízo implícito continua passando; é o papel da camada no gateway.
