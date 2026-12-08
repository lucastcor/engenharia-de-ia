"""Exemplo 09 — usando o servidor MCP do Atlas como cliente.

Parte 1 (grátis): conecta ao servidor, lista e chama ferramentas, sem LLM.
Parte 2 (--com-claude): entrega as ferramentas MCP ao Claude via Tool Runner.

Instalar:  uv sync --extra mcp
Rodar:     uv run python exemplos/09_servidor_mcp.py [--com-claude]

Para usar no Claude Code:   claude mcp add atlas -- uv run python -m atlas.servidor_mcp
"""

import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVIDOR = StdioServerParameters(command=sys.executable, args=["-m", "atlas.servidor_mcp"])


async def main(com_claude: bool) -> None:
    async with stdio_client(SERVIDOR) as (leitura, escrita):
        async with ClientSession(leitura, escrita) as sessao:
            await sessao.initialize()                       # aperto de mãos do protocolo

            ferramentas = (await sessao.list_tools()).tools
            print("Ferramentas:", [f.name for f in ferramentas])

            r = await sessao.call_tool("buscar_documentos", {"consulta": "reembolso", "limite": 1})
            print("\nbuscar_documentos ->\n", r.content[0].text[:300])

            if not com_claude:
                return

            from anthropic import AsyncAnthropic
            from anthropic.lib.tools.mcp import async_mcp_tool
            from dotenv import load_dotenv

            load_dotenv()
            client = AsyncAnthropic()
            runner = client.beta.messages.tool_runner(
                model="claude-opus-5-5",
                max_tokens=4000,
                tools=[async_mcp_tool(f, sessao) for f in ferramentas],
                messages=[{"role": "user", "content": "Qual loja faturou mais em março de 2026?"}],
            )
            async for mensagem in runner:
                for b in mensagem.content:
                    if b.type == "tool_use":
                        print(f"-> {b.name}({b.input})")
                    elif b.type == "text":
                        print(b.text)


asyncio.run(main("--com-claude" in sys.argv))
