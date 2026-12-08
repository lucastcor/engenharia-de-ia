"""Aprovação humana assíncrona: o agente pausa, a pessoa decide depois, o agente retoma.

No terminal, `AprovadorTerminal` pergunta e espera a resposta na hora. Num servidor
não há ninguém esperando: a decisão pode chegar minutos ou horas depois, talvez em
outra cópia do servidor. Por isso o pedido e a decisão ficam num banco.

O fluxo:
1. o agente pede uma ação que exige aprovação;
2. `AprovadorComFila` não acha uma decisão gravada e levanta `AprovacaoPendente`;
3. `perguntar_com_aprovacao` registra o pedido e devolve `aguardando_aprovacao`;
4. alguém chama `fila.decidir(...)`;
5. a mesma pergunta roda de novo, a partir do último checkpoint, e agora a decisão existe.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .agente import ResultadoAgente
from .checkpoints import SessaoDuravel

ESQUEMA = """
CREATE TABLE IF NOT EXISTS aprovacoes (
    conversa_id  TEXT NOT NULL,
    chave        TEXT NOT NULL,       -- resumo de ferramenta + argumentos
    ferramenta   TEXT NOT NULL,
    argumentos   TEXT NOT NULL,       -- JSON: o que a pessoa vai ler antes de decidir
    pergunta     TEXT NOT NULL,       -- a pergunta do usuário que levou a este pedido
    pedido_em    REAL NOT NULL,
    aprovado     INTEGER,             -- NULL = pendente, 1 = aprovado, 0 = negado
    decidido_por TEXT,
    decidido_em  REAL,
    PRIMARY KEY (conversa_id, chave)
)
"""


def chave_da_acao(ferramenta: str, argumentos: dict[str, Any]) -> str:
    """A mesma ferramenta com os mesmos argumentos dá sempre a mesma chave."""
    texto = ferramenta + "\n" + json.dumps(argumentos, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


class AprovacaoPendente(Exception):
    """A ação precisa de uma decisão humana que ainda não existe."""

    def __init__(self, ferramenta: str, argumentos: dict[str, Any]):
        super().__init__(f"Aguardando aprovação para {ferramenta}")
        self.ferramenta = ferramenta
        self.argumentos = argumentos
        self.chave = chave_da_acao(ferramenta, argumentos)


@dataclass(frozen=True)
class Pedido:
    conversa_id: str
    chave: str
    ferramenta: str
    argumentos: dict[str, Any]
    pergunta: str
    aprovado: bool | None
    decidido_por: str | None


class FilaDeAprovacoes:
    def __init__(self, arquivo: Path):
        self.arquivo = arquivo
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._conectar()) as con, con:
            con.execute(ESQUEMA)

    def _conectar(self) -> sqlite3.Connection:
        return sqlite3.connect(self.arquivo, timeout=10)

    def registrar(self, conversa_id: str, pendente: AprovacaoPendente, pergunta: str) -> None:
        """Grava o pedido. Registrar duas vezes o mesmo pedido não cria duplicata."""
        with closing(self._conectar()) as con, con:
            con.execute(
                "INSERT OR IGNORE INTO aprovacoes (conversa_id, chave, ferramenta, argumentos, pergunta, pedido_em) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (conversa_id, pendente.chave, pendente.ferramenta,
                 json.dumps(pendente.argumentos, ensure_ascii=False), pergunta, time.time()))

    def decidir(self, conversa_id: str, chave: str, aprovado: bool, por: str) -> None:
        """Grava a decisão de uma pessoa. Uma decisão já tomada não muda."""
        with closing(self._conectar()) as con, con:
            mudou = con.execute(
                "UPDATE aprovacoes SET aprovado = ?, decidido_por = ?, decidido_em = ? "
                "WHERE conversa_id = ? AND chave = ? AND aprovado IS NULL",
                (int(aprovado), por, time.time(), conversa_id, chave)).rowcount
        if not mudou:
            raise LookupError("Não há pedido pendente com essa chave nesta conversa.")

    def decisao(self, conversa_id: str, chave: str) -> bool | None:
        """`True` ou `False` se alguém já decidiu; `None` se está pendente ou não existe."""
        with closing(self._conectar()) as con:
            linha = con.execute("SELECT aprovado FROM aprovacoes WHERE conversa_id = ? AND chave = ?",
                                (conversa_id, chave)).fetchone()
        return None if linha is None or linha[0] is None else bool(linha[0])

    def pendentes(self, conversa_id: str | None = None) -> list[Pedido]:
        sql = ("SELECT conversa_id, chave, ferramenta, argumentos, pergunta, aprovado, decidido_por "
               "FROM aprovacoes WHERE aprovado IS NULL")
        valores: tuple[Any, ...] = ()
        if conversa_id is not None:
            sql, valores = sql + " AND conversa_id = ?", (conversa_id,)
        with closing(self._conectar()) as con:
            linhas = con.execute(sql + " ORDER BY pedido_em", valores).fetchall()
        return [Pedido(c, k, f, json.loads(a), p, None, quem) for c, k, f, a, p, _, quem in linhas]


class AprovadorComFila:
    """Aprovador para servidores: consulta as decisões gravadas em vez de perguntar na hora."""

    def __init__(self, fila: FilaDeAprovacoes, conversa_id: str):
        self.fila = fila
        self.conversa_id = conversa_id

    def aprovar(self, ferramenta: str, argumentos: dict[str, Any]) -> bool:
        decisao = self.fila.decisao(self.conversa_id, chave_da_acao(ferramenta, argumentos))
        if decisao is None:
            raise AprovacaoPendente(ferramenta, argumentos)   # interrompe o loop do agente
        return decisao


def perguntar_com_aprovacao(sessao: SessaoDuravel, fila: FilaDeAprovacoes, pergunta: str) -> ResultadoAgente:
    """Faz a pergunta. Se o agente precisar de uma aprovação que ainda não existe, pausa.

    Nada é gravado nos checkpoints durante a pausa: a conversa fica no estado de antes
    da pergunta. Para retomar depois da decisão, chame esta função de novo com a mesma
    pergunta (ela está guardada no pedido).
    """
    sessao.agente.aprovador = AprovadorComFila(fila, sessao.conversa_id)
    try:
        return sessao.perguntar(pergunta)
    except AprovacaoPendente as pendente:
        fila.registrar(sessao.conversa_id, pendente, pergunta)
        return ResultadoAgente(
            resposta=f"Preciso de aprovação para executar {pendente.ferramenta}. Pedido: {pendente.chave}.",
            motivo_parada="aguardando_aprovacao", passos=0, custo_usd=0.0,
            trace_id=sessao.agente.tracer.trace_id, ferramentas_usadas=[pendente.ferramenta], mensagens=[])
