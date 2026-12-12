"""Leitor de carteiras em YAML (carteiras/*.yaml)."""

from pathlib import Path

import yaml
from pydantic import ValidationError

from fluxo_carteira.modelos import Carteira


class CarteiraInvalida(ValueError):
    """O arquivo não existe, não é YAML ou não respeita o formato da carteira."""


def ler_carteira(caminho: Path) -> Carteira:
    """Lê o arquivo e valida como `ler_carteira_de_texto`, com o caminho na mensagem de erro."""
    try:
        texto = Path(caminho).read_text(encoding="utf-8")
    except OSError as erro:
        raise CarteiraInvalida(f"{caminho}: não foi possível ler a carteira ({erro})") from erro
    return ler_carteira_de_texto(texto, str(caminho))


def ler_carteira_de_texto(texto: str, nome: str) -> Carteira:
    """Valida a carteira dada como texto YAML, sem tocar no disco. `nome` aparece na mensagem de erro."""
    try:
        bruto = yaml.safe_load(texto)
    except yaml.YAMLError as erro:
        raise CarteiraInvalida(f"{nome}: não foi possível ler a carteira ({erro})") from erro
    if not isinstance(bruto, dict):
        raise CarteiraInvalida(f"{nome}: o arquivo precisa ser um mapa com investidor_id e posicoes")
    perfil = {"investidor_id": bruto.get("investidor_id"), **(bruto.get("perfil") or {})}
    try:
        return Carteira.model_validate({"perfil": perfil, "posicoes": bruto.get("posicoes")})
    except ValidationError as erro:
        problemas = "; ".join(_mensagem(e) for e in erro.errors())
        raise CarteiraInvalida(f"{nome}: {problemas}") from erro


def _mensagem(erro: dict) -> str:
    # O pydantic prefixa "Value error, " nas validações nossas. O resto já cita o ticker.
    return str(erro["msg"]).removeprefix("Value error, ")
