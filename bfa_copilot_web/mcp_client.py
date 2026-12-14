"""Cliente stdio para o servidor bfa-mcp.

Gere o ciclo de vida do subprocesso MCP e expõe uma interface simples:
list_tools() / call_tool(name, args). Usado pelo loop de tool-use do backend.
"""
from __future__ import annotations

import os
import shlex
from contextlib import AsyncExitStack
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class BfaMcpClient:
    """Cliente singleton para o subprocesso bfa-mcp (stdio)."""

    def __init__(self) -> None:
        self.session: ClientSession | None = None
        self._stack: AsyncExitStack | None = None
        self._tools_cache: list[dict[str, Any]] | None = None

    async def start(self) -> None:
        if self.session is not None:
            return
        command = os.getenv("BFA_MCP_COMMAND", "python")
        args_raw = os.getenv("BFA_MCP_ARGS", "-m server")
        args = shlex.split(args_raw)
        env = os.environ.copy()
        env.setdefault("BFA_PROFILE", "copilot")

        params = StdioServerParameters(command=command, args=args, env=env)
        self._stack = AsyncExitStack()
        read, write = await self._stack.enter_async_context(stdio_client(params))
        self.session = await self._stack.enter_async_context(ClientSession(read, write))
        await self.session.initialize()

    async def stop(self) -> None:
        if self._stack is not None:
            await self._stack.aclose()
        self._stack = None
        self.session = None
        self._tools_cache = None

    async def list_tools(self) -> list[dict[str, Any]]:
        """Devolve a lista de tools no formato esperado pela Anthropic Messages API."""
        if self._tools_cache is not None:
            return self._tools_cache
        assert self.session is not None, "MCP client not started"
        result = await self.session.list_tools()
        self._tools_cache = [
            {
                "name": t.name,
                "description": t.description or "",
                "input_schema": t.inputSchema or {"type": "object", "properties": {}},
            }
            for t in result.tools
        ]
        return self._tools_cache

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> str:
        assert self.session is not None, "MCP client not started"
        result = await self.session.call_tool(name, arguments)
        parts: list[str] = []
        for block in result.content:
            text = getattr(block, "text", None)
            if text:
                parts.append(text)
        return "\n".join(parts) if parts else "(sem conteúdo)"
