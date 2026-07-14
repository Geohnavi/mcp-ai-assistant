"""Claude agent loop: send messages, execute MCP tool calls, repeat."""

import logging
from typing import Any

from anthropic import AsyncAnthropic

from .config import Settings
from .mcp_manager import MCPManager

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
You are a helpful AI assistant with access to external tools provided by \
MCP (Model Context Protocol) servers. Use tools when they help answer the \
user's request; otherwise answer directly. Be concise."""

MAX_TOOL_ROUNDS = 10


class Agent:
    """Multi-turn conversational agent backed by Claude + MCP tools."""

    def __init__(self, settings: Settings, mcp: MCPManager):
        self._client = AsyncAnthropic(api_key=settings.api_key)
        self._settings = settings
        self._mcp = mcp
        self._history: list[dict[str, Any]] = []

    async def chat(self, user_message: str) -> str:
        """Send one user message; run the tool loop until Claude finishes."""
        self._history.append({"role": "user", "content": user_message})

        for _ in range(MAX_TOOL_ROUNDS):
            response = await self._client.messages.create(
                model=self._settings.model,
                max_tokens=self._settings.max_tokens,
                system=SYSTEM_PROMPT,
                tools=self._mcp.tools,
                messages=self._history,
            )
            self._history.append(
                {"role": "assistant", "content": response.content}
            )

            if response.stop_reason != "tool_use":
                return _text_of(response.content)

            # Execute every tool call in the response
            tool_results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                logger.info("Tool call: %s(%s)", block.name, block.input)
                output = await self._mcp.call_tool(block.name, block.input)
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": output,
                    }
                )
            self._history.append({"role": "user", "content": tool_results})

        return "Stopped: too many consecutive tool calls."

    def reset(self) -> None:
        """Clear conversation history."""
        self._history.clear()


def _text_of(content: list[Any]) -> str:
    return "".join(b.text for b in content if getattr(b, "type", None) == "text")
