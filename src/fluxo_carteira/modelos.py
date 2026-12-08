"""Modelos da carteira: posição, perfil do investidor e a carteira lida do YAML."""

import re
from collections import Counter

from pydantic import BaseModel, Field, field_validator, model_validator

# Quatro caracteres (letra primeiro, depois letra ou dígito) e um ou dois dígitos: PETR4, BOVA11, B3SA3.
TICKER_B3 = re.compile(r"^[A-Z][A-Z0-9]{3}\d{1,2}$")


class Posicao(BaseModel):
    ticker: str
    quantidade: int
    preco_medio: float | None = None

    @field_validator("ticker")
    @classmethod
    def _ticker_no_formato_da_b3(cls, valor: str) -> str:
        if not TICKER_B3.match(valor):
            raise ValueError(f"ticker fora do formato da B3: {valor!r}")
        return valor

    @model_validator(mode="after")
    def _quantidade_e_preco_positivos(self) -> "Posicao":
        if self.quantidade <= 0:
            raise ValueError(f"{self.ticker}: a quantidade deve ser positiva, veio {self.quantidade}")
        if self.preco_medio is not None and self.preco_medio <= 0:
            raise ValueError(f"{self.ticker}: o preço médio deve ser positivo, veio {self.preco_medio}")
        return self


class PerfilInvestidor(BaseModel):
    """Limites em percentual (15,0 quer dizer 15%). Campo ausente vale None: limite não declarado."""

    investidor_id: str = Field(min_length=1)
    limite_ativo_pct: float | None = None
    limite_setor_pct: float | None = None


class Carteira(BaseModel):
    perfil: PerfilInvestidor
    posicoes: list[Posicao] = Field(min_length=1)

    @model_validator(mode="after")
    def _sem_ticker_repetido(self) -> "Carteira":
        repetidos = sorted(t for t, n in Counter(p.ticker for p in self.posicoes).items() if n > 1)
        if repetidos:
            raise ValueError(f"ticker repetido na carteira: {', '.join(repetidos)}")
        return self
