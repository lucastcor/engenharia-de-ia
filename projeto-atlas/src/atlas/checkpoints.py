"""Checkpoints: o estado de cada conversa salvo em SQLite, com volta no tempo.

A `Sessao` guarda o histórico na memória do processo: se o servidor reinicia, a
conversa some. Aqui o histórico vai para um banco depois de cada turno. Com isso:
- a conversa sobrevive a reinícios e pode continuar em outra cópia do servidor;
- cada usuário tem o próprio estado, e dois pedidos não pisam um no outro;
- dá para voltar a qualquer ponto e rodar de novo (depuração com "viagem no tempo").
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .agente import Agente, ResultadoAgente
from .contexto import Sessao, _campo

ESQUEMA = """
CREATE TABLE IF NOT EXISTS checkpoints (
    conversa_id   TEXT    NOT NULL,
    numero        INTEGER NOT NULL,          -- 1 = estado depois do 1º turno
    criado_em     REAL    NOT NULL,
    pergunta      TEXT    NOT NULL,
    motivo_parada TEXT    NOT NULL,
    custo_usd     REAL    NOT NULL,
    trace_id      TEXT    NOT NULL,
    mensagens     TEXT    NOT NULL,          -- o histórico inteiro, em JSON
    PRIMARY KEY (conversa_id, numero)        -- dois processos não gravam o mesmo número
)
"""


class ConflitoDeEstado(Exception):
    """Outro pedido gravou o mesmo checkpoint antes. Quem perdeu a corrida deve recarregar."""


def serializar(mensagens: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Troca os blocos do SDK (objetos) por dicionários, para o histórico caber em JSON.

    A API aceita os dois formatos de volta, então um histórico carregado do banco
    funciona em `Agente.executar` do mesmo jeito que o original.
    """
    def bloco(b: Any) -> Any:
        return b if isinstance(b, dict) else b.model_dump(mode="json", exclude_unset=True)

    saida = []
    for m in mensagens:
        conteudo = m["content"]
        if not isinstance(conteudo, str):
            conteudo = [bloco(b) for b in conteudo]
        saida.append({"role": m["role"], "content": conteudo})
    return saida


@dataclass(frozen=True)
class Checkpoint:
    conversa_id: str
    numero: int
    criado_em: float
    pergunta: str
    motivo_parada: str
    custo_usd: float
    trace_id: str
    mensagens: list[dict[str, Any]]


class Checkpoints:
    """O banco de checkpoints. Só acrescenta: nenhum método edita ou apaga um estado salvo."""

    def __init__(self, arquivo: Path):
        self.arquivo = arquivo
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._conectar()) as con, con:
            con.execute(ESQUEMA)
        self._travas: dict[str, threading.Lock] = {}
        self._trava_mestra = threading.Lock()

    def _conectar(self) -> sqlite3.Connection:
        # Uma conexão por operação: conexões do sqlite3 não devem ser divididas entre threads.
        return sqlite3.connect(self.arquivo, timeout=10)

    def trava(self, conversa_id: str) -> threading.Lock:
        """Uma trava por conversa: usuários diferentes não esperam uns pelos outros."""
        with self._trava_mestra:
            return self._travas.setdefault(conversa_id, threading.Lock())

    def salvar(self, conversa_id: str, numero: int, mensagens: list[dict[str, Any]], *, pergunta: str = "",
               motivo_parada: str = "", custo_usd: float = 0.0, trace_id: str = "") -> Checkpoint:
        cp = Checkpoint(conversa_id, numero, time.time(), pergunta, motivo_parada, custo_usd, trace_id,
                        serializar(mensagens))
        try:
            with closing(self._conectar()) as con, con:
                con.execute("INSERT INTO checkpoints VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                            (cp.conversa_id, cp.numero, cp.criado_em, cp.pergunta, cp.motivo_parada,
                             cp.custo_usd, cp.trace_id, json.dumps(cp.mensagens, ensure_ascii=False)))
        except sqlite3.IntegrityError:
            raise ConflitoDeEstado(f"O checkpoint {numero} da conversa {conversa_id} já existe.") from None
        return cp

    def carregar(self, conversa_id: str, numero: int | None = None) -> Checkpoint | None:
        """O checkpoint pedido ou, sem `numero`, o mais recente. `None` se não existir."""
        sql = "SELECT * FROM checkpoints WHERE conversa_id = ?"
        valores: tuple[Any, ...] = (conversa_id,)
        if numero is not None:
            sql, valores = sql + " AND numero = ?", (conversa_id, numero)
        with closing(self._conectar()) as con:
            linha = con.execute(sql + " ORDER BY numero DESC LIMIT 1", valores).fetchone()
        return Checkpoint(*linha[:7], json.loads(linha[7])) if linha else None

    def listar(self, conversa_id: str) -> list[Checkpoint]:
        """Todos os checkpoints da conversa, do mais antigo ao mais novo."""
        with closing(self._conectar()) as con:
            linhas = con.execute("SELECT * FROM checkpoints WHERE conversa_id = ? ORDER BY numero",
                                 (conversa_id,)).fetchall()
        return [Checkpoint(*linha[:7], json.loads(linha[7])) for linha in linhas]

    def bifurcar(self, conversa_id: str, numero: int, nova_conversa_id: str) -> int:
        """Copia os checkpoints 1..numero para uma conversa nova. A original fica intacta."""
        with closing(self._conectar()) as con, con:
            cursor = con.execute(
                "INSERT INTO checkpoints SELECT ?, numero, criado_em, pergunta, motivo_parada, custo_usd, "
                "trace_id, mensagens FROM checkpoints WHERE conversa_id = ? AND numero <= ?",
                (nova_conversa_id, conversa_id, numero))
        return cursor.rowcount


class SessaoDuravel:
    """Uma conversa cujo histórico mora no banco, e não na memória do processo."""

    def __init__(self, agente: Agente, checkpoints: Checkpoints, conversa_id: str, limite_tokens: int = 60_000):
        self.agente = agente
        self.checkpoints = checkpoints
        self.conversa_id = conversa_id
        self.limite_tokens = limite_tokens

    def perguntar(self, pergunta: str) -> ResultadoAgente:
        with self.checkpoints.trava(self.conversa_id):          # um pedido por vez em cada conversa
            ultimo = self.checkpoints.carregar(self.conversa_id)
            sessao = Sessao(self.agente, self.limite_tokens, mensagens=ultimo.mensagens if ultimo else [])
            r = sessao.perguntar(pergunta)                       # se quebrar aqui, nada é gravado
            if r.motivo_parada == "max_tokens":
                return r      # resposta cortada pode terminar num tool_use sem resultado: não vira checkpoint
            self.checkpoints.salvar(
                self.conversa_id, (ultimo.numero if ultimo else 0) + 1, r.mensagens, pergunta=pergunta,
                motivo_parada=r.motivo_parada, custo_usd=r.custo_usd, trace_id=r.trace_id)
            return r


def reexecutar(agente: Agente, checkpoints: Checkpoints, conversa_id: str, numero: int) -> ResultadoAgente:
    """Roda de novo o turno `numero`, partindo do estado salvo logo antes dele. Não grava nada.

    É a "viagem no tempo": o mesmo estado e a mesma pergunta, com o agente que você
    passar (por exemplo, com uma ferramenta consertada ou um prompt novo).
    """
    alvo = checkpoints.carregar(conversa_id, numero)
    if alvo is None:
        raise LookupError(f"A conversa {conversa_id} não tem o checkpoint {numero}.")
    antes = checkpoints.carregar(conversa_id, numero - 1) if numero > 1 else None
    return agente.executar(alvo.pergunta, historico=antes.mensagens if antes else [])


def linha_do_tempo(mensagens: list[dict[str, Any]]) -> list[str]:
    """Um histórico em linhas curtas, uma por acontecimento, para ler durante a depuração."""
    linhas = []
    for m in mensagens:
        if isinstance(m["content"], str):
            linhas.append(f"{'usuário' if m['role'] == 'user' else 'agente'}: {m['content'][:120]}")
            continue
        for b in m["content"]:
            tipo = _campo(b, "type")
            if tipo == "text" and _campo(b, "text"):
                linhas.append(f"agente: {_campo(b, 'text')[:120]}")
            elif tipo == "tool_use":
                linhas.append(f"  -> {_campo(b, 'name')}({json.dumps(_campo(b, 'input'), ensure_ascii=False)[:100]})")
            elif tipo == "tool_result":
                marca = "ERRO" if _campo(b, "is_error") else "ok"
                linhas.append(f"  <- [{marca}] {str(_campo(b, 'content'))[:100]}")
    return linhas
