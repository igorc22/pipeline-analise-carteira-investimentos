"""Setor e subsetor de cada ativo, lidos de `get_company_profile` do MCP B3 pelo gateway.

A carteira não mantém tabela própria de setores (docs/decisoes/2026-12-07-peso-por-setor-usa-setor.md).
Ativo que o MCP não resolve vem com setor `None`, e a regra do peso por setor o leva para o grupo
"sem setor informado".
"""

from dataclasses import dataclass, field

from fluxo_carteira.mcp_b3 import ErroMCP, SessaoMCP


@dataclass(frozen=True)
class SetorDoAtivo:
    ticker: str
    setor: str | None
    subsetor: str | None
    avisos: list[str] = field(default_factory=list)


def _texto_ou_none(valor: object) -> str | None:
    return valor if isinstance(valor, str) and valor.strip() else None


async def buscar_setores(sessao: SessaoMCP, tickers: list[str]) -> dict[str, SetorDoAtivo]:
    """Chama `get_company_profile` de cada ticker, em sequência, na sessão recebida."""
    achados: dict[str, SetorDoAtivo] = {}
    for ticker in tickers:
        try:
            resposta = await sessao.chamar("get_company_profile", {"ticker": ticker})
        except ErroMCP as erro:
            achados[ticker] = SetorDoAtivo(ticker, None, None, [f"{ticker}: {erro.mensagem}"])
            continue
        except TimeoutError:
            achados[ticker] = SetorDoAtivo(ticker, None, None, [f"{ticker}: o MCP não respondeu a tempo"])
            continue
        dados = resposta.dados if isinstance(resposta.dados, dict) else {}
        achados[ticker] = SetorDoAtivo(
            ticker, _texto_ou_none(dados.get("setor")), _texto_ou_none(dados.get("subsetor")), list(resposta.avisos)
        )
    return achados


def fixture_de(setores: dict[str, SetorDoAtivo], gerado_em: str) -> dict:
    """Monta o JSON do fixture. Recusa a busca em que algum ativo ficou sem setor ou sem subsetor."""
    faltando = sorted(t for t, s in setores.items() if s.setor is None or s.subsetor is None)
    if faltando:
        raise ValueError(f"sem setor ou subsetor: {', '.join(faltando)}")
    return {
        "gerado_em": gerado_em,
        "origem": "get_company_profile do MCP B3, pelo gateway",
        "setores": {t: {"setor": s.setor, "subsetor": s.subsetor} for t, s in sorted(setores.items())},
    }
