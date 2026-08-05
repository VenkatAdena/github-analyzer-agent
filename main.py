#!/usr/bin/env python3
"""
GitHub Deep Analyzer Agent
Usage:
  python main.py <owner/repo or GitHub URL> [--focus "custom analysis focus"] [--output report.md] [--clone]
"""

import argparse
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import truststore
truststore.inject_into_ssl()

import certifi
os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())

from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.rule import Rule
from rich.spinner import Spinner
from rich.text import Text
from rich import print as rprint

load_dotenv(override=True)

console = Console()


def validate_env() -> list[str]:
    missing = []
    if not os.getenv("ANTHROPIC_API_KEY"):
        missing.append("ANTHROPIC_API_KEY")
    if not os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN"):
        missing.append("GITHUB_PERSONAL_ACCESS_TOKEN (optional but recommended to avoid rate limits)")
    return missing


def print_banner():
    console.print()
    console.print(Panel.fit(
        "[bold blue]GitHub Deep Analyzer Agent[/bold blue]\n"
        "[dim]Powered by Claude · Iterative multi-tool analysis[/dim]",
        border_style="blue",
    ))
    console.print()


def tool_callback(name: str, inp: dict, out: dict) -> None:
    import json
    inp_preview = ", ".join(f"{k}={repr(v)}" for k, v in inp.items() if k not in ("owner", "repo"))
    label = f"[bold cyan]{name}[/bold cyan]"
    detail = f"[dim]{inp_preview}[/dim]" if inp_preview else ""
    console.print(f"  [dim]›[/dim] {label} {detail}")


def run(target: str, focus: str, output_path: str | None, max_iter: int, enable_clone: bool) -> None:
    from agent import GitHubDeepAgent, parse_repo, _tool_callback

    try:
        owner, repo = parse_repo(target)
    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        sys.exit(1)

    print_banner()
    console.print(f"[bold]Analyzing:[/bold] [green]{owner}/{repo}[/green]")
    if focus:
        console.print(f"[bold]Focus:[/bold] {focus}")
    console.print()
    console.print(Rule("[dim]Tool Calls[/dim]"))

    agent = GitHubDeepAgent(max_iterations=max_iter, on_tool_call=tool_callback)

    start = time.time()
    try:
        report = agent.analyze(owner, repo, focus=focus)
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user.[/yellow]")
        sys.exit(0)
    elapsed = time.time() - start

    console.print(Rule())
    console.print(
        f"\n[dim]Completed {agent.tool_call_count} tool calls in {elapsed:.1f}s[/dim]\n"
    )

    console.print(Rule("[bold]Analysis Report[/bold]"))
    console.print()
    console.print(Markdown(report))
    console.print()

    if output_path:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        header = (
            f"# GitHub Deep Analysis: {owner}/{repo}\n"
            f"_Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · "
            f"{agent.tool_call_count} tool calls · {elapsed:.1f}s_\n\n"
        )
        path.write_text(header + report, encoding="utf-8")
        console.print(f"[green]✓[/green] Report saved to [bold]{output_path}[/bold]")

    # Handle clone workflow if enabled
    if enable_clone:
        handle_clone_workflow(owner, repo)


def handle_clone_workflow(owner: str, repo: str) -> None:
    """
    Handle the clone workflow: prompt user and execute clone if confirmed.
    
    Args:
        owner: Repository owner
        repo: Repository name
    """
    from src.user_prompt import confirm_clone, get_target_directory
    from src.git_clone_service import clone_repository

    # Prompt user for confirmation
    if not confirm_clone():
        console.print("[dim]Clone cancelled by user.[/dim]")
        return

    # Get target directory
    try:
        target_dir = get_target_directory()
    except KeyboardInterrupt:
        console.print("\n[yellow]Clone cancelled by user.[/yellow]")
        return
    except Exception as e:
        console.print(f"[red]Error getting target directory:[/red] {e}")
        return

    # Execute clone
    console.print(f"\n[dim]Cloning {owner}/{repo} to {target_dir}...[/dim]")
    success, message = clone_repository(owner, repo, target_dir)

    if success:
        console.print(f"[green]✓[/green] {message}")
    else:
        console.print(f"[red]✗[/red] {message}")


def main():
    parser = argparse.ArgumentParser(
        description="Deep GitHub repository analyzer powered by Claude",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  python main.py facebook/react
  python main.py https://github.com/fastapi/fastapi --focus "security and dependency management"
  python main.py torvalds/linux --output linux_report.md
  python main.py owner/repo --clone
""",
    )
    parser.add_argument(
        "repo",
        help="GitHub repository as 'owner/repo' or full URL",
    )
    parser.add_argument(
        "--focus",
        default="",
        metavar="TEXT",
        help="Optional additional analysis focus (e.g. 'security', 'performance', 'onboarding')",
    )
    parser.add_argument(
        "--output",
        default="",
        metavar="FILE",
        help="Save the Markdown report to this file path",
    )
    parser.add_argument(
        "--max-iter",
        type=int,
        default=30,
        metavar="N",
        help="Maximum agent iterations (default: 30)",
    )
    parser.add_argument(
        "--clone",
        action="store_true",
        help="After analysis, prompt to clone the repository",
    )

    args = parser.parse_args()

    missing = validate_env()
    errors = [m for m in missing if "optional" not in m]
    warnings = [m for m in missing if "optional" in m]

    if errors:
        console.print(f"[red]Missing required environment variable(s): {', '.join(errors)}[/red]")
        console.print("Set them in your .env file.")
        sys.exit(1)

    for w in warnings:
        console.print(f"[yellow]Warning:[/yellow] {w}")

    run(
        target=args.repo,
        focus=args.focus,
        output_path=args.output or None,
        max_iter=args.max_iter,
        enable_clone=args.clone,
    )


if __name__ == "__main__":
    main()
