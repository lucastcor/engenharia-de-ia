"""O servidor MCP precisa avisar o cliente quando uma ferramenta falha (is_error)."""

import anyio
import pytest

pytest.importorskip("mcp")      # o MCP é um extra opcional: sem ele, estes testes são pulados

from mcp import Client  # noqa: E402

from atlas.servidor_mcp import mcp  # noqa: E402


def chamar(nome: str, argumentos: dict):
    async def conversa():
        async with Client(mcp) as cliente:          # cliente e servidor no mesmo processo, sem rede
            return await cliente.call_tool(nome, argumentos)

    return anyio.run(conversa)


def test_recusa_chega_como_erro():
    r = chamar("consultar_vendas", {"sql": "DROP TABLE vendas"})
    assert r.is_error
    assert "Recusado" in r.content[0].text


def test_consulta_valida_chega_sem_erro():
    r = chamar("consultar_vendas", {"sql": "SELECT COUNT(*) FROM vendas"})
    assert not r.is_error
    assert "COUNT(*)" in r.content[0].text
