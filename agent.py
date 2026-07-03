import json
import os
from typing import Callable

import anthropic
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from tools import TOOL_SCHEMAS, execute_tool

console = Console()

SYSTEM_PROMPT = """You are a deep GitHub repository analyst with expert-level knowledge of software engineering, open-source ecosystems, DevOps, and code quality.

Your mission: perform a **comprehensive, multi-dimensional analysis** of the given GitHub repository using the available tools. Be thorough—don't stop after a few calls. Dig deep.

## Analysis Framework

Cover ALL of the following dimensions:

### 1. Repository Overview
- Purpose, description, maturity stage
- Activity level (active / maintained / stale / abandoned)
- Visibility, license, topics

### 2. Code & Architecture
- Language breakdown and primary stack
- Directory structure: key folders (src, tests, docs, .github, etc.)
- Configuration files: read package.json / requirements.txt / Cargo.toml / go.mod / Dockerfile / docker-compose.yml as applicable
- Coding patterns: monorepo vs single package, module structure

### 3. Quality Signals
- Presence and extent of tests (search for test files)
- CI/CD: GitHub Actions workflows
- Documentation quality (README depth, has wiki, has docs folder)
- Code search for common quality markers (linting configs, type hints, etc.)

### 4. Development Activity & Health
- Commit frequency (commit activity stats + recent commits)
- Contributor diversity and bus factor
- Release cadence and versioning strategy

### 5. Community & Collaboration
- Open vs closed issues, label usage, responsiveness
- PR workflow: open PRs, merge rate, draft PRs
- Discussions, wiki

### 6. Risk Assessment
- Single point of failure (bus factor = 1?)
- Stale issues / inactive development
- Missing license, missing tests, missing CI
- Fork of another project?
- Archived or disabled?

## Instructions
- Call tools iteratively. After getting the repo structure, read important files.
- Use search_code to find tests, CI configs, and key patterns.
- Explore subdirectories that look interesting.
- Gather data across ALL dimensions before writing the final report.

## Output Format
After gathering sufficient data, produce a thorough Markdown analysis report with:
- Executive summary (2–3 sentences)
- Sections for each dimension above
- A final "Verdict" section with a scored health scorecard (out of 10 per dimension) and overall score
- Actionable recommendations

Be analytical, precise, and honest. Do not pad with generic statements—base every claim on data you collected."""


class GitHubDeepAgent:
    def __init__(self, max_iterations: int = 30, on_tool_call: Callable = None):
        self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.model = "claude-sonnet-4-5"
        self.max_iterations = max_iterations
        self.on_tool_call = on_tool_call or (lambda name, inp, out: None)
        self.tool_call_count = 0

    def analyze(self, owner: str, repo: str, focus: str = "") -> str:
        user_msg = f"Perform a deep analysis of the GitHub repository: **{owner}/{repo}**"
        if focus:
            user_msg += f"\n\nAdditional focus areas: {focus}"

        messages = [{"role": "user", "content": user_msg}]

        for iteration in range(self.max_iterations):
            response = self.client.messages.create(
                model=self.model,
                max_tokens=8192,
                system=SYSTEM_PROMPT,
                tools=TOOL_SCHEMAS,
                messages=messages,
            )

            messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "end_turn":
                for block in response.content:
                    if hasattr(block, "text"):
                        return block.text
                return "Analysis complete — no text response generated."

            if response.stop_reason == "tool_use":
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        self.tool_call_count += 1
                        result = execute_tool(block.name, block.input)
                        self.on_tool_call(block.name, block.input, result)
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(result, ensure_ascii=False),
                        })
                messages.append({"role": "user", "content": tool_results})
                continue

            break

        return f"Reached maximum iterations ({self.max_iterations}). Partial analysis may have been generated."


def parse_repo(target: str) -> tuple[str, str]:
    """Parse 'owner/repo' or a full GitHub URL into (owner, repo)."""
    target = target.strip().rstrip("/")
    if "github.com" in target:
        parts = target.split("github.com/")[-1].split("/")
        if len(parts) >= 2:
            return parts[0], parts[1]
    elif "/" in target:
        parts = target.split("/")
        return parts[0], parts[1]
    raise ValueError(
        f"Cannot parse '{target}'. Use 'owner/repo' or a full GitHub URL like https://github.com/owner/repo"
    )


def _tool_callback(name: str, inp: dict, out: dict) -> None:
    inp_preview = json.dumps(inp, ensure_ascii=False)
    if len(inp_preview) > 80:
        inp_preview = inp_preview[:77] + "..."
    console.print(f"  [dim cyan]→[/] [bold]{name}[/]([dim]{inp_preview}[/dim])")
