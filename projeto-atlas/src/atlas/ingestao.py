"""Pipeline de dados do RAG: mantém o índice de busca igual à pasta de documentos.

Indexar tudo de novo a cada mudança funciona com 5 documentos. Com 50 mil, é lento
e caro (cada trecho novo paga uma chamada ao modelo de embeddings). Este pipeline é
incremental: compara a pasta com o que já foi indexado e mexe só na diferença.

    uv run python -m atlas.ingestao        # mostra o que mudou em data/docs

Rodar duas vezes seguidas não muda nada na segunda: o pipeline é idempotente.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from .config import Settings
from .tools.conhecimento import fatiar
from .vetores import ColecaoEmMemoria


class Colecao(Protocol):
    """O que o pipeline precisa de um banco vetorial. Uma coleção do Chroma serve."""

    def upsert(self, ids: list[str], documents: list[str], metadatas: list[dict[str, Any]]) -> None: ...

    def delete(self, where: dict[str, Any]) -> None: ...


@dataclass
class Relatorio:
    novos: list[str] = field(default_factory=list)
    alterados: list[str] = field(default_factory=list)
    removidos: list[str] = field(default_factory=list)
    inalterados: list[str] = field(default_factory=list)
    trechos_gravados: int = 0


def impressao_digital(arquivo: Path) -> str:
    """Um resumo de 64 letras do conteúdo. Mudou um caractere do arquivo, muda o resumo."""
    return hashlib.sha256(arquivo.read_bytes()).hexdigest()


def sincronizar(pasta: Path, colecao: Colecao, manifesto: Path) -> Relatorio:
    """Indexa o que é novo ou mudou e apaga o que sumiu da pasta.

    O manifesto é um JSON `{doc_id: impressão digital}` com o estado da última
    sincronização. Ele é gravado por último: se o processo cair no meio, a próxima
    execução refaz o que faltou.
    """
    antes: dict[str, str] = json.loads(manifesto.read_text(encoding="utf-8")) if manifesto.exists() else {}
    agora = {arquivo.stem: impressao_digital(arquivo) for arquivo in sorted(pasta.glob("*.md"))}
    relatorio = Relatorio()

    for doc_id, digital in agora.items():
        if antes.get(doc_id) == digital:
            relatorio.inalterados.append(doc_id)
            continue
        # Apaga sempre antes de gravar: mesmo um documento "novo" pode ter trechos antigos no banco,
        # se o manifesto se perdeu ou uma execução anterior caiu no meio.
        colecao.delete(where={"doc_id": doc_id})
        (relatorio.alterados if doc_id in antes else relatorio.novos).append(doc_id)
        trechos = fatiar(doc_id, (pasta / f"{doc_id}.md").read_text(encoding="utf-8"))
        if trechos:
            colecao.upsert(
                ids=[f"{doc_id}#{n}" for n in range(len(trechos))],
                documents=[f"{t.secao}\n{t.texto}" for t in trechos],     # o título da seção vai junto
                metadatas=[{"doc_id": doc_id, "secao": t.secao, "digital": digital} for t in trechos],
            )
            relatorio.trechos_gravados += len(trechos)

    for doc_id in sorted(antes.keys() - agora.keys()):
        colecao.delete(where={"doc_id": doc_id})
        relatorio.removidos.append(doc_id)

    manifesto.parent.mkdir(parents=True, exist_ok=True)
    manifesto.write_text(json.dumps(agora, indent=2, ensure_ascii=False), encoding="utf-8")
    return relatorio


def main() -> int:
    settings = Settings.do_ambiente()
    colecao = ColecaoEmMemoria()      # some quando o programa termina: aqui o que interessa é o relatório
    r = sincronizar(settings.dir_dados / "docs", colecao, settings.dir_saidas / "manifesto_docs.json")
    print(f"novos: {r.novos}\nalterados: {r.alterados}\nremovidos: {r.removidos}\n"
          f"inalterados: {r.inalterados}\ntrechos gravados: {r.trechos_gravados}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
