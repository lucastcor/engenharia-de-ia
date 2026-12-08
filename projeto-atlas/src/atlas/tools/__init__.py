"""Monta o registro com todas as ferramentas do Atlas."""

from __future__ import annotations

from ..config import Settings
from . import conhecimento, utilidades, vendas
from .base import Ferramenta, RegistroDeFerramentas, Resultado

__all__ = ["Ferramenta", "RegistroDeFerramentas", "Resultado", "criar_registro"]


def criar_registro(settings: Settings, extras: list[Ferramenta] | None = None) -> RegistroDeFerramentas:
    registro = RegistroDeFerramentas()
    grupos = [
        conhecimento.criar_ferramentas(settings.dir_dados / "docs", settings.max_chars_ferramenta),
        vendas.criar_ferramentas(settings.dir_dados / "vendas.csv"),
        utilidades.criar_ferramentas(settings.dir_saidas),
        extras or [],
    ]
    for grupo in grupos:
        for ferramenta in grupo:
            registro.registrar(ferramenta)
    return registro
