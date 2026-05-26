# IGOR

Intelligent Governance & Orchestration Robot — a Python CLI that acts as a Senior Technical Programme Manager. Built on the Claude API + remote MCP connectors (Atlassian, Slack, Zoom).

## Architecture

```
   you ──▶ igor.py (CLI)
              │
              ▼
         agent.py (loop)
              │
              ▼
   client.beta.messages.create(
       model="claude-opus-4-7",
       mcp_servers=[atlassian, slack, zoom],
       betas=["mcp-client-2025-11-20"],
       system=[{... cache_control: ephemeral}],
       thinking={type: "adaptive"},
   )
              │
              ▼
       Claude calls MCP servers directly
              │
              ▼
        final markdown report
```

- **Model:** `claude-opus-4-7` with adaptive thinking
- **Tools:** remote MCP servers — Claude calls them server-side via the `mcp_servers` parameter. No MCP client code in this app.
- **Caching:** system prompt is wrapped in a `cache_control: {type: "ephemeral"}` block, so repeated runs read from cache (~0.1× cost). Verify with `--verbose`.
- **Loop:** handles `tool_use`, `pause_turn`, `end_turn`, `refusal`, `max_tokens`.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# edit .env — at minimum ANTHROPIC_API_KEY and one MCP URL+token
```

For MCP servers you need a public URL that speaks the MCP protocol over HTTP and an auth token (typically OAuth bearer). Atlassian has a hosted MCP. For Slack and Zoom you may need to run a community MCP bridge behind a public URL, or use a proxy like Composio.

## Commands

```bash
python igor.py doctor                              # check config
python igor.py standup --project ENG               # generate standup (markdown)
python igor.py standup --project ENG --post-to '#eng-standup'
python igor.py blockers --project ENG              # list active blockers
python igor.py ask "what slipped this sprint?"     # free-form
python igor.py -v standup ...                      # show per-iteration usage + cache hits
```

## File layout

| File | Purpose |
|---|---|
| `igor.py` | CLI entry, subcommands |
| `agent.py` | Conversation loop, stop-reason handling, cache wiring |
| `mcp_config.py` | Builds `mcp_servers` list from env |
| `prompts.py` | Frozen IGOR system prompt |

## Verifying cache hits

Run any command twice with `-v`. First run shows `cache_write=N`, subsequent runs (within 5 min) show `cache_read=N` and lower input-token bills.

## Known limitations / hackathon notes

- Slack & Zoom MCP URLs may need a self-hosted bridge — first-party hosted MCPs aren't universal.
- Each MCP call is a network round trip; expect 5–15s for a multi-tool report.
- No dry-run mode yet — `--post-to` will actually post. Use a test channel.
- No retry/backoff on MCP failures; if a server is down the loop returns whatever Claude says.
