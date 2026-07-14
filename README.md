# MCP-Powered AI Assistant

A terminal AI assistant built on Claude that discovers and uses tools from any
[Model Context Protocol](https://modelcontextprotocol.io) (MCP) server. Add a
server to `mcp_config.json` and its tools become available to the assistant —
no code changes required.

## Architecture

```
┌──────────┐     ┌───────────────┐     ┌─────────────────────┐
│ CLI REPL │ ──> │  Agent loop   │ ──> │ Claude API          │
│ (main.py)│     │  (agent.py)   │ <── │ (tool_use blocks)   │
└──────────┘     └──────┬────────┘     └─────────────────────┘
                        │ tool calls
                 ┌──────▼────────┐  stdio   ┌──────────────┐
                 │  MCPManager   │ <──────> │ MCP servers  │
                 │(mcp_manager.py)│          │ (notes, ...) │
                 └───────────────┘          └──────────────┘
```

- **MCPManager** spawns each configured server as a subprocess, speaks MCP
  over stdio, and namespaces tools as `<server>__<tool>` to avoid collisions.
- **Agent** runs the Claude tool-use loop: model requests a tool → manager
  routes it to the owning server → result fed back → repeat until done.
- A working example server (`servers/notes_server.py`, a persistent notes
  store) ships in the repo so it works out of the box.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your ANTHROPIC_API_KEY
```

## Run

```bash
python -m assistant.main
```

```
you> save a note titled "groceries" reminding me to buy milk and eggs
Note 1 saved: 'groceries'
you> what notes do I have?
[1] groceries (2026-07-09 ...)
```

Commands: `/tools` list available tools, `/reset` clear history, `/quit` exit.

## Add more MCP servers

Edit `mcp_config.json`. Any stdio MCP server works, e.g. the official
filesystem server:

```json
{
  "mcpServers": {
    "notes": { "command": "python", "args": ["servers/notes_server.py"] },
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "/path/to/dir"]
    }
  }
}
```

## Tests

```bash
pytest
```

Includes an end-to-end test that spawns the real notes server over stdio and
exercises its tools through the manager (no API key needed).

## Project structure

```
assistant/
  main.py         # CLI REPL
  agent.py        # Claude tool-use loop
  mcp_manager.py  # MCP client: connect, list tools, route calls
  config.py       # .env + mcp_config.json loading
servers/
  notes_server.py # example FastMCP server (persistent notes)
tests/
  test_assistant.py
```
