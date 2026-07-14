"""Tests for config parsing and MCP integration with the bundled notes server."""

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from assistant.config import ServerConfig, load_server_configs
from assistant.mcp_manager import MCPManager

PROJECT_ROOT = Path(__file__).parent.parent


def test_load_server_configs(tmp_path):
    cfg = tmp_path / "mcp_config.json"
    cfg.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "notes": {"command": "python", "args": ["servers/notes_server.py"]}
                }
            }
        )
    )
    servers = load_server_configs(cfg)
    assert len(servers) == 1
    assert servers[0].name == "notes"
    assert servers[0].command == "python"


def test_missing_config_returns_empty(tmp_path):
    assert load_server_configs(tmp_path / "nope.json") == []


@pytest.mark.asyncio
async def test_notes_server_end_to_end(tmp_path):
    """Spawn the real notes server over stdio and exercise its tools."""
    server_path = PROJECT_ROOT / "servers" / "notes_server.py"
    cfg = ServerConfig(
        name="notes",
        command=sys.executable,
        args=[str(server_path)],
        env={"NOTES_FILE": str(tmp_path / "notes.json"), "PATH": os.environ["PATH"]},
    )

    async with MCPManager([cfg]) as mcp:
        tool_names = {t["name"] for t in mcp.tools}
        assert "notes__add_note" in tool_names
        assert "notes__list_notes" in tool_names

        out = await mcp.call_tool(
            "notes__add_note", {"title": "test", "content": "hello world"}
        )
        assert "saved" in out

        out = await mcp.call_tool("notes__search_notes", {"query": "hello"})
        assert "test" in out

        out = await mcp.call_tool("notes__delete_note", {"note_id": 1})
        assert "deleted" in out


@pytest.mark.asyncio
async def test_unknown_tool_returns_error():
    mcp = MCPManager([])
    out = await mcp.call_tool("nope__tool", {})
    assert "unknown tool" in out
