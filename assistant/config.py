"""Configuration loading for the assistant."""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

DEFAULT_MODEL = "claude-sonnet-4-5"
DEFAULT_MAX_TOKENS = 4096


@dataclass
class ServerConfig:
    """One MCP server entry from mcp_config.json."""

    name: str
    command: str
    args: list[str] = field(default_factory=list)
    env: dict[str, str] | None = None


@dataclass
class Settings:
    """Runtime settings for the assistant."""

    api_key: str
    model: str = DEFAULT_MODEL
    max_tokens: int = DEFAULT_MAX_TOKENS
    servers: list[ServerConfig] = field(default_factory=list)


def load_server_configs(path: str | Path = "mcp_config.json") -> list[ServerConfig]:
    """Parse mcp_config.json into ServerConfig objects."""
    config_path = Path(path)
    if not config_path.exists():
        return []
    raw = json.loads(config_path.read_text())
    servers = []
    for name, entry in raw.get("mcpServers", {}).items():
        servers.append(
            ServerConfig(
                name=name,
                command=entry["command"],
                args=entry.get("args", []),
                env=entry.get("env"),
            )
        )
    return servers


def load_settings(config_path: str | Path = "mcp_config.json") -> Settings:
    """Build Settings from environment + config file."""
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key."
        )
    return Settings(
        api_key=api_key,
        model=os.environ.get("ANTHROPIC_MODEL", DEFAULT_MODEL),
        servers=load_server_configs(config_path),
    )
