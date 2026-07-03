# 🤖 GitHub Deep Analyzer Agent

An AI-powered CLI agent that performs **comprehensive, multi-dimensional analysis** of any GitHub repository. It uses **Claude (Anthropic)** as the reasoning engine and calls the **GitHub REST API** through 12 built-in tools — iteratively exploring code structure, activity, quality, community health, and more — then produces a full scored Markdown report.

---

## 🎥 Architecture

```
        User
          │
          ▼
   CLI  (main.py)
          │  repo URL / owner/repo
          ▼
  Agent Loop (agent.py)
          │  multi-turn agentic loop
          ▼
  Claude claude-sonnet-4-5 (Anthropic API)
          │  tool_use ← decides which tools to call
          ▼
  GitHub Tools (tools.py)  ← 12 API tools
          │  REST calls with PAT
          ▼
   GitHub REST API
          │
          ▼
  GitHub Repository
          │
          ▼
  Markdown Report (terminal + optional .md file)
```

---

## 📦 Project Structure

```
github-analyzer-agent/
├── main.py           # CLI entry point — Rich terminal output, argument parsing
├── agent.py          # Agentic loop — sends messages to Claude, handles tool calls
├── tools.py          # 12 GitHub API tool implementations + Claude tool schemas
├── requirements.txt  # Python dependencies
├── .env              # Your API keys (git-ignored, never committed)
├── .env.example      # Template — only file you need to fill in
└── .gitignore        # Ignores .env, .venv, __pycache__, generated reports
```

---

## 📄 Step-by-Step Guide

### Prerequisites

Before you begin, make sure you have:

- **Python 3.11+** → [python.org/downloads](https://www.python.org/downloads/)
- **Git** → [git-scm.com](https://git-scm.com/)
- **Anthropic API Key** → [console.anthropic.com](https://console.anthropic.com) (create account → API Keys)
- **GitHub Personal Access Token (PAT)** → [github.com/settings/tokens](https://github.com/settings/tokens)
  - Click **Generate new token (classic)**
  - No special scopes needed for public repos
  - Gives you 5 000 API requests/hour (vs 60 without a token)

---

### Installation

**Step 1 — Clone the repository**

```bash
git clone https://github.com/YOUR_USERNAME/github-analyzer-agent.git
cd github-analyzer-agent
```

**Step 2 — Create a virtual environment**

```bash
python3 -m venv .venv
```

**Step 3 — Activate the virtual environment**

macOS / Linux:
```bash
source .venv/bin/activate
```

Windows:
```bash
.venv\Scripts\activate
```

**Step 4 — Install dependencies**

```bash
pip install -r requirements.txt
```

**Step 5 — Set up environment variables**

```bash
cp .env.example .env
```

Open `.env` and add your keys (see [🔑 Environment Template](#-environment-template) below).

---

### How to Run

```bash
# Basic analysis
python main.py https://github.com/langchain-ai/deepagents

# OR using owner/repo shorthand
python main.py facebook/react

# With a custom focus area
python main.py fastapi/fastapi --focus "security and testing"

# Save the full report to a Markdown file
python main.py openai/openai-python --output report.md

# If venv is not activated, use the venv python directly
.venv/bin/python main.py owner/repo
```

> **Tip:** Open any saved `.md` report in VS Code and press `Cmd+Shift+V` (macOS) or `Ctrl+Shift+V` (Windows/Linux) to view it rendered.

**All CLI options:**

| Flag | Default | Description |
|---|---|---|
| `repo` | _(required)_ | `owner/repo` or full GitHub URL |
| `--focus "..."` | none | Extra analysis focus (e.g. `"security"`, `"onboarding"`) |
| `--output file.md` | none | Save full Markdown report to a file |
| `--max-iter N` | `30` | Cap on agent tool-call iterations |

---

### How to Customize

**Change the AI model** — edit `agent.py`:
```python
self.model = "claude-opus-4-5"   # more powerful, slower
self.model = "claude-haiku-4-5"  # faster, cheaper
```

**Change max tool calls** — use the CLI flag:
```bash
python main.py owner/repo --max-iter 50
```

**Add a new GitHub API tool** — in `tools.py`:
1. Write the function (follows the same `_get()` pattern)
2. Add its schema to `TOOL_SCHEMAS`
3. Register it in `_TOOL_MAP`

The agent will automatically start using it.

**Change the analysis focus** — modify `SYSTEM_PROMPT` in `agent.py` to add or remove analysis dimensions.

---

## 🔑 Environment Template

The `.env.example` file (safe to commit) shows the required variables:

```env
ANTHROPIC_API_KEY=your_anthropic_api_key_here
GITHUB_PERSONAL_ACCESS_TOKEN=your_github_pat_here
```

Copy it to `.env` and replace the values with your real keys:

```bash
cp .env.example .env
```

The `.env` file is listed in `.gitignore` and will **never** be committed to version control.

---

## 🤖 System Prompt

The exact system prompt used for the GitHub Analyzer Agent (`SYSTEM_PROMPT` in `agent.py`):

```
You are a deep GitHub repository analyst with expert-level knowledge of software engineering,
open-source ecosystems, DevOps, and code quality.

Your mission: perform a comprehensive, multi-dimensional analysis of the given GitHub repository
using the available tools. Be thorough—don't stop after a few calls. Dig deep.

## Analysis Framework

Cover ALL of the following dimensions:

### 1. Repository Overview
- Purpose, description, maturity stage
- Activity level (active / maintained / stale / abandoned)
- Visibility, license, topics

### 2. Code & Architecture
- Language breakdown and primary stack
- Directory structure: key folders (src, tests, docs, .github, etc.)
- Configuration files: read package.json / requirements.txt / Cargo.toml / go.mod /
  Dockerfile / docker-compose.yml as applicable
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

Be analytical, precise, and honest. Do not pad with generic statements—base every claim
on data you collected.
```

---

## 🛠️ Tool Configuration

This project uses **Anthropic native tool use** (not MCP) — Claude decides which tools to call, and the agent loop executes them against the GitHub REST API.

### Available Tools (12 total)

| Tool | GitHub API Endpoint | Description |
|---|---|---|
| `get_repo_info` | `GET /repos/{owner}/{repo}` | Stars, forks, license, topics, dates |
| `get_repo_structure` | `GET /repos/{owner}/{repo}/contents/{path}` | File/directory tree at any path |
| `get_file_content` | `GET /repos/{owner}/{repo}/contents/{path}` | Read any text file |
| `get_recent_commits` | `GET /repos/{owner}/{repo}/commits` | Latest commits with author & message |
| `get_issues` | `GET /repos/{owner}/{repo}/issues` | Open/closed issues with labels |
| `get_pull_requests` | `GET /repos/{owner}/{repo}/pulls` | Open/closed PRs with draft status |
| `get_contributors` | `GET /repos/{owner}/{repo}/contributors` | Top contributors by commit count |
| `get_languages` | `GET /repos/{owner}/{repo}/languages` | Language breakdown by bytes |
| `get_releases` | `GET /repos/{owner}/{repo}/releases` | Release history with notes |
| `get_workflows` | `GET /repos/{owner}/{repo}/actions/workflows` | GitHub Actions CI/CD workflows |
| `get_commit_activity` | `GET /repos/{owner}/{repo}/stats/commit_activity` | Weekly commit stats (past year) |
| `search_code` | `GET /search/code` | Search for code patterns within the repo |

### How Tool Use Works

```
Claude receives system prompt + user message
        │
        ▼
Claude responds with tool_use blocks
        │
        ▼
agent.py executes each tool via tools.py
        │
        ▼
Results returned to Claude as tool_result
        │
        ▼
Loop repeats until Claude responds with end_turn
        │
        ▼
Final Markdown report extracted from response
```

### Required Packages for Tools

```
anthropic>=0.30.0    # Claude API client + tool use protocol
requests>=2.31.0     # GitHub REST API HTTP calls
truststore>=0.9.1    # Native OS keychain SSL (fixes corporate proxy SSL errors)
```

---

## 💻 Requirements

```
anthropic>=0.30.0
requests>=2.31.0
python-dotenv>=1.0.0
rich>=13.7.0
truststore>=0.9.1
```

Install all at once:

```bash
pip install -r requirements.txt
```

---

## 🐛 Troubleshooting

**SSL certificate error on macOS**
`truststore` automatically uses the macOS keychain (handles corporate proxy certificates). Ensure dependencies are fully installed.

**`python: command not found` (exit code 127)**
```bash
# Use python3 or the venv binary directly
.venv/bin/python main.py owner/repo
```

**`401 invalid x-api-key`**
Your Anthropic API key is invalid or expired. Generate a new one at [console.anthropic.com](https://console.anthropic.com). Make sure `.env` has `override=True` — already handled in `main.py`.

**GitHub `403` or rate limit error**
Without a PAT: 60 requests/hour. With a PAT: 5 000 requests/hour. Set `GITHUB_PERSONAL_ACCESS_TOKEN` in `.env`.

**`load_dotenv` not picking up new key**
The project uses `load_dotenv(override=True)` so `.env` always wins over any shell environment variables.
