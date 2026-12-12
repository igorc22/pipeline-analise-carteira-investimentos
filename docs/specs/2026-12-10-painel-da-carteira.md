# Spec: painel da carteira em Streamlit

Status: implementada (2026-12-10)
Data: 2026-12-10
Plano: `docs/planos/2026-12-10-painel-da-carteira.md`

## Problema

O diagnóstico, a conversa e a memória só existem pela CLI dentro do container. Para usar, o investidor precisa montar um arquivo de perguntas e ler markdown no terminal, e não vê o que já está gravado sobre ele.

## Objetivo

Uma tela simples, no molde do painel do `pipeline-inteligencia-financeira-b3` (Streamlit, um arquivo de app, abas, `st.status` com o andamento), que escolhe a carteira, roda o diagnóstico com o andamento ao vivo, conversa sobre o último diagnóstico e mostra a memória do investidor.

## Fora do escopo

- Montar ou editar a carteira, o perfil, as restrições e as teses na tela. Por ora a fonte continua sendo o YAML; a entrada pela tela vem depois e entra pelo mesmo objeto `Carteira` que o leitor monta hoje, sem mudar o diagnóstico.
- Login, vários usuários e acesso fora da máquina.
- Gráficos além das tabelas que o relatório já tem.

## Regras

1. Carteira: a tela lista os arquivos de `carteiras/` (o volume de só leitura do container) e aceita o envio de um YAML. O YAML enviado é lido em memória, pelo mesmo `ler_carteira`, e nunca é gravado em disco. Erro de leitura aparece na tela com a mensagem do leitor.
2. Diagnóstico: o botão de rodar avisa antes o custo e o tempo (cerca de US$ 0,16 e de 3 a 4 minutos, pelas execuções reais). Enquanto roda, o `st.status` mostra cada etapa e cada análise que termina, com o ticker e o estado. No fim, o relatório em markdown, como a CLI o monta, e o download em `.md`.
3. Último diagnóstico: sem rodar nada, a tela mostra a data e os números do último diagnóstico gravado (peso por ativo e por setor e as métricas de concentração e risco). O relatório completo não fica gravado, porque traz texto do pipeline, que a regra do projeto mantém fora da memória; ele existe só na sessão da tela depois de rodar.
4. Conversa: um chat sobre o último diagnóstico, com o mesmo `conversa.py` da CLI, numa thread por sessão da tela, com o id da thread visível. Um botão encerra a conversa e grava as teses ditas, mostrando quantas.
5. Memória: o perfil gravado, as restrições, as teses do YAML e as registradas a partir de conversa, e as datas do histórico de diagnósticos.
6. Sem `CARTEIRA_MEMORIA_URL`, o diagnóstico roda com o aviso de memória desligada, e as abas de conversa e de memória dizem que precisam da memória.
7. O painel é um serviço do compose da carteira na `agentes-net`, publicado só em `127.0.0.1`, numa porta diferente da do painel do pipeline. Tudo sai pelo gateway, como na CLI.

## Critérios de aceite

1. Num teste com `AppTest` e um grafo falso, escolher a carteira de exemplo e rodar mostra o relatório e o botão de download, e o aviso de custo aparece antes.
2. Um YAML enviado com ticker fora do formato mostra o erro do leitor, e nenhum arquivo é criado em `carteiras/`.
3. Com um store em memória com um diagnóstico gravado, a aba de diagnóstico mostra a data e os pesos sem rodar nada.
4. Na aba de conversa, "e se eu tirar a VALE3?" devolve a tabela recalculada, e encerrar grava as teses.
5. A aba de memória mostra o perfil, as teses e o histórico.
6. O painel sobe no container, o `/_stcore/health` responde, e um diagnóstico e uma conversa reais rodam pela tela.

## Decisões e suposições

Decidido pelo Igor em 2026-12-10: Streamlit no molde do projeto irmão, simples e funcional, com o YAML como fonte por ora e a entrada da carteira pela tela depois.

Proposto pelo agente: a porta `127.0.0.1:8502` (a `8501` é a do painel do pipeline); o relatório completo só na sessão da tela; uma thread de conversa por sessão da tela.

Revisão do layout, escolhida pelo Igor na tela em 2026-12-11, sem mudar as regras nem os critérios acima:

- Último diagnóstico: cinco cartões com contorno (volatilidade anual, VaR 95% de um dia, beta contra o IBOV, cinco maiores posições e posições efetivas), o peso por ativo e por setor lado a lado em barras ou em rosca, num controle que vale para os dois, e as métricas em três grupos (concentração, risco e retorno). Métrica que não estiver em nenhum grupo cai em "Outras", para não sumir da tela.
- Os dois gráficos ficam em caixas de 420 px de altura, que rolam quando o número de posições passa do que cabe. A barra tem 28 px em qualquer carteira, e a mesma altura nas duas caixas deixa os expansores "Ver em tabela" alinhados. O rótulo dos percentuais sai com vírgula decimal, escrito pelo código.
- Memória: os limites e o horizonte em cartões, as teses do YAML (com o indicador) ao lado das ditas na conversa, e o histórico como tabela, do mais recente para o mais antigo, com a data, a hora da gravação no fuso de Brasília, a sessão e os números de risco de cada diagnóstico. Com mais de 10 linhas, a tabela rola numa caixa.
