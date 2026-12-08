"""Interface de terminal do Atlas.

Uso:
    atlas                         # conversa interativa
    atlas "qual produto mais vendeu em março?"
    atlas --equipe "compare as lojas e sugira ações"
    atlas --revisar "escreva o relatório de março"   # passa a resposta pelo crítico
"""

from __future__ import annotations

import argparse
import sys

from .agente import Evento
from .config import Settings
from .contexto import Sessao
from .equipe import pesquisar_em_equipe
from .fabrica import criar_atlas
from .guardrails import AprovadorTerminal
from .workflows import refinar_relatorio, responder_conversa, rotear

AJUDA = "Comandos: /memoria  /custo (da sessão)  /nova  /sair"


def mostrar(evento: Evento) -> None:
    if evento.tipo == "texto":
        print(evento.dados["delta"], end="", flush=True)
    elif evento.tipo == "ferramenta":
        args = ", ".join(f"{k}={str(v)[:50]!r}" for k, v in evento.dados["entrada"].items())
        print(f"\n  -> {evento.dados['nome']}({args})", flush=True)
    elif evento.tipo == "resultado" and evento.dados["erro"]:
        print(f"  !! erro: {evento.dados['previa'][:120]}", flush=True)
    elif evento.tipo == "aviso":
        print(f"\n  [aviso] {evento.dados['mensagem']}", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Atlas, o agente de pesquisa do Café Aurora")
    parser.add_argument("pergunta", nargs="?", help="pergunta única (sem ela, abre o modo conversa)")
    parser.add_argument("--equipe", action="store_true", help="usa o modo multiagente")
    parser.add_argument("--revisar", action="store_true", help="revisa a resposta com o crítico (reflexão)")
    args = parser.parse_args(argv)

    settings = Settings.do_ambiente()
    agente = criar_atlas(settings, aprovador=AprovadorTerminal(), ao_evento=mostrar)

    if args.equipe and args.pergunta:
        r = pesquisar_em_equipe(agente.cliente, agente.registro, settings, args.pergunta, agente.tracer)
        print("Subperguntas:", *r.subperguntas, sep="\n  - ")
        print("\n" + r.resposta)
        print(f"\n  (equipe de {len(r.parciais)} trabalhadores, US$ {r.custo_usd:.4f})")
        return 0

    sessao = Sessao(agente)
    if args.pergunta:
        r = sessao.perguntar(args.pergunta)
        print()
        if args.revisar and r.motivo_parada == "fim":
            final, revisoes = refinar_relatorio(agente.cliente, settings, args.pergunta, r.resposta,
                                                tracer=agente.tracer)
            if not revisoes[0].aprovado:
                print("\n--- versão revisada pelo crítico ---\n" + final)
        print(f"\n  (US$ {agente.tracer.resumo()['custo_usd']:.4f})")
        return 0

    print(f"Atlas pronto. {AJUDA}")
    while True:
        try:
            pergunta = input("\nvocê> ").strip()
        except (EOFError, KeyboardInterrupt):
            return 0
        if not pergunta:
            continue
        if pergunta == "/sair":
            return 0
        if pergunta == "/nova":
            sessao = Sessao(agente)
            print("Nova conversa.")
            continue
        if pergunta == "/memoria":
            print(agente.memoria.como_bloco() if agente.memoria else "(sem memória)")
            continue
        if pergunta == "/custo":
            print(agente.tracer.resumo(todos=True))   # soma agente, roteador e conversa
            continue
        print("atlas> ", end="")
        # Workflow de roteamento: conversa simples não precisa do agente completo.
        if rotear(agente.cliente, settings, pergunta, agente.tracer).categoria == "conversa":
            print(responder_conversa(agente.cliente, settings, pergunta, agente.tracer))
            continue
        r = sessao.perguntar(pergunta)
        print(f"\n  ({r.passos} passos, US$ {r.custo_usd:.4f}, parada: {r.motivo_parada})")


if __name__ == "__main__":
    sys.exit(main())
