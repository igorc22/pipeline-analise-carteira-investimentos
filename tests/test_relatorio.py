"""Testes do relatório da carteira: função pura, sem rede, sem relógio e sem LLM."""

from fluxo_carteira.a2a_b3 import ResultadoAnalise
from fluxo_carteira.linguagem import achar_recomendacao
from fluxo_carteira.modelos import Carteira, PerfilInvestidor, Posicao
from fluxo_carteira.pesos import peso_por_ativo, peso_por_setor
from fluxo_carteira.relatorio import AVISO_FIXO, OMITIDO, montar_relatorio

COTACOES = {"VALE3": 65.0, "ITUB4": 35.0}
SETORES = {"VALE3": "Materiais Básicos", "ITUB4": "Serviços Financeiros"}

SAIDA_ESPERADA = """[Diagnóstico da Carteira]

Este texto é um diagnóstico dos pesos e dos limites declarados pelo investidor e das análises de cada ação, geradas por um pipeline automatizado. A comparação com os limites descreve a carteira e não indica operação. Não é recomendação de compra, venda ou manutenção de valor mobiliário.

## Pesos por ativo

| Ativo | Quantidade | Valor | Peso | Situação |
| :--- | ---: | ---: | ---: | :--- |
| VALE3 | 100 | R$ 6.500,00 | 65,0% | acima do limite em 50,0 p.p. |
| ITUB4 | 100 | R$ 3.500,00 | 35,0% | acima do limite em 20,0 p.p. |

Valor total considerado: R$ 10.000,00. Limite declarado por ativo: 15,0%.

## Pesos por setor

| Setor | Ativos | Valor | Peso | Situação |
| :--- | :--- | ---: | ---: | :--- |
| Materiais Básicos | VALE3 | R$ 6.500,00 | 65,0% | acima do limite em 35,0 p.p. |
| Serviços Financeiros | ITUB4 | R$ 3.500,00 | 35,0% | acima do limite em 5,0 p.p. |

Limite declarado por setor: 30,0%.

## Análise por ação

### VALE3

Resumo: Resumo

Riscos:
- liquidez

### ITUB4

análise indisponível: falhou

## Avisos

- ITUB4: análise falhou: Erro ao analisar ITUB4: RuntimeError
"""


def _carteira(limite_ativo_pct=15.0, limite_setor_pct=30.0) -> Carteira:
    return Carteira(
        perfil=PerfilInvestidor(
            investidor_id="teste",
            limite_ativo_pct=limite_ativo_pct,
            limite_setor_pct=limite_setor_pct,
        ),
        posicoes=[Posicao(ticker="VALE3", quantidade=100), Posicao(ticker="ITUB4", quantidade=100)],
    )


def _analises_base() -> dict[str, ResultadoAnalise]:
    return {
        "VALE3": ResultadoAnalise("VALE3", "concluida", "# Análise", {"resumo": "Resumo", "riscos": ["liquidez"]}, None),
        "ITUB4": ResultadoAnalise("ITUB4", "falhou", "", None, "Erro ao analisar ITUB4: RuntimeError"),
    }


def _relatorio(
    carteira: Carteira | None = None,
    cotacoes: dict[str, float | None] = COTACOES,
    analises: dict[str, ResultadoAnalise] | None = None,
    avisos: list[str] | None = None,
) -> str:
    carteira = carteira or _carteira()
    limite_ativo = carteira.perfil.limite_ativo_pct
    limite_setor = carteira.perfil.limite_setor_pct
    ativos = peso_por_ativo(carteira.posicoes, cotacoes, limite_ativo)
    setores = peso_por_setor(carteira.posicoes, cotacoes, SETORES, limite_setor)
    if analises is None:
        analises = _analises_base()
    if avisos is None:
        avisos = ["ITUB4: análise falhou: Erro ao analisar ITUB4: RuntimeError"]
    return montar_relatorio(carteira, ativos, setores, analises, avisos)


# cobre: 2026-11-16-carteira-diagnostico CA5
def test_saida_exata_do_relatorio():
    assert _relatorio() == SAIDA_ESPERADA


# cobre: 2026-11-16-carteira-diagnostico CA5
def test_limites_nao_declarados_aparecem_como_nao_declarado():
    texto = _relatorio(carteira=_carteira(limite_ativo_pct=None, limite_setor_pct=None))
    assert "limite não declarado" in texto
    assert "Limite declarado por ativo: não declarado." in texto
    assert "Limite declarado por setor: não declarado." in texto
    assert "acima do limite" not in texto
    assert "abaixo do limite" not in texto


# cobre: 2026-11-16-carteira-diagnostico CA5
def test_posicao_sem_cotacao_mostra_sem_dado_e_aviso():
    texto = _relatorio(cotacoes={"VALE3": 65.0})
    assert "| ITUB4 | 100 | sem dado | sem dado | sem cotação |" in texto
    secao_avisos = texto.split("## Avisos")[1]
    assert "ITUB4: sem cotação, fora do cálculo dos pesos" in secao_avisos


# cobre: 2026-11-16-carteira-diagnostico CA7
def test_ativo_sem_analise_fica_indisponivel_e_os_outros_saem_completos():
    analises = {"VALE3": _analises_base()["VALE3"]}
    texto = _relatorio(analises=analises)
    assert "### ITUB4\n\nanálise indisponível: sem resultado" in texto
    assert "### VALE3\n\nResumo: Resumo\n\nRiscos:\n- liquidez" in texto


# cobre: 2026-11-16-carteira-diagnostico CA6
def test_linguagem_de_recomendacao_nas_analises_e_omitida():
    analises = {
        "VALE3": ResultadoAnalise("VALE3", "concluida", "", {"resumo": "Recomendo comprar no próximo trimestre."}, None),
        "ITUB4": ResultadoAnalise("ITUB4", "concluida", "", {"diagnostico": "Projeção com preço-alvo de R$ 80."}, None),
    }
    texto = _relatorio(analises=analises, avisos=[])
    assert texto.count(OMITIDO) == 2
    assert "Recomendo comprar" not in texto
    assert "preço-alvo de R$ 80" not in texto
    secao_avisos = texto.split("## Avisos")[1]
    assert "- VALE3: texto da análise omitido por linguagem de recomendação" in secao_avisos
    assert "- ITUB4: texto da análise omitido por linguagem de recomendação" in secao_avisos
    assert achar_recomendacao(texto) == []
    assert achar_recomendacao(AVISO_FIXO) == []


# cobre: 2026-11-16-carteira-diagnostico CA6
def test_aviso_de_fora_com_recomendacao_sai_omitido():
    texto = _relatorio(avisos=["FALH3: análise falhou: recomendo vender"])
    secao_avisos = texto.split("## Avisos")[1]
    assert "- FALH3: aviso omitido por linguagem de recomendação" in secao_avisos
    assert "recomendo vender" not in texto
    assert achar_recomendacao(texto) == []


# cobre: 2026-11-16-carteira-diagnostico CA6
def test_avisos_omitidos_mantem_o_ticker_e_o_limpo_fica():
    avisos = [
        "VALE3: compre já",
        "ITUB4: recomendo vender",
        "Fonte parcial: recomendo comprar",
        "PETR4: sem cotação, fora do cálculo dos pesos",
    ]
    texto = _relatorio(avisos=avisos)
    secao_avisos = texto.split("## Avisos")[1]
    assert "- VALE3: aviso omitido por linguagem de recomendação" in secao_avisos
    assert "- ITUB4: aviso omitido por linguagem de recomendação" in secao_avisos
    assert "\n- aviso omitido por linguagem de recomendação" in secao_avisos
    assert "- PETR4: sem cotação, fora do cálculo dos pesos" in secao_avisos
    assert "compre já" not in texto
    assert achar_recomendacao(texto) == []


# cobre: 2026-11-16-carteira-diagnostico CA7
def test_concluida_sem_relatorio_ou_com_dict_vazio_mostra_o_markdown():
    analises = {
        "VALE3": ResultadoAnalise("VALE3", "concluida", "  # Análise do VALE3  ", None, None),
        "ITUB4": ResultadoAnalise("ITUB4", "concluida", "# Análise do ITUB4", {}, None),
    }
    texto = _relatorio(analises=analises, avisos=[])
    assert "### VALE3\n\n# Análise do VALE3\n" in texto
    assert "### ITUB4\n\n# Análise do ITUB4\n" in texto


# cobre: 2026-11-16-carteira-diagnostico CA7
def test_concluida_sem_blocos_e_sem_markdown_fica_indisponivel():
    analises = {"VALE3": ResultadoAnalise("VALE3", "concluida", "   ", {"resumo": ""}, None)}
    texto = _relatorio(analises=analises, avisos=[])
    assert "### VALE3\n\nanálise indisponível: resposta vazia\n" in texto


def test_duas_chamadas_com_a_mesma_entrada_devolvem_o_mesmo_texto():
    primeira = _relatorio()
    segunda = _relatorio()
    assert primeira == segunda
    for proibido in (chr(0x2014), chr(0x2013), chr(0x2713), chr(0x2717)):
        assert proibido not in primeira
