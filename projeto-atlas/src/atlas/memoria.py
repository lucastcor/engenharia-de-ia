"""Memória de longo prazo do Atlas.

Dois tipos de memória convivem num agente:
- curto prazo: o histórico da conversa (lista `messages`), que vive na janela de contexto;
- longo prazo: fatos que sobrevivem entre sessões. Aqui ficam num arquivo JSON.

O agente decide o que guardar usando a ferramenta `lembrar`. No início de cada
sessão, as memórias mais recentes entram no contexto como um "bloco de memória".
"""

from __future__ import annotations

import json
import os
import threading
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, Field

from .tools.base import Ferramenta
from .tools.conhecimento import normalizar


_TRAVAS: dict[str, threading.Lock] = {}
_TRAVA_DAS_TRAVAS = threading.Lock()


def _trava_do_arquivo(arquivo: Path) -> threading.Lock:
    """Uma trava por ARQUIVO, e não por objeto: na API, cada sessão cria a sua MemoriaLongoPrazo."""
    with _TRAVA_DAS_TRAVAS:
        return _TRAVAS.setdefault(str(arquivo.resolve()), threading.Lock())


@dataclass
class Memoria:
    fato: str
    categoria: str
    criada_em: str


class MemoriaLongoPrazo:
    def __init__(self, arquivo: Path, limite: int = 200):
        self.arquivo = arquivo
        self.limite = limite
        self._trava = _trava_do_arquivo(arquivo)  # a API atende várias sessões ao mesmo tempo, todas no mesmo arquivo

    def _ler(self) -> list[Memoria]:
        # Quem chama segura a trava: assim ninguém lê enquanto outro pedido grava.
        if not self.arquivo.exists():
            return []
        return [Memoria(**m) for m in json.loads(self.arquivo.read_text(encoding="utf-8"))]

    def _gravar(self, memorias: list[Memoria]) -> None:
        self.arquivo.parent.mkdir(parents=True, exist_ok=True)
        dados = [asdict(m) for m in memorias[-self.limite:]]  # esquece as mais antigas
        # Grava num arquivo temporário e troca de uma vez (os.replace): quem abrir o arquivo
        # vê a versão antiga inteira ou a nova inteira, nunca um JSON pela metade.
        temporario = self.arquivo.with_name(f"{self.arquivo.name}.{os.getpid()}.tmp")   # um por processo
        temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporario, self.arquivo)

    def adicionar(self, fato: str, categoria: str = "geral") -> str:
        fato = fato.strip()
        with self._trava:
            memorias = self._ler()
            if any(normalizar(m.fato) == normalizar(fato) for m in memorias):
                return "Já estava na memória."
            memorias.append(Memoria(fato, categoria, datetime.now().isoformat(timespec="seconds")))
            self._gravar(memorias)
        return "Memória salva."

    def buscar(self, consulta: str, limite: int = 5) -> list[Memoria]:
        termos = set(normalizar(consulta))
        with self._trava:
            memorias = self._ler()
        pontuadas = [(len(termos & set(normalizar(m.fato + " " + m.categoria))), m) for m in memorias]
        return [m for nota, m in sorted(pontuadas, key=lambda x: -x[0]) if nota > 0][:limite]

    def como_bloco(self, maximo: int = 15) -> str:
        """Texto que vai para o contexto no início da sessão."""
        with self._trava:
            memorias = self._ler()[-maximo:]
        if not memorias:
            return "(nenhuma memória salva ainda)"
        return "\n".join(f"- [{m.categoria}] {m.fato}" for m in memorias)

    # ---- ferramentas que o modelo pode chamar ----
    def ferramentas(self) -> list[Ferramenta]:
        class LembrarEntrada(BaseModel):
            fato: str = Field(description="Fato curto e duradouro, ex.: 'Usuário prefere respostas em tópicos'")
            categoria: str = Field(default="geral", description="preferencia | negocio | pessoa | geral")

        class RecordarEntrada(BaseModel):
            consulta: str = Field(description="Assunto a procurar na memória")

        def lembrar(fato: str, categoria: str = "geral") -> str:
            return self.adicionar(fato, categoria)

        def recordar(consulta: str) -> str:
            achadas = self.buscar(consulta)
            return "\n".join(f"- [{m.categoria}] {m.fato} ({m.criada_em[:10]})" for m in achadas) or "Nada encontrado."

        return [
            Ferramenta(
                nome="lembrar",
                descricao=(
                    "Salva um fato duradouro na memória de longo prazo (preferências do "
                    "usuário, decisões, metas). Não salve dados sensíveis (senhas, documentos) "
                    "nem coisas que só valem para esta conversa."
                ),
                Entrada=LembrarEntrada,
                funcao=lembrar,
                somente_leitura=False,
            ),
            Ferramenta(
                nome="recordar",
                descricao="Procura fatos salvos em sessões anteriores. Use quando o usuário se referir a algo do passado.",
                Entrada=RecordarEntrada,
                funcao=recordar,
            ),
        ]
