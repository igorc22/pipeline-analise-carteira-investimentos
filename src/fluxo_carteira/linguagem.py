"""Checagem determinística de linguagem de recomendação no texto do relatório.

O relatório é diagnóstico e nunca recomendação (Resoluções CVM 19 e 20). Os padrões miram
construções de aconselhamento, e não palavras soltas: "vendas" e "venda de ativos" são
termos financeiros comuns. A checagem pega o óbvio; o que ela deixa passar fica para o
revisor humano ou para o agente revisor.
"""

import re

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
}


def achar_recomendacao(texto: str) -> list[tuple[str, str]]:
    """Devolve (rótulo do padrão, trecho encontrado) para cada construção de recomendação."""
    achados = []
    for rotulo, padrao in PADROES.items():
        for ocorrencia in padrao.finditer(texto):
            achados.append((rotulo, ocorrencia.group(0)))
    return achados
