"""Exemplo 08 — um mini agente de código (o mesmo princípio do Claude Code e do Codex).

Ferramentas: listar, ler e escrever arquivos e rodar comandos Python, tudo
DENTRO da pasta ./sandbox. Escrever e rodar exigem sua aprovação (s/N).

ATENÇÃO: checar caminhos NÃO é isolamento de verdade. Código gerado por um
modelo pode fazer qualquer coisa que o seu usuário pode. Ele roda sem a chave
da API no ambiente, mas ainda poderia abrir o arquivo .env pelo disco. Em
produção, rode em um container ou microVM descartável (Docker, E2B, Modal...).

Rodar:  uv run python exemplos/08_mini_agente_codigo.py "crie troco.py com uma função que calcula o troco e um teste com pytest"
"""

import os
import subprocess
import sys
from pathlib import Path

import anthropic
from dotenv import load_dotenv

SANDBOX = (Path(__file__).parent / "sandbox").resolve()
SANDBOX.mkdir(exist_ok=True)


def caminho_seguro(relativo: str) -> Path:
    p = (SANDBOX / relativo).resolve()
    if not p.is_relative_to(SANDBOX):            # bloqueia "../../.env" e afins
        raise ValueError("Caminho fora da sandbox")
    return p


def aprovar(acao: str) -> bool:
    return input(f"\n  [aprovação] {acao}\n  Permitir? (s/N) ").strip().lower() == "s"


def listar_arquivos(_: dict) -> str:
    arquivos = [str(p.relative_to(SANDBOX)) for p in SANDBOX.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    return "\n".join(sorted(arquivos)) or "(pasta vazia)"


def ler_arquivo(e: dict) -> str:
    return caminho_seguro(e["caminho"]).read_text(encoding="utf-8")[:20_000]


def escrever_arquivo(e: dict) -> str:
    p = caminho_seguro(e["caminho"])
    if not aprovar(f"escrever {e['caminho']} ({len(e['conteudo'])} caracteres)"):
        return "Usuário NÃO aprovou a escrita. Pergunte o que ele prefere."
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(e["conteudo"], encoding="utf-8")
    return f"Arquivo {e['caminho']} salvo."


# Só o que o Python precisa para rodar. A chave da API (que o load_dotenv() pôs no ambiente) fica de fora.
VARIAVEIS_PERMITIDAS = {"PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "TEMP", "TMP", "SYSTEMROOT", "USERPROFILE"}


def ambiente_limpo() -> dict[str, str]:
    return {nome: valor for nome, valor in os.environ.items() if nome in VARIAVEIS_PERMITIDAS}


def rodar_python(e: dict) -> str:
    args = e["argumentos"]
    if not aprovar(f"rodar: python {' '.join(args)}"):
        return "Usuário NÃO aprovou o comando."
    r = subprocess.run([sys.executable, *args], cwd=SANDBOX, env=ambiente_limpo(),
                       capture_output=True, text=True, timeout=60)
    saida = (r.stdout + r.stderr)[-6000:]          # o FINAL da saída costuma ter o erro
    return f"código de saída {r.returncode}\n{saida}"


FERRAMENTAS = {
    "listar_arquivos": (listar_arquivos, "Lista os arquivos da pasta de trabalho.", {}),
    "ler_arquivo": (ler_arquivo, "Lê um arquivo de texto da pasta de trabalho.",
                    {"caminho": {"type": "string", "description": "caminho relativo, ex.: 'troco.py'"}}),
    "escrever_arquivo": (escrever_arquivo, "Cria ou sobrescreve um arquivo com o conteúdo COMPLETO.",
                         {"caminho": {"type": "string"}, "conteudo": {"type": "string"}}),
    "rodar_python": (rodar_python, "Roda 'python <argumentos>' na pasta de trabalho. Ex.: ['-m', 'pytest', '-q'].",
                     {"argumentos": {"type": "array", "items": {"type": "string"}}}),
}
SCHEMAS = [
    {"name": n, "description": d, "input_schema": {"type": "object", "properties": props, "required": list(props)}}
    for n, (_, d, props) in FERRAMENTAS.items()
]

SISTEMA = """Você é um agente de código cuidadoso trabalhando numa pasta isolada.
Fluxo: 1) entenda a pasta (listar/ler), 2) escreva o código, 3) escreva testes,
4) RODE os testes, 5) se falharem, leia o erro e corrija. Só termine com os testes passando.
Ao final, resuma o que fez em até 5 linhas."""


def main() -> None:
    load_dotenv()
    client = anthropic.Anthropic()
    tarefa = sys.argv[1] if len(sys.argv) > 1 else "Crie troco.py com uma função troco(valor_pago, total) e testes com pytest."
    mensagens = [{"role": "user", "content": tarefa}]

    for passo in range(25):
        r = client.messages.create(
            model="claude-opus-5-5", max_tokens=16000, system=SISTEMA, tools=SCHEMAS,
            output_config={"effort": "medium"}, messages=mensagens,
        )
        mensagens.append({"role": "assistant", "content": r.content})
        if r.stop_reason != "tool_use":
            break
        resultados = []
        for b in r.content:
            if b.type != "tool_use":
                continue
            print(f"[{passo}] {b.name} {str(b.input)[:80]}")
            funcao = FERRAMENTAS[b.name][0]
            try:
                conteudo, erro = funcao(b.input), False
            except Exception as ex:                   # erro vira informação para o modelo
                conteudo, erro = f"{type(ex).__name__}: {ex}", True
            resultados.append({"type": "tool_result", "tool_use_id": b.id, "content": conteudo, "is_error": erro})
        mensagens.append({"role": "user", "content": resultados})

    print("\n" + "".join(b.text for b in r.content if b.type == "text"))


if __name__ == "__main__":   # só roda o agente quando você executa o arquivo; importar não chama a API
    main()
