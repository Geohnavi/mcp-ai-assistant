"""Example MCP server: a simple persistent notes store.

Runs over stdio. Registered in mcp_config.json; the assistant spawns it
automatically. Notes are stored in notes.json next to this file.
"""

import json
import os
import time
from pathlib import Path

from mcp.server.fastmcp import FastMCP

# Override with NOTES_FILE env var (used by tests)
NOTES_FILE = Path(os.environ.get("NOTES_FILE", Path(__file__).parent / "notes.json"))

mcp = FastMCP("notes")


def _load() -> list[dict]:
    if NOTES_FILE.exists():
        return json.loads(NOTES_FILE.read_text())
    return []


def _save(notes: list[dict]) -> None:
    NOTES_FILE.write_text(json.dumps(notes, indent=2))


@mcp.tool()
def add_note(title: str, content: str) -> str:
    """Save a new note with a title and content."""
    notes = _load()
    note_id = max((n["id"] for n in notes), default=0) + 1
    notes.append(
        {
            "id": note_id,
            "title": title,
            "content": content,
            "created": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
    )
    _save(notes)
    return f"Note {note_id} saved: {title!r}"


@mcp.tool()
def list_notes() -> str:
    """List all saved notes (id, title, created date)."""
    notes = _load()
    if not notes:
        return "No notes saved."
    return "\n".join(f"[{n['id']}] {n['title']} ({n['created']})" for n in notes)


@mcp.tool()
def read_note(note_id: int) -> str:
    """Read the full content of a note by its id."""
    for n in _load():
        if n["id"] == note_id:
            return f"# {n['title']}\n{n['content']}"
    return f"No note with id {note_id}."


@mcp.tool()
def search_notes(query: str) -> str:
    """Search notes by keyword in title or content."""
    query = query.lower()
    hits = [
        n
        for n in _load()
        if query in n["title"].lower() or query in n["content"].lower()
    ]
    if not hits:
        return f"No notes matching {query!r}."
    return "\n".join(f"[{n['id']}] {n['title']}" for n in hits)


@mcp.tool()
def delete_note(note_id: int) -> str:
    """Delete a note by its id."""
    notes = _load()
    remaining = [n for n in notes if n["id"] != note_id]
    if len(remaining) == len(notes):
        return f"No note with id {note_id}."
    _save(remaining)
    return f"Note {note_id} deleted."


if __name__ == "__main__":
    mcp.run()  # stdio transport by default
