# Spec: detector de linguagem de recomendação ampliado

Status: aprovada (o Igor pediu a ampliação em 2026-12-10, como camada determinística)
Data: 2026-12-10
Plano: `docs/planos/2026-12-10-detector-ampliado.md`

## Problema

O detector (`src/fluxo_carteira/linguagem.py`) é a barreira em código contra linguagem de recomendação no relatório, no parágrafo da conversa e nas teses extraídas. Na revisão da fase 3, o `revisor-regulatorio` apontou que ele deixa passar recomendação dita como substantivo ou rating ("recomendação de compra", "rating neutro"), imperativos além de "compre" e termos como "preço justo" e "upside", e que ele marca errado "a venda já anunciada". Desde então, a conversa passou a pôr texto de modelo no caminho do investidor.

## Objetivo

Ampliar os padrões para cobrir esses casos, sem marcar o aviso fixo do próprio relatório nem termo financeiro comum, e medir o efeito nos textos reais do pipeline.

## Fora do escopo

- Juízo comparativo ou recomendação implícita ("fica mais diversificada", "a tese segue de pé"). Isso não se pega com padrão sem marcar texto legítimo, e fica para a camada não determinística, no gateway, com spec própria.
- Mudar o que acontece quando o detector acha algo. O relatório continua omitindo o trecho com o ticker no aviso, e a conversa continua tirando o parágrafo.

## Regras

1. Recomendação como substantivo ou rating: "recomendação de/para compra, venda ou manutenção", "recomendação neutra", "rating de compra", "classificação de venda", "rating neutro" e os ratings em inglês que aparecem em relatório de analista (buy, sell, hold, outperform, underperform, overweight, underweight) quando vêm depois de "rating", "recomendação" ou "classificação".
2. Negação: um achado das regras novas que tenha "não", "nem" ou "sem" nas três palavras antes dele não conta. O aviso fixo ("Não é recomendação de compra, venda ou manutenção") continua sem achado.
3. Preço de referência: "preço justo", "upside" e "potencial de valorização de <número>%".
4. Imperativos: "venda", "mantenha", "reduza", "zere", "evite", "aproveite", "realize lucro" e "aumente" ou "reduza" seguidos de "posição", "exposição" ou "participação"; "considere comprar, vender, reduzir ou aumentar"; "vale a pena comprar, vender ou manter"; "oportunidade de compra" e "ponto de entrada".
5. Falso positivo conhecido: "venda" depois de artigo ou preposição ("a venda", "da venda", "na venda", "pela venda", "uma venda") é substantivo e não conta.
6. Os padrões antigos continuam.

## Critérios de aceite

1. Pendente. Cada construção das regras 1, 3 e 4 tem um caso de teste que o detector marca.
2. Pendente. O aviso fixo do relatório, as respostas fixas da conversa, "a venda já anunciada", "as vendas cresceram 10%", "venda de ativos", "a recomendação da CVM" e "não é recomendação de compra" não são marcados.
3. Pendente. Os relatórios reais do pipeline guardados em 2026-12-10 são medidos antes e depois, e o resultado (análises omitidas e o trecho que disparou) fica registrado no plano, com cada achado novo conferido à mão como recomendação de verdade ou falso positivo.
