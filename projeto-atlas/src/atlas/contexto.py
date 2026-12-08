"""Gestão do contexto de uma conversa (memória de curto prazo).

Cada volta do loop reenvia TODO o histórico. Conversas longas ficam caras, lentas
e pioram a qualidade ("context rot"). Solução: quando o histórico passa de um
limite, resumimos tudo e começamos uma conversa nova a partir do resumo.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from .agente import Agente, ResultadoAgente
from .llm import Cliente

PROMPT_RESUMO = """Resuma a conversa abaixo para que outro assistente possa continuá-la.
Use exatamente estas seções:
OBJETIVO DO USUÁRIO:
DECISÕES E RESPOSTAS JÁ DADAS:
FATOS E NÚMEROS IMPORTANTES (com fonte):
PENDÊNCIAS:

<conversa>
{conversa}
</conversa>"""


def _campo(bloco: Any, nome: str) -> Any:
    """Blocos podem ser dicts (que nós criamos) ou objetos do SDK (que a API devolve)."""
    return bloco.get(nome) if isinstance(bloco, dict) else getattr(bloco, nome, None)


def _texto_de(conteudo: Any, max_resultado: int | None = 400) -> str:
    """Converte o conteúdo de uma mensagem (texto ou lista de blocos) em texto legível.

    `max_resultado` corta cada resultado de ferramenta: 400 caracteres bastam para o resumo.
    Com `None`, o resultado entra inteiro (é o que a estimativa de tokens precisa).
    """
    if isinstance(conteudo, str):
        return conteudo
    partes = []
    for bloco in conteudo:
        tipo = _campo(bloco, "type")
        if tipo == "text":
            partes.append(_campo(bloco, "text"))
        elif tipo == "tool_use":
            entrada = json.dumps(_campo(bloco, "input"), ensure_ascii=False)
            partes.append(f"[chamou {_campo(bloco, 'name')}({entrada})]")
        elif tipo == "tool_result":
            partes.append(f"[resultado: {str(_campo(bloco, 'content'))[:max_resultado]}]")
    return "\n".join(partes)


def estimar_tokens(mensagens: list[dict[str, Any]]) -> int:
    """Estimativa rápida (~4 caracteres por token). Para o número exato use
    client.messages.count_tokens(...)."""
    return sum(len(_texto_de(m["content"], max_resultado=None)) for m in mensagens) // 4


def compactar(cliente: Cliente, modelo: str, mensagens: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Gera um resumo estruturado e devolve um histórico NOVO que começa por ele.

    Não editamos o histórico antigo: começamos outro. Assim nenhum par
    tool_use/tool_result fica quebrado no meio, e o cache do novo começo vale de novo.
    """
    conversa = "\n\n".join(f"{m['role'].upper()}: {_texto_de(m['content'])}" for m in mensagens)
    resposta = cliente.create(
        model=modelo,
        max_tokens=4000,
        output_config={"effort": "low"},
        messages=[{"role": "user", "content": PROMPT_RESUMO.format(conversa=conversa)}],
    )
    resumo = "".join(b.text for b in resposta.content if b.type == "text")
    return [{"role": "user", "content": f"<resumo_da_conversa_anterior>\n{resumo}\n</resumo_da_conversa_anterior>"}]


@dataclass
class Sessao:
    """Uma conversa com vários turnos. Guarda o histórico entre perguntas."""
    agente: Agente
    limite_tokens: int = 60_000
    mensagens: list[dict[str, Any]] = field(default_factory=list)
    compactacoes: int = 0

    def perguntar(self, pergunta: str) -> ResultadoAgente:
        if estimar_tokens(self.mensagens) > self.limite_tokens:
            self.mensagens = compactar(self.agente.cliente, self.agente.settings.modelo_rapido, self.mensagens)
            self.compactacoes += 1
            self.agente.congelar_memoria()   # histórico novo: o cache recomeça, a memória pode atualizar
        resultado = self.agente.executar(pergunta, historico=self.mensagens)
        self.mensagens = resultado.mensagens
        return resultado
