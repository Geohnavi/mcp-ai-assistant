"""CLI entry point. Run with: python -m assistant.main"""

import asyncio
import logging
import sys

from rich.console import Console
from rich.markdown import Markdown

from .agent import Agent
from .config import load_settings
from .mcp_manager import MCPManager

console = Console()


async def run() -> None:
    logging.basicConfig(level=logging.WARNING)
    try:
        settings = load_settings()
    except RuntimeError as exc:
        console.print(f"[red]{exc}[/red]")
        sys.exit(1)

    console.print("[bold]MCP AI Assistant[/bold] — connecting to servers...")
    async with MCPManager(settings.servers) as mcp:
        names = sorted({t["name"] for t in mcp.tools})
        console.print(
            f"[green]Connected.[/green] {len(names)} tools: {', '.join(names) or 'none'}"
        )
        console.print("Type a message. Commands: /reset, /tools, /quit\n")

        agent = Agent(settings, mcp)
        while True:
            try:
                user_input = console.input("[bold cyan]you>[/bold cyan] ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not user_input:
                continue
            if user_input in ("/quit", "/exit"):
                break
            if user_input == "/reset":
                agent.reset()
                console.print("[dim]History cleared.[/dim]")
                continue
            if user_input == "/tools":
                for t in mcp.tools:
                    console.print(f"  [yellow]{t['name']}[/yellow]: {t['description']}")
                continue

            with console.status("thinking..."):
                reply = await agent.chat(user_input)
            console.print(Markdown(reply))
            console.print()

    console.print("[dim]Goodbye.[/dim]")


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
