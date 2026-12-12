"""Modelos da carteira: posição, perfil do investidor e a carteira lida do YAML."""

import re
from collections import Counter

from pydantic import BaseModel, Field, field_validator, model_validator

# Quatro caracteres (letra primeiro, depois letra ou dígito) e um ou dois dígitos: PETR4, BOVA11, B3SA3.
TICKER_B3 = re.compile(r"^[A-Z][A-Z0-9]{3}\d{1,2}$")

# Chave é o nome que o YAML usa; valor é o campo de get_fundamental_data do MCP B3 que a traz.
INDICADORES_DE_TESE = {"dividend_yield": "dividend_yield_pct", "pl": "preco_sobre_lucro", "roe": "roe_pct"}


def _ticker_valido(valor: str) -> str:
    if not TICKER_B3.match(valor):
        raise ValueError(f"ticker fora do formato da B3: {valor!r}")
    return valor


class Posicao(BaseModel):
    ticker: str
    quantidade: int
    preco_medio: float | None = None

    @field_validator("ticker")
    @classmethod
    def _ticker_no_formato_da_b3(cls, valor: str) -> str:
        return _ticker_valido(valor)

    @model_validator(mode="after")
    def _quantidade_e_preco_positivos(self) -> "Posicao":
        if self.quantidade <= 0:
            raise ValueError(f"{self.ticker}: a quantidade deve ser positiva, veio {self.quantidade}")
        if self.preco_medio is not None and self.preco_medio <= 0:
            raise ValueError(f"{self.ticker}: o preço médio deve ser positivo, veio {self.preco_medio}")
        return self


class Restricao(BaseModel):
    """Um grupo de ativos que o investidor declara fora do seu critério, por exemplo sem estatais."""

    nome: str = Field(min_length=1)
    tickers: list[str] = Field(min_length=1)

    @field_validator("tickers")
    @classmethod
    def _tickers_validos_e_sem_repeticao(cls, valores: list[str]) -> list[str]:
        for valor in valores:
            _ticker_valido(valor)
        repetidos = sorted(t for t, n in Counter(valores).items() if n > 1)
        if repetidos:
            raise ValueError(f"ticker repetido na restrição: {', '.join(repetidos)}")
        return valores


class Tese(BaseModel):
    """Motivo que o investidor escreveu para manter um ativo, com um indicador opcional para acompanhar."""

    ticker: str
    texto: str = Field(min_length=1)
    indicador: str | None = None

    @field_validator("ticker")
    @classmethod
    def _ticker_no_formato_da_b3(cls, valor: str) -> str:
        return _ticker_valido(valor)

    @model_validator(mode="after")
    def _indicador_conhecido(self) -> "Tese":
        if self.indicador is not None and self.indicador not in INDICADORES_DE_TESE:
            permitidos = ", ".join(INDICADORES_DE_TESE)
            raise ValueError(f"{self.ticker}: indicador desconhecido na tese: {self.indicador!r} (use {permitidos})")
        return self


class PerfilInvestidor(BaseModel):
    """Limites em percentual (15,0 quer dizer 15%). Campo ausente vale None: limite não declarado."""

    investidor_id: str = Field(min_length=1)
    limite_ativo_pct: float | None = None
    limite_setor_pct: float | None = None
    horizonte_anos: int | None = None
    restricoes: list[Restricao] = []
    acompanhamento: list[str] = []
    teses: list[Tese] = []

    @field_validator("horizonte_anos")
    @classmethod
    def _horizonte_positivo(cls, valor: int | None) -> int | None:
        if valor is not None and valor <= 0:
            raise ValueError(f"o horizonte em anos deve ser positivo, veio {valor}")
        return valor

    @field_validator("acompanhamento")
    @classmethod
    def _acompanhamento_no_formato_da_b3(cls, valores: list[str]) -> list[str]:
        for valor in valores:
            _ticker_valido(valor)
        return valores


class Carteira(BaseModel):
    perfil: PerfilInvestidor
    posicoes: list[Posicao] = Field(min_length=1)

    @model_validator(mode="after")
    def _sem_ticker_repetido(self) -> "Carteira":
        repetidos = sorted(t for t, n in Counter(p.ticker for p in self.posicoes).items() if n > 1)
        if repetidos:
            raise ValueError(f"ticker repetido na carteira: {', '.join(repetidos)}")
        return self

    @model_validator(mode="after")
    def _teses_so_de_ativos_da_carteira(self) -> "Carteira":
        # Tese sobre um ativo que não está na carteira não tem onde ser comparada com o diagnóstico.
        tickers = {p.ticker for p in self.posicoes}
        for tese in self.perfil.teses:
            if tese.ticker not in tickers:
                raise ValueError(f"{tese.ticker}: tese de um ativo fora da carteira")
        return self
