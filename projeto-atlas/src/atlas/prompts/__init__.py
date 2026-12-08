"""Carrega prompts versionados da pasta prompts/.

Prompts são código: ficam em arquivos, passam por revisão (pull request) e têm
versão. A primeira linha de cada arquivo traz um comentário com a versão.
"""

from __future__ import annotations

import re
from functools import cache
from importlib import resources


@cache
def carregar(nome: str) -> str:
    texto = resources.files("atlas.prompts").joinpath(f"{nome}.md").read_text(encoding="utf-8")
    return re.sub(r"^<!--.*?-->\s*", "", texto, count=1, flags=re.S).strip()


@cache
def versao(nome: str) -> str:
    texto = resources.files("atlas.prompts").joinpath(f"{nome}.md").read_text(encoding="utf-8")
    achou = re.search(r"versao:\s*([\d.]+)", texto)
    return achou.group(1) if achou else "?"
