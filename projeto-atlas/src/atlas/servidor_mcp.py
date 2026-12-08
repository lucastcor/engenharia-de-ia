"""Expõe as ferramentas do Atlas como um servidor MCP (Model Context Protocol).

Assim QUALQUER cliente MCP (Claude Code, Claude Desktop, Cursor, outros agentes)
pode usar a base do Café Aurora, sem copiar código.

Instalar:  uv sync --extra mcp      (ou: pip install "mcp>=2")
Rodar:     python -m atlas.servidor_mcp          (transporte stdio)

Observação: no SDK `mcp` 2.x a classe se chama MCPServer (antes era FastMCP).
"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from .config import Settings
from .tools import criar_registro

settings = Settings.do_ambiente()
registro = criar_registro(settings)

mcp = MCPServer("atlas-cafe-aurora", instructions="Base de conhecimento e vendas do Café Aurora (dados fictícios).")


def executar(nome: str, argumentos: dict) -> str:
    """Roda a ferramenta do Atlas. Se ela falhou, levanta ToolError: o cliente MCP recebe is_error=True."""
    resultado = registro.executar(nome, argumentos)
    if resultado.erro:
        raise ToolError(resultado.conteudo)
    return resultado.conteudo


@mcp.tool()
def buscar_documentos(consulta: str, limite: int = 3) -> str:
    """Busca trechos na base de conhecimento do Café Aurora (cardápio, políticas, lojas)."""
    return executar("buscar_documentos", {"consulta": consulta, "limite": limite})


@mcp.tool()
def consultar_vendas(sql: str) -> str:
    """Executa um SELECT (SQLite) na tabela 'vendas' (data, loja, produto, categoria, quantidade, preco_unitario, total)."""
    return executar("consultar_vendas", {"sql": sql})


@mcp.resource("atlas://documentos")
def listar_documentos() -> str:
    """Lista os documentos disponíveis na base."""
    return "\n".join(p.stem for p in sorted((settings.dir_dados / "docs").glob("*.md")))


if __name__ == "__main__":
    mcp.run()  # stdio por padrão; use mcp.run("streamable-http") para servir via HTTP
