# Plano: painel da carteira em Streamlit

Status: implementada (2026-12-10)
Data: 2026-12-10
Spec de origem: `docs/specs/2026-12-10-painel-da-carteira.md`

Fatias P2 a P4 para o agente `implementador`, em haiku; P1 e P5 do principal. Ramo: `feat/painel-da-carteira`.

## Ponto de partida

- Painel irmão (`pipeline-inteligencia-financeira-b3`): `dashboard/app.py` com `st.set_page_config`, `st.tabs`, `st.status` mostrando os passos e `st.download_button`; testado com `streamlit.testing.v1.AppTest` e um grafo falso, com o socket liberado só para o localhost por fixture; Dockerfile com `EXPOSE 8501`, healthcheck em `/_stcore/health` e `CMD ["streamlit", "run", "dashboard/app.py"]`; compose publicando `127.0.0.1:8501:8501`.
- Carteira: `cli.py` tem `diagnosticar_carteira` e `conversar` (o laço de perguntas e a extração de teses no fim); `grafo.py` tem `diagnosticar(...)` com `ainvoke`; `conversa.py` tem `construir_conversa`, `mensagem_do_investidor`, `extrair_teses` e `abrir_checkpointer`; `memoria.py` tem `abrir_store`, `ler_ultimo_diagnostico`, `ler_teses_da_conversa` e os namespaces. O compose tem um serviço `carteira`, sem porta, na `agentes-net`, com `./carteiras` montado só para leitura.

## Fatia P1: dependência e container (principal)

1. `streamlit` nas dependências de execução, com o lock conferido (nenhuma versão de produção pode mudar).
2. Dockerfile: copia `dashboard/` para a imagem; o `.dockerignore` libera a pasta.
3. Compose: serviço `painel`, mesma imagem, comando `streamlit run dashboard/app.py --server.port 8501 --server.address 0.0.0.0`, porta `127.0.0.1:8502:8501`, healthcheck em `/_stcore/health`, `env_file` e `LITELLM_BASE_URL` como o `carteira`, o volume `./carteiras` só para leitura e `develop.watch` sincronizando `src/` e `dashboard/`.

## Fatia P2: funções que a tela e a CLI compartilham

Arquivos: `grafo.py`, `conversa.py`, `cli.py` e testes.

1. `diagnosticar(..., ao_avancar: Callable[[str, dict], None] | None = None)`: com `ao_avancar`, o grafo roda com `astream(..., stream_mode="updates")` e chama `ao_avancar(nome_do_no, atualizacao)` a cada nó que termina; o retorno continua sendo o relatório. Sem `ao_avancar`, nada muda.
2. Em `conversa.py`, `perguntar(grafo, thread, investidor_id, texto) -> str` (manda a mensagem limpa e devolve o texto da última `AIMessage`) e `encerrar_conversa(grafo, thread, llm, store, investidor_id, data) -> int` (extrai e grava as teses da thread, devolvendo quantas). A CLI `conversar` passa a usar as duas, sem mudar a saída.

Testes: o `ao_avancar` recebe os nós do diagnóstico com os servidores falsos; `perguntar` e `encerrar_conversa` com `InMemorySaver`, `InMemoryStore`, `FakeListChatModel` e o `extrair_teses` trocado por `monkeypatch`; os testes da CLI continuam passando.

## Fatia P3: o app

Arquivos novos: `__init__.py` e `app.py` numa pasta nova `dashboard` na raiz, e `test_app.py` numa pasta nova `dashboard` dentro dos testes.

1. Barra lateral: seleção da carteira (os `.yaml` de `carteiras/` e um `st.file_uploader` de YAML, lido com `ler_carteira` a partir de um arquivo temporário apagado logo depois, ou de uma função `ler_carteira_de_texto` que o P3 acrescenta ao `leitor.py`, preferível por não tocar o disco), o investidor e se a memória está ligada.
2. Abas: "Diagnóstico", "Conversa" e "Memória".
3. Diagnóstico: o último diagnóstico gravado (data e tabelas de peso e as métricas) quando houver; o aviso de custo e o botão; ao rodar, `st.status` com "coletando cotações, setores e histórico", cada análise que termina ("VALE3: concluída") e "montando o relatório"; depois o relatório com `st.markdown` e o `st.download_button` do `.md`. O relatório fica em `st.session_state`.
4. Conversa: o histórico em `st.chat_message`, a entrada em `st.chat_input`, a thread em `st.session_state` (criada como na CLI), o id da thread em `st.caption` e o botão "Encerrar e registrar teses".
5. Memória: o perfil (limites, horizonte, restrições e acompanhamento), as teses do YAML e as de conversa, e as datas do histórico.
6. Sem `CARTEIRA_MEMORIA_URL`, as abas de conversa e de memória mostram "precisa da memória: defina CARTEIRA_MEMORIA_URL", e o diagnóstico roda com o aviso de memória desligada.
7. O store e o checkpointer são abertos por função com `st.cache_resource`, para não abrir conexão a cada interação.

Testes com `AppTest`, a fixture de socket do painel irmão, os clientes trocados por falsos e um `InMemoryStore`: os critérios 1 a 5 da spec.

## Fatia P4: leitura do YAML sem disco

Se a P3 precisar, `ler_carteira_de_texto(texto, nome) -> Carteira` em `leitor.py`, com o mesmo tratamento de erro de `ler_carteira`, que passa a usá-la. Teste: um YAML com ticker fora do formato dá `CarteiraInvalida` com a mensagem, e nenhum arquivo é criado.

## Fatia P5: execução real e documentos (principal)

1. `docker compose up -d --build painel`, o healthcheck saudável e uma conferência da tela pelo navegador: um diagnóstico real e uma conversa real, com captura de tela.
2. `revisor-regulatorio` sobre os textos novos da tela (aviso de custo, rótulos e mensagens).
3. AGENTS (comandos, estrutura e vizinhos), README, fases (interface na fase 6) e memória.

## Resultado da execução real (P5)

Em 2026-12-10, com o painel no container (`docker compose up -d --build painel`, saudável, `/_stcore/health` com 200) e conferido no navegador:

- A página abriu com o último diagnóstico gravado (data, pesos por ativo e por setor e as métricas).
- Conversa `conversa-exemplo-48d11f57`: "e se eu tirar a B3SA3?" devolveu o recálculo com os limites de 15,0% e 30,0%, por US$ 0,0007.
- Diagnóstico `painel-exemplo-e22154da`, disparado pelo botão: o aviso de custo apareceu antes ("Esta carteira tem 12 ações"), o `st.status` mostrou cada análise que terminava, e o relatório saiu completo, com as seções de memória, a comparação com o anterior, a restrição, as teses (inclusive a registrada a partir de conversa) e o download. Custou US$ 0,183 em 441 chamadas.
- O detector ampliado omitiu duas análises, RADL3 e SUZB3. A da SUZB3 não pôde ser conferida: o texto omitido não fica guardado, e uma análise nova da mesma ação não tinha nada que o detector marque.
- Dois defeitos achados e corrigidos na hora: a telemetria do Streamlit vinha ligada por padrão ("Collecting usage statistics" no log), e a tela mostrava o estado interno da análise ("concluida"). A telemetria foi desligada no comando do compose (`--browser.gatherUsageStats false`), e o estado passou a sair em português.

## Riscos

- O Streamlit é síncrono e o diagnóstico é assíncrono e leva minutos. O app roda o `diagnosticar` com `asyncio.run` dentro do clique, e a página fica ocupada até o fim, como no painel irmão.
- O painel não tem login: publicado só em `127.0.0.1`, e cada diagnóstico gasta.
