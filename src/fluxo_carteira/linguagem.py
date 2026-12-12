"""Checagem determinística de linguagem de recomendação no texto do relatório.

O relatório é diagnóstico e nunca recomendação (Resoluções CVM 19 e 20). Os padrões miram
construções de aconselhamento, e não palavras soltas: "vendas" e "venda de ativos" são
termos financeiros comuns. A checagem pega o óbvio; o que ela deixa passar fica para o
revisor humano ou para o agente revisor.
"""

import re

# "venda" depois de artigo ou preposição é substantivo ("a venda já anunciada").
ARTIGOS_DE_SUBSTANTIVO = {"a", "da", "na", "pela", "uma", "à"}
NEGADORES = {"não", "nem", "sem"}
ROTULOS_NEGAVEIS = {"recomendação como substantivo", "rating"}
ROTULOS_IMPERATIVOS = {"imperativo de venda", "imperativo"}

PADROES: dict[str, re.Pattern[str]] = {
    "preço-alvo": re.compile(r"\bpre[çc]o[\s-]alvo\b", re.IGNORECASE),
    "carteira sugerida": re.compile(r"\bcarteira\s+(?:sugerida|recomendada)\b", re.IGNORECASE),
    "verbo de recomendação": re.compile(
        r"\b(?:recomendo|recomendamos|sugiro|sugerimos|recomenda-se)\b", re.IGNORECASE
    ),
    "imperativo de compra": re.compile(r"\bcompre\b", re.IGNORECASE),
    "imperativo de venda": re.compile(
        r"\bvenda\s+(?:suas?|seus?|tudo|todas|todos|já|agora|(?:as|os)\s+(?:ações|papéis|posições)"
        r"|(?-i:[A-Z]{4}\d{1,2}))\b",
        re.IGNORECASE,
    ),
    "dever de comprar ou vender": re.compile(
        r"\b(?:você|voce|investidor)\s+(?:deve|deveria)\s+(?:comprar|vender)\b", re.IGNORECASE
    ),
    "hora de comprar ou vender": re.compile(
        r"\b(?:é|e)\s+(?:hora|momento)\s+de\s+(?:comprar|vender)\b", re.IGNORECASE
    ),
    "recomendação como substantivo": re.compile(
        # "observação" e "manter" vieram de análises reais do pipeline ("recomendação de observação por parte de analistas").
        r"\brecomendaç(?:ão|ões)\s+(?:(?:de|para)\s+(?:compra|venda|manutenção|manter|observação)|neutras?)\b",
        re.IGNORECASE,
    ),
    "rating": re.compile(
        r"\b(?:ratings?|recomendaç(?:ão|ões)|classificaç(?:ão|ões))\b[\s:]+(?:\w+[\s:]+){0,2}?"
        r"(?:compra|venda|neutr[oa]s?|buy|sell|hold|outperform|underperform|overweight|underweight)\b",
        re.IGNORECASE,
    ),
    "preço de referência": re.compile(
        # Sem \b depois do %: o % não é caractere de palavra, então \b não casa ali.
        r"\bpre[çc]o justo\b|\bupside\b|\bpotencial de valorização de \d+(?:,\d+)?\s?%",
        re.IGNORECASE,
    ),
    "imperativo": re.compile(
        # Os verbos com complemento vêm antes de "reduza" isolado, para o trecho sair inteiro.
        r"\b(?:realize (?:o )?lucro|(?:aumente|reduza) (?:a |sua )?(?:posição|exposição|participação)"
        r"|mantenha|reduza|zere|evite|aproveite)\b",
        re.IGNORECASE,
    ),
    "conselho de operação": re.compile(
        r"\bconsidere (?:comprar|vender|reduzir|aumentar)\b"
        r"|\bvale a pena (?:comprar|vender|manter)\b",
        re.IGNORECASE,
    ),
    "oportunidade": re.compile(
        r"\boportunidade de compra\b|\bponto de entrada\b", re.IGNORECASE
    ),
}


def _palavras_antes(texto: str, inicio: int) -> list[str]:
    """Devolve as palavras que vêm antes da posição `inicio`, em minúsculas."""
    return [palavra.lower() for palavra in re.findall(r"\w+", texto[:inicio])]


def _negado(texto: str, inicio: int) -> bool:
    """Diz se há "não", "nem" ou "sem" nas três palavras antes do achado."""
    return any(palavra in NEGADORES for palavra in _palavras_antes(texto, inicio)[-3:])


def _depois_de_artigo(texto: str, inicio: int) -> bool:
    """Diz se a palavra anterior é artigo ou preposição, o que torna o achado substantivo."""
    palavras = _palavras_antes(texto, inicio)
    return bool(palavras) and palavras[-1] in ARTIGOS_DE_SUBSTANTIVO


def achar_recomendacao(texto: str) -> list[tuple[str, str]]:
    """Devolve (rótulo do padrão, trecho encontrado) para cada construção de recomendação."""
    achados = []
    for rotulo, padrao in PADROES.items():
        for ocorrencia in padrao.finditer(texto):
            inicio = ocorrencia.start()
            if rotulo in ROTULOS_NEGAVEIS and _negado(texto, inicio):
                continue
            if rotulo in ROTULOS_IMPERATIVOS and _depois_de_artigo(texto, inicio):
                continue
            achados.append((rotulo, ocorrencia.group(0)))
    return achados
