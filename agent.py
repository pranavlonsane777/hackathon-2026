"""IGOR agent loop.

Uses the Claude API's `mcp_servers` parameter — Claude calls remote MCP servers
itself. We just run the conversation loop until the model stops calling tools.
"""

from __future__ import annotations

import anthropic
from rich.console import Console
from rich.markdown import Markdown

from mcp_config import build_mcp_servers
from prompts import IGOR_SYSTEM

MODEL = "claude-opus-4-7"
MAX_TOKENS = 16000
MAX_ITERATIONS = 12
MCP_BETA = "mcp-client-2025-11-20"

console = Console()


def run(user_prompt: str, *, verbose: bool = False) -> str:
    """Run IGOR on a single user prompt. Returns the final text response."""
    client = anthropic.Anthropic()
    mcp_servers = build_mcp_servers()

    if not mcp_servers:
        console.print(
            "[yellow]Warning: no MCP servers configured. IGOR has no tools — "
            "it can only respond from its prompt.[/yellow]"
        )

    # System prompt as a list with cache_control — frozen across runs, so the
    # ~1KB prompt + tool definitions get cached. Verify via usage.cache_read_input_tokens.
    system = [
        {
            "type": "text",
            "text": IGOR_SYSTEM,
            "cache_control": {"type": "ephemeral"},
        }
    ]

    messages: list[dict] = [{"role": "user", "content": user_prompt}]

    for iteration in range(MAX_ITERATIONS):
        kwargs: dict = {
            "model": MODEL,
            "max_tokens": MAX_TOKENS,
            "system": system,
            "messages": messages,
            "thinking": {"type": "adaptive"},
        }
        if mcp_servers:
            kwargs["mcp_servers"] = mcp_servers
            kwargs["betas"] = [MCP_BETA]
            response = client.beta.messages.create(**kwargs)
        else:
            response = client.messages.create(**kwargs)

        if verbose:
            u = response.usage
            console.print(
                f"[dim]iter {iteration}: stop={response.stop_reason} "
                f"in={u.input_tokens} out={u.output_tokens} "
                f"cache_read={getattr(u, 'cache_read_input_tokens', 0)} "
                f"cache_write={getattr(u, 'cache_creation_input_tokens', 0)}[/dim]"
            )

        # Append the assistant turn verbatim — preserves tool_use, mcp_tool_use,
        # and thinking blocks the API needs to continue the conversation.
        messages.append({"role": "assistant", "content": response.content})

        stop = response.stop_reason

        if stop == "end_turn":
            return _extract_text(response.content)

        if stop == "pause_turn":
            # Server-side tool hit iteration limit; re-send to continue.
            continue

        if stop == "tool_use":
            # MCP tool calls execute server-side — Claude already has the result
            # in the next assistant turn. Local tool_use (if we added any) would
            # need user-side execution + tool_result messages here. We have none.
            continue

        if stop == "refusal":
            details = getattr(response, "stop_details", None)
            reason = getattr(details, "explanation", "no explanation")
            return f"[IGOR refused] {reason}"

        if stop == "max_tokens":
            return _extract_text(response.content) + "\n\n[truncated: hit max_tokens]"

        return _extract_text(response.content) + f"\n\n[unexpected stop_reason: {stop}]"

    return "[IGOR loop hit MAX_ITERATIONS without finishing]"


def _extract_text(content) -> str:
    parts = []
    for block in content:
        if getattr(block, "type", None) == "text":
            parts.append(block.text)
    return "\n".join(parts).strip()


def print_response(text: str) -> None:
    console.print(Markdown(text))
