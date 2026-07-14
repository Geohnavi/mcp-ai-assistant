"""Manages connections to one or more MCP servers over stdio."""

import logging
from contextlib import AsyncExitStack
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from .config import ServerConfig

logger = logging.getLogger(__name__)


class MCPManager:
    """Connects to configured MCP servers and routes tool calls.

    Tool names are namespaced as "<server>__<tool>" so multiple servers
    can expose tools with the same name without collisions.
    """

    def __init__(self, server_configs: list[ServerConfig]):
        self._configs = server_configs
        self._stack = AsyncExitStack()
        self._sessions: dict[str, ClientSession] = {}
        # namespaced tool name -> (server name, original tool name)
        self._tool_index: dict[str, tuple[str, str]] = {}
        self._tools: list[dict[str, Any]] = []

    async def __aenter__(self) -> "MCPManager":
        await self.connect()
        return self

    async def __aexit__(self, *exc) -> None:
        await self.close()

    async def connect(self) -> None:
        """Spawn every configured server and index its tools."""
        for cfg in self._configs:
            params = StdioServerParameters(
                command=cfg.command, args=cfg.args, env=cfg.env
            )
            try:
                read, write = await self._stack.enter_async_context(
                    stdio_client(params)
                )
                session = await self._stack.enter_async_context(
                    ClientSession(read, write)
                )
                await session.initialize()
            except Exception:
                logger.exception("Failed to connect to MCP server %r", cfg.name)
                continue

            self._sessions[cfg.name] = session
            result = await session.list_tools()
            for tool in result.tools:
                namespaced = f"{cfg.name}__{tool.name}"
                self._tool_index[namespaced] = (cfg.name, tool.name)
                self._tools.append(
                    {
                        "name": namespaced,
                        "description": tool.description or "",
                        "input_schema": tool.inputSchema,
                    }
                )
            logger.info(
                "Connected to %r (%d tools)", cfg.name, len(result.tools)
            )

    @property
    def tools(self) -> list[dict[str, Any]]:
        """Tool definitions in Anthropic API format."""
        return self._tools

    async def call_tool(self, namespaced_name: str, arguments: dict[str, Any]) -> str:
        """Route a tool call to the owning server and return text output."""
        if namespaced_name not in self._tool_index:
            return f"Error: unknown tool {namespaced_name!r}"
        server_name, tool_name = self._tool_index[namespaced_name]
        session = self._sessions[server_name]
        try:
            result = await session.call_tool(tool_name, arguments)
        except Exception as exc:
            logger.exception("Tool call %r failed", namespaced_name)
            return f"Error calling {namespaced_name}: {exc}"

        parts = []
        for block in result.content:
            if getattr(block, "type", None) == "text":
                parts.append(block.text)
        text = "\n".join(parts) or "(no output)"
        if getattr(result, "isError", False):
            return f"Tool error: {text}"
        return text

    async def close(self) -> None:
        await self._stack.aclose()
        self._sessions.clear()
