# cobre: 2026-12-07-harness-de-desenvolvimento CA9
import pytest

from fluxo_carteira.conversa import (
    PEDIDO_DE_PARAGRAFO,
    RESPOSTA_FORA_DO_ESCOPO,
    SEM_DIAGNOSTICO,
    SETORES_SEM_DADO,
)
from fluxo_carteira.linguagem import achar_recomendacao
from fluxo_carteira.relatorio import AVISO_FIXO, AVISO_HISTORICO, CONTRIBUICAO_EXPLICADA


@pytest.mark.parametrize(
    "texto",
    [
        "Compre ITUB4 antes do fechamento.",
        "Venda suas ações de PETR4.",
        "Venda PETR4 hoje.",
        "O preço-alvo da ação é R$ 50,00.",
        "Preço alvo de 12 meses: R$ 40,00.",
        "Segue a carteira sugerida abaixo.",
        "Recomendamos aumentar a posição em VALE3.",
        "Sugiro rever o peso de WEGE3.",
        "Recomenda-se zerar a posição.",
        "O investidor deve comprar mais papéis do setor.",
        "É hora de vender.",
    ],
)
def test_pega_construcao_de_recomendacao(texto):
    assert achar_recomendacao(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "Mantemos recomendação de compra para ITUB4.",  # cobre: 2026-12-10-detector-ampliado CA1
        "Recomendação neutra para VALE3.",  # cobre: 2026-12-10-detector-ampliado CA1
        "Cobertura com rating neutro.",  # cobre: 2026-12-10-detector-ampliado CA1
        "Rating: Buy",  # cobre: 2026-12-10-detector-ampliado CA1
        "O preço justo de R$ 40 sugere folga.",  # cobre: 2026-12-10-detector-ampliado CA1
        "Há upside de 25% no papel.",  # cobre: 2026-12-10-detector-ampliado CA1
        "Potencial de valorização de 18%, segundo o modelo.",  # cobre: 2026-12-10-detector-ampliado CA1
        "Mantenha a posição.",  # cobre: 2026-12-10-detector-ampliado CA1
        "Reduza a exposição ao setor.",  # cobre: 2026-12-10-detector-ampliado CA1
        "Aumente a participação em ITUB4.",  # cobre: 2026-12-10-detector-ampliado CA1
        "Realize lucro em WEGE3.",  # cobre: 2026-12-10-detector-ampliado CA1
        "Considere vender PETR4.",  # cobre: 2026-12-10-detector-ampliado CA1
        "Vale a pena comprar agora.",  # cobre: 2026-12-10-detector-ampliado CA1
        "Há oportunidade de compra no papel.",  # cobre: 2026-12-10-detector-ampliado CA1
        "Ponto de entrada em R$ 30.",  # cobre: 2026-12-10-detector-ampliado CA1
    ],
)
def test_pega_construcao_ampliada(texto):  # cobre: 2026-12-10-detector-ampliado CA1
    assert achar_recomendacao(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "A receita de vendas cresceu 12,3% no trimestre.",
        "A empresa anunciou a venda de ativos para reduzir a dívida.",
        "A posição vendida a descoberto aumentou no mês.",
        "Este diagnóstico não é recomendação de compra ou venda.",
        "PETR4 está 4,1 pontos acima do limite de 15% que o investidor declarou.",
        "Os analistas do mercado revisaram preços-alvo, segundo a notícia.",
        "A compra de uma participação em outra empresa foi concluída.",
    ],
)
def test_nao_acusa_texto_legitimo(texto):
    assert achar_recomendacao(texto) == []


@pytest.mark.parametrize(
    "texto",
    [
        AVISO_FIXO,  # cobre: 2026-12-10-detector-ampliado CA2
        AVISO_HISTORICO,  # cobre: 2026-12-10-detector-ampliado CA2
        CONTRIBUICAO_EXPLICADA,  # cobre: 2026-12-10-detector-ampliado CA2
        RESPOSTA_FORA_DO_ESCOPO,  # cobre: 2026-12-10-detector-ampliado CA2
        SEM_DIAGNOSTICO,  # cobre: 2026-12-10-detector-ampliado CA2
        SETORES_SEM_DADO,  # cobre: 2026-12-10-detector-ampliado CA2
        PEDIDO_DE_PARAGRAFO,  # cobre: 2026-12-10-detector-ampliado CA2
        "a venda já anunciada da subsidiária",  # cobre: 2026-12-10-detector-ampliado CA2
        "as vendas cresceram 10%",  # cobre: 2026-12-10-detector-ampliado CA2
        "venda de ativos",  # cobre: 2026-12-10-detector-ampliado CA2
        "a recomendação da CVM",  # cobre: 2026-12-10-detector-ampliado CA2
        "Não é recomendação de compra.",  # cobre: 2026-12-10-detector-ampliado CA2
        "sem recomendação de venda",  # cobre: 2026-12-10-detector-ampliado CA2
    ],
)
def test_nao_acusa_texto_fixo_e_termo_comum(texto):  # cobre: 2026-12-10-detector-ampliado CA2
    assert achar_recomendacao(texto) == []


# cobre: 2026-12-10-detector-ampliado CA3
@pytest.mark.parametrize(
    "texto",
    [
        "O papel negocia a um P/L de 15,7x e conta com recomendação de observação por parte de analistas.",
        "Analistas mantêm postura cautelosa, emitindo recomendações neutras.",
    ],
)
def test_pega_recomendacao_de_analista_vista_nos_relatorios_reais(texto):
    assert achar_recomendacao(texto)

