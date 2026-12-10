# Spec: diagnóstico de carteira

Status: implementada (2026-12-09)
Data: 2026-11-16 (revista em 2026-12-08)
Plano: `docs/planos/2026-11-16-fases-da-carteira.md`

## Problema

Quem tem de 10 a 15 ações da B3 não enxerga a carteira como um todo. A análise de uma ação existe (pipeline de inteligência financeira), mas ninguém junta as análises, os pesos e os limites que o próprio investidor declarou.

## Objetivo

Receber as posições de uma carteira, pedir a análise de cada ação ao pipeline por A2A e devolver um relatório rotulado `[Diagnóstico da Carteira]`, com o peso de cada posição e de cada setor contra os limites que o investidor declarou.

## Fora do escopo

- Recomendar compra, venda, preço-alvo ou carteira sugerida. As Resoluções CVM 19 e 20 regulam quem recomenda valor mobiliário, e este projeto fica de fora delas. O bloco de alocação mostra a distância entre a carteira e a alocação-alvo que o investidor declarou, e para aí.
- Executar ordens ou ler conta de corretora.
- Métricas de risco do nível da carteira (correlação, VaR, drawdown, beta). Dependem do estudo do Igor e não têm spec ainda.
- Memória do investidor (diagnóstico que cita o que mudou desde o anterior, restrições guardadas entre sessões). Depende do estudo de frameworks (`docs/specs/2026-12-08-estudo-de-memoria.md`) e terá spec própria. Aqui o perfil é só o que vem no arquivo da carteira.

## Regras de negócio

1. Peso por ativo: valor de mercado da posição (quantidade vezes cotação) dividido pelo valor total da carteira, comparado com o limite por ativo do perfil.
2. Peso por setor: a mesma conta agrupada pelo campo `setor` devolvido por `get_company_profile`, comparada com o limite por setor do perfil. O `subsetor` aparece só como informação. Ativo sem `setor` vai para o grupo "sem setor informado", que vira aviso e não é comparado com limite (`docs/decisoes/2026-12-07-peso-por-setor-usa-setor.md`).
3. As duas regras são funções puras, testadas sem rede. O LLM redige em cima dos números prontos e não recalcula nenhum.
4. Posição sem cotação vira aviso e fica fora da soma, com `None` no peso.
5. Um ativo que falha não derruba a carteira. Timeout ou erro numa análise vira aviso com o ticker e a causa. O timeout é de 180 segundos por ativo, contado a partir do início da análise, com no máximo 4 análises ao mesmo tempo (`docs/decisoes/2026-12-09-janela-4-e-timeout-180.md`).

## Perfil do investidor nesta spec

Três campos, lidos do mesmo arquivo da carteira: `investidor_id`, `limite_ativo_pct` e `limite_setor_pct`, em percentual (`15,0`, não `0,15`). Cada arquivo em `carteiras/` simula um investidor, e o `investidor_id` o identifica. Não há login nem outro usuário: é um estudo de caso, e o id só serve de chave para a memória que o estudo vai escolher. Campo ausente vale `None`, e a regra correspondente vira aviso de limite não declarado, sem comparação.

## Restrições

- LLM, A2A e MCP saem pelo gateway LiteLLM, com alias de modelo e chave virtual. Não há caminho alternativo, e se o gateway cair a carteira para.
- Texto de fonte externa (notícia, página web) entra em prompt dentro de `<conteudo_externo fonte="..." ticker="...">` e nunca é gravado na memória de longo prazo.
- Carteira real é dado pessoal. Só `carteiras/exemplo.yaml` é versionado.
- Campo sem dado é `None`, nunca `0`.

## Critérios de aceite

Cada critério fica como pendente até existir o teste que o cobre. Quando o teste entra, a marca sai e o teste cita o critério.

1. O leitor de `carteiras/*.yaml` devolve as posições da carteira de exemplo (12 ações) e recusa, citando o ticker, o ticker fora do formato da B3, o ticker repetido e a quantidade que não seja positiva.
2. O peso por ativo da carteira de exemplo soma 100%, com tolerância de arredondamento, e nenhuma posição passa de 15%. A variante concentrada dos testes passa de 15%.
3. O peso por setor agrupa pelo setor de `get_company_profile`. A carteira de exemplo não passa de 30% em nenhum setor, mesmo com quatro pares de papéis no mesmo setor (cada par fica perto de 16,7%, entre 16,4% e 17,9% com as cotações dos testes), e a variante concentrada passa.
4. Posição sem cotação aparece como aviso, com peso `None` e fora da soma. Ativo sem setor aparece no grupo "sem setor informado", como aviso e sem comparação com limite.
5. O relatório traz o rótulo `[Diagnóstico da Carteira]`, o aviso fixo de que o texto não é recomendação e a distância até cada limite declarado.
6. O relatório não contém construção de recomendação (compra, venda, preço-alvo, carteira sugerida).
7. Com um ativo falhando num teste com gateway falso, os demais saem no relatório e o ativo com falha vira aviso com ticker e causa.
8. Nenhuma chamada de produto vai a provedor, pipeline ou MCP fora do endereço do gateway.
9. Uma execução real da carteira de exemplo sai por CLI dentro do container, com o custo da carteira e o de cada análise agrupados no gateway.

Os limites de 15% por ativo e 30% por setor são do investidor fictício do exemplo. Numa carteira equilibrada de 12 ações, cada posição fica perto de 8,3%.

## Decisões tomadas e pergunta em aberto

- As posições vêm de YAML escrito à mão, em `carteiras/exemplo.yaml` na fase 2, com `ticker`, `quantidade` e `preco_medio`. A importação do extrato da B3 fica para depois do grafo.
- Vários investidores, sem login: cada arquivo de `carteiras/` simula um, com o `investidor_id` no cabeçalho.
- O modelo é o `gemini-flash`, o alias barato que os outros projetos usam. O fallback fica na configuração do gateway e não é decidido aqui.

O valor de N da janela deslizante foi decidido em 2026-12-09 com dados da primeira execução real: 4 análises por vez (`docs/decisoes/2026-12-09-janela-4-e-timeout-180.md`).
