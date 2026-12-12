"""Evidência da execução real da carteira (critério 9), que roda à mão porque gasta LLM.

O teste não roda nada pelo gateway: ele confere que o container enxerga as carteiras e que a execução
real ficou registrada no plano das fases, com a sessão que agrupa o custo no gateway.
"""

from pathlib import Path

RAIZ = Path(__file__).parent.parent


# cobre: 2026-11-16-carteira-diagnostico CA9
def test_execucao_real_registrada_e_carteiras_montadas_no_container():
    compose = (RAIZ / "docker-compose.yml").read_text(encoding="utf-8")
    assert "./carteiras:/app/carteiras:ro" in compose
    fases = (RAIZ / "docs" / "planos" / "2026-11-16-fases-da-carteira.md").read_text(encoding="utf-8")
    assert "sessão `carteira-exemplo-7636f1dd`" in fases


# cobre: 2026-12-09-metricas-da-carteira CA9
def test_execucao_real_da_fase_4_registrada():
    fases = (RAIZ / "docs" / "planos" / "2026-11-16-fases-da-carteira.md").read_text(encoding="utf-8")
    assert "sessão `carteira-exemplo-cf7a14a3`" in fases
    assert "com os 12 ativos, o IBOV e o CDI" in fases


# cobre: 2026-12-10-memoria-da-carteira CA1
# cobre: 2026-12-10-memoria-da-carteira CA6
def test_execucao_real_da_memoria_registrada():
    fases = (RAIZ / "docs" / "planos" / "2026-11-16-fases-da-carteira.md").read_text(encoding="utf-8")
    assert "sessões `carteira-exemplo-da95f071` e `carteira-exemplo-126105bf`" in fases
    assert "não devolveu o mesmo texto gravado em `cvm_docs`" in fases


# cobre: 2026-12-10-memoria-da-carteira CA4
# cobre: 2026-12-10-memoria-da-carteira CA5
# cobre: 2026-12-10-memoria-da-carteira CA7
def test_execucao_real_da_conversa_registrada():
    plano = (RAIZ / "docs" / "planos" / "2026-12-10-conversa-da-carteira.md").read_text(encoding="utf-8")
    assert "Um segundo processo com `--thread` retomou a mesma thread" in plano
    assert "nenhuma linha de `checkpoints`, `checkpoint_blobs`, `checkpoint_writes` e `store` tem" in plano


# cobre: 2026-12-10-painel-da-carteira CA6
def test_execucao_real_do_painel_registrada():
    plano = (RAIZ / "docs" / "planos" / "2026-12-10-painel-da-carteira.md").read_text(encoding="utf-8")
    assert "Diagnóstico `painel-exemplo-e22154da`, disparado pelo botão" in plano
    compose = (RAIZ / "docker-compose.yml").read_text(encoding="utf-8")
    assert '"--browser.gatherUsageStats", "false"' in compose
    assert '"127.0.0.1:8502:8501"' in compose



# cobre: 2026-12-10-guardrail-no-gateway CA4
# cobre: 2026-12-10-guardrail-no-gateway CA5
# cobre: 2026-12-10-guardrail-no-gateway CA6
def test_bootstrap_do_gateway_registrado():
    plano = (RAIZ / "docs" / "planos" / "2026-12-10-guardrail-no-gateway.md").read_text(encoding="utf-8")
    assert "G4 feita: `bootstrap/inventario.md`" in plano
    assert "a segunda execução não mudou nada" in plano
    exemplo = (RAIZ / ".env.example").read_text(encoding="utf-8")
    assert "CARTEIRA_MEMORIA_URL" in exemplo


# cobre: 2026-12-10-guardrail-no-gateway CA1
# cobre: 2026-12-10-guardrail-no-gateway CA2
# cobre: 2026-12-10-guardrail-no-gateway CA3
def test_juiz_de_recomendacao_registrado():
    from fluxo_carteira.llm import criar_llm

    assert criar_llm().extra_body == {"guardrails": ["juiz-de-recomendacao"]}
    plano = (RAIZ / "docs" / "planos" / "2026-12-10-guardrail-no-gateway.md").read_text(encoding="utf-8")
    assert "Segunda medição, com o critério novo: o juiz marcou as 5 explícitas e os 5 implícitos" in plano

