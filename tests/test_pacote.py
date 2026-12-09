def test_pacote_importa_pelo_layout_src():
    """Confere a instalação do pacote: se o layout src ou o pyproject quebrarem, este é o primeiro a falhar."""
    import fluxo_carteira

    assert fluxo_carteira.__doc__
