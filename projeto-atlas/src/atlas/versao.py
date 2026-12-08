"""Manifesto de versão: o que, exatamente, está rodando?

O comportamento de um agente depende de seis coisas, e qualquer uma pode mudar
sem as outras: o código, as dependências, os prompts, os modelos, as ferramentas
e a configuração. O manifesto junta as seis num dicionário e num identificador
curto, para gravar em cada deploy e comparar duas instalações.

    uv run python -m atlas.versao
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path
from typing import Any

from . import __version__, prompts
from .config import RAIZ, Settings
from .tools import criar_registro

PROMPTS = ("sistema", "roteador", "planejador", "critico")


def _resumo(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def _commit(raiz: Path) -> str | None:
    """O commit do git em que o código está, ou `None` fora de um repositório (como num contêiner)."""
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=raiz, capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def manifesto(settings: Settings | None = None, raiz: Path = RAIZ) -> dict[str, Any]:
    settings = settings or Settings.do_ambiente()
    trava = raiz / "uv.lock"
    esquemas = json.dumps(criar_registro(settings).schemas(), sort_keys=True, ensure_ascii=False)
    return {
        "atlas": __version__,
        "codigo": _commit(raiz),
        "dependencias": _resumo(trava.read_text(encoding="utf-8")) if trava.exists() else None,
        "prompts": {nome: prompts.versao(nome) for nome in PROMPTS},
        "modelos": {"principal": settings.modelo, "rapido": settings.modelo_rapido, "juiz": settings.modelo_juiz,
                    "aberto": os.environ.get("ATLAS_MODELO_ABERTO") if os.environ.get("ATLAS_BASE_URL") else None},
        "ferramentas": _resumo(esquemas),          # muda se uma descrição ou um parâmetro mudar
        "limites": {"esforco": settings.esforco, "max_passos": settings.max_passos,
                    "orcamento_usd": settings.orcamento_usd, "fallback_recusa": settings.fallback_recusa},
    }


def identificador(m: dict[str, Any]) -> str:
    """Um resumo de 12 letras do manifesto inteiro: dois sistemas iguais têm o mesmo identificador."""
    return _resumo(json.dumps(m, sort_keys=True, ensure_ascii=False))


def diferencas(a: dict[str, Any], b: dict[str, Any], prefixo: str = "") -> list[str]:
    """O que mudou entre dois manifestos, em linhas como `prompts.sistema: 1.3 -> 1.4`."""
    linhas = []
    for chave in sorted(a.keys() | b.keys()):
        va, vb = a.get(chave), b.get(chave)
        if isinstance(va, dict) and isinstance(vb, dict):
            linhas += diferencas(va, vb, f"{prefixo}{chave}.")
        elif va != vb:
            linhas.append(f"{prefixo}{chave}: {va} -> {vb}")
    return linhas


def main() -> int:
    m = manifesto()
    print(json.dumps({"identificador": identificador(m), **m}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
