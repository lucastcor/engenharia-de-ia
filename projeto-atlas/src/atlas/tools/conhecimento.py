"""Ferramentas de busca na base de conhecimento (pasta data/docs).

Usamos busca lexical (BM25 simplificado) para o código caber numa aula e rodar
sem dependências. Em produção, troque por busca híbrida: embeddings + BM25.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, Field

from .base import Ferramenta

PARADAS = set("a o as os de da do das dos e é em um uma para por com que qual quais no na nos nas ao se como mais foi são ser".split())


def normalizar(texto: str) -> list[str]:
    """minúsculas, sem acento, só palavras com 2+ letras e sem palavras vazias."""
    sem_acento = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return [p for p in re.findall(r"[a-z0-9]{2,}", sem_acento) if p not in PARADAS]


@dataclass
class Trecho:
    doc_id: str
    secao: str
    texto: str
    termos: Counter


def fatiar(doc_id: str, texto: str) -> list[Trecho]:
    """Chunking: cada seção '## ' do markdown vira um trecho pesquisável."""
    trechos, secao, linhas = [], "Introdução", []
    for linha in texto.splitlines():
        if linha.startswith("## "):
            if linhas:
                corpo = "\n".join(linhas).strip()
                trechos.append(Trecho(doc_id, secao, corpo, Counter(normalizar(secao + " " + corpo))))
            secao, linhas = linha[3:].strip(), []
        elif not linha.startswith("# "):
            linhas.append(linha)
    if linhas:
        corpo = "\n".join(linhas).strip()
        trechos.append(Trecho(doc_id, secao, corpo, Counter(normalizar(secao + " " + corpo))))
    return [t for t in trechos if t.texto]


class Indice:
    def __init__(self, pasta: Path):
        self.pasta = pasta
        self.docs = {p.stem: p.read_text(encoding="utf-8") for p in sorted(pasta.glob("*.md"))}
        self.trechos = [t for doc_id, txt in self.docs.items() for t in fatiar(doc_id, txt)]
        n = len(self.trechos) or 1
        df = Counter(termo for t in self.trechos for termo in t.termos)
        self.idf = {termo: math.log(1 + (n - f + 0.5) / (f + 0.5)) for termo, f in df.items()}
        self.tam_medio = sum(sum(t.termos.values()) for t in self.trechos) / n

    def buscar(self, consulta: str, limite: int = 3) -> list[tuple[float, Trecho]]:
        k1, b = 1.5, 0.75
        termos = normalizar(consulta)
        pontuados = []
        for t in self.trechos:
            tam = sum(t.termos.values())
            nota = 0.0
            for termo in termos:
                f = t.termos.get(termo, 0)
                if f:
                    nota += self.idf.get(termo, 0) * f * (k1 + 1) / (f + k1 * (1 - b + b * tam / self.tam_medio))
            if nota > 0:
                pontuados.append((nota, t))
        return sorted(pontuados, key=lambda x: -x[0])[:limite]


class BuscarEntrada(BaseModel):
    consulta: str = Field(description="Palavras-chave em português, ex.: 'política de reembolso'")
    limite: int = Field(default=3, ge=1, le=8, description="Quantos trechos devolver")


class LerEntrada(BaseModel):
    doc_id: str = Field(description="Identificador do documento, ex.: 'politicas' (veio da busca)")


def criar_ferramentas(pasta_docs: Path, max_chars: int = 6000) -> list[Ferramenta]:
    indice = Indice(pasta_docs)

    def buscar_documentos(consulta: str, limite: int = 3) -> str:
        achados = indice.buscar(consulta, limite)
        if not achados:
            return "Nenhum trecho encontrado. Tente sinônimos ou termos mais gerais."
        partes = [
            f"[{t.doc_id} > {t.secao}] (relevância {nota:.1f})\n{t.texto[:600]}"
            for nota, t in achados
        ]
        return "\n\n---\n\n".join(partes)

    def ler_documento(doc_id: str) -> str:
        # Só aceitamos ids conhecidos: evita "path traversal" (ex.: '../../.env').
        if doc_id not in indice.docs:
            raise ValueError(f"Documento '{doc_id}' não existe. Disponíveis: {', '.join(indice.docs)}")
        texto = indice.docs[doc_id]
        if len(texto) > max_chars:
            return texto[:max_chars] + f"\n\n[... cortado em {max_chars} caracteres]"
        return texto

    return [
        Ferramenta(
            nome="buscar_documentos",
            descricao=(
                "Busca trechos na base de conhecimento interna do Café Aurora (cardápio, "
                "políticas, lojas, fornecedores, processos). Use SEMPRE que a pergunta "
                "envolver regras, produtos ou informações da empresa. Devolve trechos com "
                "o id do documento entre colchetes, para você citar a fonte."
            ),
            Entrada=BuscarEntrada,
            funcao=buscar_documentos,
            externo=True,
        ),
        Ferramenta(
            nome="ler_documento",
            descricao=(
                "Lê um documento inteiro da base pelo id (ex.: 'politicas'). Use quando os "
                "trechos da busca não forem suficientes para responder com segurança."
            ),
            Entrada=LerEntrada,
            funcao=ler_documento,
            externo=True,
        ),
    ]
