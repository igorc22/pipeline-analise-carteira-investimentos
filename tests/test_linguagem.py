# cobre: 2026-12-07-harness-de-desenvolvimento CA9
import pytest

from fluxo_carteira.linguagem import achar_recomendacao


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
