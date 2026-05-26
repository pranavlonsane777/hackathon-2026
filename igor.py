"""IGOR — Intelligent Governance & Orchestration Robot.

CLI entry point. Subcommands:
  standup [--project ENG] [--post-to #channel]   Generate today's standup.
  blockers [--project ENG]                       Find active blockers.
  ask "<prompt>"                                 Free-form question.
"""

from __future__ import annotations

import argparse
import os
import sys

from dotenv import load_dotenv
from rich.console import Console

from agent import print_response, run
from mcp_config import configured_server_names

console = Console()


def cmd_standup(args: argparse.Namespace) -> int:
    project = args.project or os.environ.get("IGOR_JIRA_PROJECT", "")
    channel = args.post_to or os.environ.get("IGOR_DEFAULT_CHANNEL", "")

    prompt = (
        f"Generate today's standup report for Jira project '{project}'.\n\n"
        "Steps:\n"
        "1. Fetch tickets updated in the last 24h.\n"
        "2. Fetch active blockers (status=Blocked or label=blocker).\n"
        "3. Group by assignee. Per person: what they shipped, what's in flight, what's blocking them.\n"
        "4. Surface [CRITICAL]/[HIGH] risks at the top.\n"
    )
    if channel:
        prompt += f"\nAfter you have the report, post it to Slack channel {channel}.\n"
    else:
        prompt += "\nReturn the report as markdown — do not post to Slack.\n"

    text = run(prompt, verbose=args.verbose)
    print_response(text)
    return 0


def cmd_blockers(args: argparse.Namespace) -> int:
    project = args.project or os.environ.get("IGOR_JIRA_PROJECT", "")
    prompt = (
        f"Find all active blockers in Jira project '{project}'.\n"
        "For each: ticket key, summary, owner, days blocked, recommended action.\n"
        "Format as a [CRITICAL]/[HIGH]/[MEDIUM] severity list."
    )
    text = run(prompt, verbose=args.verbose)
    print_response(text)
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    text = run(args.prompt, verbose=args.verbose)
    print_response(text)
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    """Print which MCP servers are configured + API key status."""
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    console.print(f"ANTHROPIC_API_KEY: {'set' if api_key else '[red]MISSING[/red]'}")
    servers = configured_server_names()
    if servers:
        console.print(f"MCP servers configured: {', '.join(servers)}")
    else:
        console.print("[yellow]No MCP servers configured. Edit .env.[/yellow]")
    return 0


def main() -> int:
    load_dotenv()

    p = argparse.ArgumentParser(prog="igor", description="IGOR — programme manager bot")
    p.add_argument("-v", "--verbose", action="store_true", help="Show token usage per iteration")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("standup", help="Generate today's standup")
    sp.add_argument("--project", help="Jira project key (default: $IGOR_JIRA_PROJECT)")
    sp.add_argument("--post-to", help="Slack channel to post to (default: $IGOR_DEFAULT_CHANNEL)")
    sp.set_defaults(func=cmd_standup)

    bp = sub.add_parser("blockers", help="List active blockers")
    bp.add_argument("--project", help="Jira project key (default: $IGOR_JIRA_PROJECT)")
    bp.set_defaults(func=cmd_blockers)

    ap = sub.add_parser("ask", help="Free-form prompt")
    ap.add_argument("prompt", help="The question for IGOR")
    ap.set_defaults(func=cmd_ask)

    dp = sub.add_parser("doctor", help="Check configuration")
    dp.set_defaults(func=cmd_doctor)

    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
