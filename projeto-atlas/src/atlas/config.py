"""Configuração do Atlas.

Tudo que muda entre ambientes (chaves, modelos, limites) vem de variáveis de
ambiente. Assim o mesmo código roda no seu computador, nos testes e em produção.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field, replace
from pathlib import Path

from dotenv import load_dotenv

# Pasta projeto-atlas/. Depois de um `pip install .` (como no Docker) o código mora em outra
# pasta, então a variável ATLAS_RAIZ diz onde ficam data/, traces/ e saidas/.
RAIZ = Path(os.environ.get("ATLAS_RAIZ") or Path(__file__).resolve().parents[2])


def _bool(valor: str | None, padrao: bool) -> bool:
    if valor is None:
        return padrao
    return valor.strip().lower() in {"1", "true", "sim", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    # Modelos: um principal e dois mais baratos para tarefas simples.
    modelo: str = "claude-opus-5-5"
    modelo_rapido: str = "claude-haiku-5-5"   # roteador, subagentes
    modelo_juiz: str = "claude-sonnet-5-5"    # LLM-como-juiz nas avaliações
    esforco: str = "medium"                   # low | medium | high | xhigh | max
    max_tokens: int = 16000

    # Limites de segurança do harness (guardrails).
    max_passos: int = 12            # voltas máximas no loop do agente
    orcamento_usd: float = 0.50     # custo máximo por execução
    max_chars_ferramenta: int = 6000  # corta resultados gigantes de ferramentas

    # Produção
    fallback_recusa: bool = True    # usa modelo reserva se houver recusa

    # Pastas
    dir_dados: Path = field(default=RAIZ / "data")
    dir_saidas: Path = field(default=RAIZ / "saidas")
    dir_traces: Path = field(default=RAIZ / "traces")
    arquivo_memoria: Path = field(default=RAIZ / "data" / "memoria.json")

    @classmethod
    def do_ambiente(cls) -> "Settings":
        """Lê o .env (se existir) e as variáveis ATLAS_*."""
        load_dotenv(RAIZ / ".env")
        base = cls()
        env = os.environ
        return replace(
            base,
            modelo=env.get("ATLAS_MODELO", base.modelo),
            modelo_rapido=env.get("ATLAS_MODELO_RAPIDO", base.modelo_rapido),
            modelo_juiz=env.get("ATLAS_MODELO_JUIZ", base.modelo_juiz),
            esforco=env.get("ATLAS_ESFORCO", base.esforco),
            max_passos=int(env.get("ATLAS_MAX_PASSOS", base.max_passos)),
            orcamento_usd=float(env.get("ATLAS_ORCAMENTO_USD", base.orcamento_usd)),
            fallback_recusa=_bool(env.get("ATLAS_FALLBACK_RECUSA"), base.fallback_recusa),
        )
