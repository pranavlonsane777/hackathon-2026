"""MCP server configuration for IGOR.

The Claude API's `mcp_servers` parameter lets Claude call remote MCP servers
directly — we don't host an MCP client. Each entry needs a public URL and
an auth token. Tokens stay in env vars.
"""

import os
from typing import Any


def build_mcp_servers() -> list[dict[str, Any]]:
    """Build the mcp_servers list from env. Skips any server without a URL."""
    servers: list[dict[str, Any]] = []

    def add(name: str, url_env: str, token_env: str) -> None:
        url = os.environ.get(url_env, "").strip()
        if not url:
            return
        entry: dict[str, Any] = {"type": "url", "name": name, "url": url}
        token = os.environ.get(token_env, "").strip()
        if token:
            entry["authorization_token"] = token
        servers.append(entry)

    add("atlassian", "ATLASSIAN_MCP_URL", "ATLASSIAN_MCP_TOKEN")
    add("slack", "SLACK_MCP_URL", "SLACK_MCP_TOKEN")
    add("zoom", "ZOOM_MCP_URL", "ZOOM_MCP_TOKEN")

    return servers


def configured_server_names() -> list[str]:
    return [s["name"] for s in build_mcp_servers()]
