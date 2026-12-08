"""Leitor de carteiras em YAML (carteiras/*.yaml)."""

from pathlib import Path

import yaml
from pydantic import ValidationError

from fluxo_carteira.modelos import Carteira


class CarteiraInvalida(ValueError):
    """O arquivo não existe, não é YAML ou não respeita o formato da carteira."""


def ler_carteira(caminho: Path) -> Carteira:
    try:
        bruto = yaml.safe_load(Path(caminho).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as erro:
        raise CarteiraInvalida(f"{caminho}: não foi possível ler a carteira ({erro})") from erro
    if not isinstance(bruto, dict):
        raise CarteiraInvalida(f"{caminho}: o arquivo precisa ser um mapa com investidor_id e posicoes")
    perfil = {"investidor_id": bruto.get("investidor_id"), **(bruto.get("perfil") or {})}
    try:
        return Carteira.model_validate({"perfil": perfil, "posicoes": bruto.get("posicoes")})
    except ValidationError as erro:
        problemas = "; ".join(_mensagem(e) for e in erro.errors())
        raise CarteiraInvalida(f"{caminho}: {problemas}") from erro


def _mensagem(erro: dict) -> str:
    # O pydantic prefixa "Value error, " nas validações nossas. O resto já cita o ticker.
    return str(erro["msg"]).removeprefix("Value error, ")
