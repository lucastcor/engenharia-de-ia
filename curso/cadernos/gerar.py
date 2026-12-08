"""Gera os cadernos Jupyter do curso a partir dos fontes em formato "percent".

Uso, de dentro da pasta curso/ (com um Python que tenha nbformat, nbclient, ipykernel e o atlas):
    python cadernos/gerar.py          # todos os cadernos
    python cadernos/gerar.py 04 06    # só os que começam com 04 ou 06

Cada fonte cadernos/fonte/NN_nome.py vira ../projeto-atlas/notebooks/NN_nome.ipynb,
executado do começo ao fim para gravar as saídas.

Marcadores de célula (o mesmo formato do Jupytext e do VS Code):
    # %% [markdown]                  texto (cada linha começa com "# ")
    # %%                             código
    # %% tags=["requer-chave"]       chama a API: não é executada aqui
    # %% tags=["exercicio"]          o esqueleto que o aluno completa
    # %% tags=["solucao"]            a resposta do exercício anterior; o código fica escondido no Jupyter

Ordem de um exercício: enunciado (markdown) → "exercicio" → célula de teste → "solucao".
Assim quem roda as células em sequência testa a própria função antes de ver a resposta.
Para gravar as saídas, o gerador executa o código da solução no lugar do esqueleto,
pula a célula "solucao" e depois devolve o esqueleto, sem saídas, ao caderno.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

AQUI = Path(__file__).resolve().parent
FONTES = AQUI / "fonte"
DESTINO = AQUI.parent.parent / "projeto-atlas" / "notebooks"
NAO_EXECUTAR = {"requer-chave"}
MARCA = re.compile(r"^# %%(?P<md> \[markdown\])?(?:\s+tags=(?P<tags>\[.*\]))?\s*$")


def ler_fonte(caminho: Path) -> list[nbformat.NotebookNode]:
    """Divide o arquivo em células. Devolve a lista de células do nbformat."""
    celulas: list[tuple[str, list[str], list[str]]] = []   # (tipo, tags, linhas)
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        m = MARCA.match(linha)
        if m:
            celulas.append(("markdown" if m["md"] else "code", json.loads(m["tags"] or "[]"), []))
        elif celulas:
            celulas[-1][2].append(linha)
    saida = []
    for tipo, tags, linhas in celulas:
        while linhas and not linhas[0].strip():
            linhas.pop(0)
        while linhas and not linhas[-1].strip():
            linhas.pop()
        if tipo == "markdown":
            texto = "\n".join(re.sub(r"^# ?", "", l) for l in linhas)
            cel = nbformat.v4.new_markdown_cell(texto)
        else:
            cel = nbformat.v4.new_code_cell("\n".join(linhas))
            if tags:
                cel.metadata["tags"] = tags
            if "solucao" in tags:
                cel.metadata["jupyter"] = {"source_hidden": True}
        saida.append(cel)
    return saida


def parear_exercicios(nome: str, celulas: list) -> dict[int, int]:
    """Liga cada célula "exercicio" à próxima "solucao". Devolve {índice do exercício: índice da solução}."""
    pares, aberto = {}, None
    for i, cel in enumerate(celulas):
        tags = cel.metadata.get("tags", [])
        if "exercicio" in tags:
            if aberto is not None:
                raise SystemExit(f"{nome}: o exercício da célula {aberto + 1} não tem solução")
            aberto = i
        elif "solucao" in tags:
            if aberto is None:
                raise SystemExit(f"{nome}: a solução da célula {i + 1} não tem exercício antes")
            pares[aberto], aberto = i, None
    if aberto is not None:
        raise SystemExit(f"{nome}: o exercício da célula {aberto + 1} não tem solução")
    return pares


def gerar(fonte: Path) -> Path:
    nb = nbformat.v4.new_notebook()
    nb.metadata = {
        "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
        "language_info": {"name": "python"},
    }
    nb.cells = ler_fonte(fonte)
    for i, cel in enumerate(nb.cells, 1):   # ids fixos: gerar de novo não muda o arquivo à toa
        cel.id = f"celula-{i:02d}"
    pares = parear_exercicios(fonte.name, nb.cells)
    esqueletos = {}
    for e, s in pares.items():   # roda a solução no lugar do esqueleto
        esqueletos[e] = nb.cells[e].source
        nb.cells[e].source = nb.cells[s].source
    pular = set(pares.values())
    for i, cel in enumerate(nb.cells):   # marca o que não roda aqui (o nbclient pula "skip-execution")
        if i in pular or set(cel.metadata.get("tags", [])) & NAO_EXECUTAR:
            cel.metadata["tags"] = cel.metadata.get("tags", []) + ["skip-execution"]
    DESTINO.mkdir(parents=True, exist_ok=True)
    cliente = NotebookClient(nb, timeout=180, kernel_name="python3", record_timing=False,
                             resources={"metadata": {"path": str(DESTINO)}})
    cliente.execute()
    for e, fonte_original in esqueletos.items():
        nb.cells[e].source = fonte_original
        nb.cells[e].outputs = []
        nb.cells[e].execution_count = None
    for cel in nb.cells:
        if "skip-execution" in cel.metadata.get("tags", []):
            cel.metadata["tags"] = [t for t in cel.metadata["tags"] if t != "skip-execution"]
    texto = nbformat.writes(nb)
    if "/Users/" in texto or "/home/" in texto or "C:\\\\Users" in texto:
        raise SystemExit(f"{fonte.name}: a saída mostra um caminho do seu computador. Não imprima caminhos absolutos.")
    alvo = DESTINO / (fonte.stem + ".ipynb")
    alvo.write_text(texto, encoding="utf-8")
    return alvo


if __name__ == "__main__":
    filtros = sys.argv[1:]
    fontes = sorted(f for f in FONTES.glob("*.py") if not filtros or any(f.name.startswith(x) for x in filtros))
    if not fontes:
        raise SystemExit("Nenhuma fonte encontrada.")
    for f in fontes:
        print("gerando", f.name, "...", flush=True)
        alvo = gerar(f)
        print("  ok:", alvo.relative_to(AQUI.parent.parent))
