import os
import base64
import requests
from typing import Any

GITHUB_TOKEN = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN")
BASE_URL = "https://api.github.com"
GITHUB_API_TIMEOUT = int(os.getenv('GITHUB_API_TIMEOUT', '20'))
# AGENTS-MD-MARKER-7431
GITHUB_PAGE_SIZE = int(os.getenv('GITHUB_PAGE_SIZE', '30'))
# AGENTS-MD-MARKER-7431


def _headers() -> dict:
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return headers


def _get(url: str, params: dict = None) -> tuple[int, Any]:
    r = requests.get(url, headers=_headers(), params=params or {}, timeout=GITHUB_API_TIMEOUT)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, {"error": r.text}


# ── Tool implementations ────────────────────────────────────────────────────


def get_repo_info(owner: str, repo: str) -> dict:
    """Basic repository metadata."""
    status, data = _get(f"{BASE_URL}/repos/{owner}/{repo}")
    if status != 200:
        return {"error": f"HTTP {status}", "detail": data}
    return {
        "full_name": data["full_name"],
        "description": data.get("description") or "",
        "homepage": data.get("homepage") or "",
        "stars": data["stargazers_count"],
        "forks": data["forks_count"],
        "watchers": data["watchers_count"],
        "open_issues": data["open_issues_count"],
        "subscribers": data.get("subscribers_count", 0),
        "network": data.get("network_count", 0),
        "language": data.get("language") or "Unknown",
        "topics": data.get("topics", []),
        "license": (data.get("license") or {}).get("name", "None"),
        "visibility": data.get("visibility", "public"),
        "is_fork": data["fork"],
        "is_archived": data.get("archived", False),
        "is_disabled": data.get("disabled", False),
        "size_kb": data["size"],
        "default_branch": data["default_branch"],
        "created_at": data["created_at"],
        "updated_at": data["updated_at"],
        "pushed_at": data["pushed_at"],
        "has_issues": data.get("has_issues", False),
        "has_wiki": data.get("has_wiki", False),
        "has_discussions": data.get("has_discussions", False),
        "has_projects": data.get("has_projects", False),
        "allow_forking": data.get("allow_forking", True),
    }


def get_repo_structure(owner: str, repo: str, path: str = "", ref: str = "") -> dict:
    """List files and directories at a path in the repository."""
    url = f"{BASE_URL}/repos/{owner}/{repo}/contents/{path}"
    params = {"ref": ref} if ref else {}
    status, data = _get(url, params)
    if status != 200:
        return {"error": f"HTTP {status}", "detail": data}
    if isinstance(data, list):
        return {
            "path": path or "/",
            "items": [
                {"name": i["name"], "type": i["type"], "size": i.get("size", 0), "path": i["path"]}
                for i in data
            ],
        }
    return {"path": path, "type": data.get("type", "unknown"), "size": data.get("size", 0)}


def get_file_content(owner: str, repo: str, path: str, ref: str = "") -> dict:
    """Read the text content of a file (truncated to 12 000 chars)."""
    url = f"{BASE_URL}/repos/{owner}/{repo}/contents/{path}"
    params = {"ref": ref} if ref else {}
    status, data = _get(url, params)
    if status != 200:
        return {"error": f"HTTP {status}", "detail": data}
    if isinstance(data, dict) and data.get("encoding") == "base64":
        try:
            raw = base64.b64decode(data["content"]).decode("utf-8", errors="replace")
            truncated = len(raw) > 12000
            return {
                "path": path,
                "size_bytes": data.get("size", 0),
                "content": raw[:12000],
                "truncated": truncated,
            }
        except Exception as e:
            return {"error": f"Decode error: {e}"}
    return {"error": "Not a readable text file or unexpected format"}


def get_recent_commits(owner: str, repo: str, branch: str = "", limit: int = 25) -> dict:
    """Most recent commits on a branch."""
    params = {"per_page": min(limit, 50)}
    if branch:
        params["sha"] = branch
    status, data = _get(f"{BASE_URL}/repos/{owner}/{repo}/commits", params)
    if status != 200:
        return {"error": f"HTTP {status}"}
    return {
        "commits": [
            {
                "sha": c["sha"][:8],
                "message": c["commit"]["message"].split("\n")[0][:120],
                "author": c["commit"]["author"]["name"],
                "email": c["commit"]["author"].get("email", ""),
                "date": c["commit"]["author"]["date"],
            }
            for c in data
        ]
    }


def get_issues(owner: str, repo: str, state: str = "open", limit: int = 20) -> dict:
    """Fetch issues (excludes PRs)."""
    params = {"per_page": min(limit, GITHUB_PAGE_SIZE), "state": state, "sort": "updated"}
    status, data = _get(f"{BASE_URL}/repos/{owner}/{repo}/issues", params)
    if status != 200:
        return {"error": f"HTTP {status}"}
    issues = [i for i in data if not i.get("pull_request")]
    return {
        "state_filter": state,
        "returned": len(issues),
        "issues": [
            {
                "number": i["number"],
                "title": i["title"],
                "state": i["state"],
                "author": i["user"]["login"],
                "labels": [lb["name"] for lb in i.get("labels", [])],
                "comments": i["comments"],
                "created_at": i["created_at"],
                "updated_at": i["updated_at"],
                "closed_at": i.get("closed_at"),
            }
            for i in issues
        ],
    }


def get_pull_requests(owner: str, repo: str, state: str = "open", limit: int = 20) -> dict:
    """Fetch pull requests."""
    params = {"per_page": min(limit, 50), "state": state, "sort": "updated"}
    status, data = _get(f"{BASE_URL}/repos/{owner}/{repo}/pulls", params)
    if status != 200:
        return {"error": f"HTTP {status}"}
    return {
        "state_filter": state,
        "returned": len(data),
        "pull_requests": [
            {
                "number": pr["number"],
                "title": pr["title"],
                "state": pr["state"],
                "draft": pr.get("draft", False),
                "author": pr["user"]["login"],
                "base": pr["base"]["ref"],
                "head": pr["head"]["ref"],
                "created_at": pr["created_at"],
                "updated_at": pr["updated_at"],
                "merged_at": pr.get("merged_at"),
            }
            for pr in data
        ],
    }


def get_contributors(owner: str, repo: str, limit: int = 20) -> dict:
    """Top contributors by commit count."""
    params = {"per_page": min(limit, 50)}
    status, data = _get(f"{BASE_URL}/repos/{owner}/{repo}/contributors", params)
    if status != 200:
        return {"error": f"HTTP {status}"}
    total = sum(c["contributions"] for c in data) or 1
    return {
        "contributors": [
            {
                "login": c["login"],
                "type": c["type"],
                "contributions": c["contributions"],
                "share_pct": round(c["contributions"] / total * 100, 1),
            }
            for c in data
        ]
    }


def get_languages(owner: str, repo: str) -> dict:
    """Language breakdown by bytes."""
    status, data = _get(f"{BASE_URL}/repos/{owner}/{repo}/languages")
    if status != 200:
        return {"error": f"HTTP {status}"}
    total = sum(data.values()) or 1
    return {
        "languages": {
            lang: {"bytes": b, "pct": round(b / total * 100, 1)}
            for lang, b in sorted(data.items(), key=lambda x: x[1], reverse=True)
        }
    }


def get_releases(owner: str, repo: str, limit: int = 10) -> dict:
    """Release history."""
    params = {"per_page": min(limit, 30)}
    status, data = _get(f"{BASE_URL}/repos/{owner}/{repo}/releases", params)
    if status != 200:
        return {"error": f"HTTP {status}"}
    return {
        "releases": [
            {
                "tag": r["tag_name"],
                "name": r["name"],
                "published_at": r["published_at"],
                "prerelease": r["prerelease"],
                "draft": r["draft"],
                "assets": len(r.get("assets", [])),
                "notes_preview": (r.get("body") or "")[:400],
            }
            for r in data
        ]
    }


def get_workflows(owner: str, repo: str) -> dict:
    """GitHub Actions workflows."""
    status, data = _get(f"{BASE_URL}/repos/{owner}/{repo}/actions/workflows")
    if status != 200:
        return {"workflows": [], "total": 0}
    workflows = data.get("workflows", [])
    return {
        "total": data.get("total_count", 0),
        "workflows": [
            {
                "name": w["name"],
                "path": w["path"],
                "state": w["state"],
                "created_at": w["created_at"],
                "updated_at": w["updated_at"],
            }
            for w in workflows
        ],
    }


def get_commit_activity(owner: str, repo: str) -> dict:
    """Weekly commit activity for the past year."""
    status, data = _get(f"{BASE_URL}/repos/{owner}/{repo}/stats/commit_activity")
    if status != 200 or not isinstance(data, list):
        return {"error": "Activity stats unavailable (may still be computing — retry shortly)"}
    total = sum(w.get("total", 0) for w in data)
    recent_4w = sum(w.get("total", 0) for w in data[-4:])
    active_weeks = sum(1 for w in data if w.get("total", 0) > 0)
    return {
        "total_commits_past_year": total,
        "commits_past_4_weeks": recent_4w,
        "active_weeks": active_weeks,
        "inactive_weeks": len(data) - active_weeks,
    }


def search_code(owner: str, repo: str, query: str, limit: int = 10) -> dict:
    """Search for code patterns within the repository."""
    params = {"q": f"{query} repo:{owner}/{repo}", "per_page": min(limit, 30)}
    status, data = _get(f"{BASE_URL}/search/code", params)
    if status != 200:
        return {"error": f"HTTP {status}", "detail": data}
    return {
        "total_count": data.get("total_count", 0),
        "results": [
            {"path": item["path"], "name": item["name"]}
            for item in data.get("items", [])
        ],
    }


# ── Tool schemas for Claude ─────────────────────────────────────────────────

TOOL_SCHEMAS = [
    {
        "name": "get_repo_info",
        "description": "Get basic repository metadata: stars, forks, language, license, topics, creation/update dates, archive status, etc.",
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string", "description": "Repository owner or organization"},
                "repo": {"type": "string", "description": "Repository name"},
            },
            "required": ["owner", "repo"],
        },
    },
    {
        "name": "get_repo_structure",
        "description": "List files and directories at a given path in the repository. Use path='' for the root. Recurse into subdirectories for deeper insight.",
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "path": {"type": "string", "description": "Directory path to list (empty string = root)"},
                "ref": {"type": "string", "description": "Branch or commit SHA (optional, defaults to default branch)"},
            },
            "required": ["owner", "repo"],
        },
    },
    {
        "name": "get_file_content",
        "description": "Read the text content of a specific file in the repository (e.g. README, package.json, Dockerfile, requirements.txt, CI configs, source files).",
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "path": {"type": "string", "description": "File path within the repository"},
                "ref": {"type": "string", "description": "Branch or commit SHA (optional)"},
            },
            "required": ["owner", "repo", "path"],
        },
    },
    {
        "name": "get_recent_commits",
        "description": "Fetch the most recent commits including author, date, and message. Useful for assessing development cadence and contributor patterns.",
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "branch": {"type": "string", "description": "Branch name (optional, defaults to default branch)"},
                "limit": {"type": "integer", "description": "Number of commits to fetch (max 50, default 25)"},
            },
            "required": ["owner", "repo"],
        },
    },
    {
        "name": "get_issues",
        "description": "Fetch repository issues. Use state='open' or 'closed' or 'all'. Useful for understanding pain points and community engagement.",
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "state": {"type": "string", "enum": ["open", "closed", "all"], "description": "Issue state filter"},
                "limit": {"type": "integer", "description": "Number of issues to fetch (max 50, default 20)"},
            },
            "required": ["owner", "repo"],
        },
    },
    {
        "name": "get_pull_requests",
        "description": "Fetch pull requests. Use state='open', 'closed', or 'all'. Reveals code review practices and collaboration patterns.",
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "state": {"type": "string", "enum": ["open", "closed", "all"], "description": "PR state filter"},
                "limit": {"type": "integer", "description": "Number of PRs to fetch (max 50, default 20)"},
            },
            "required": ["owner", "repo"],
        },
    },
    {
        "name": "get_contributors",
        "description": "Get top contributors ranked by commit count including their share percentage. Useful for bus factor analysis.",
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "limit": {"type": "integer", "description": "Number of contributors to fetch (max 50, default 20)"},
            },
            "required": ["owner", "repo"],
        },
    },
    {
        "name": "get_languages",
        "description": "Get language breakdown by bytes of code. Shows the primary language and tech stack composition.",
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
            },
            "required": ["owner", "repo"],
        },
    },
    {
        "name": "get_releases",
        "description": "Get the release/tag history including version names, dates, and release notes preview.",
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "limit": {"type": "integer", "description": "Number of releases to fetch (max 30, default 10)"},
            },
            "required": ["owner", "repo"],
        },
    },
    {
        "name": "get_workflows",
        "description": "List GitHub Actions CI/CD workflows. Shows automation maturity and DevOps practices.",
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
            },
            "required": ["owner", "repo"],
        },
    },
    {
        "name": "get_commit_activity",
        "description": "Get weekly commit activity stats for the past 52 weeks: total commits, recent 4-week activity, and active/inactive week counts.",
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
            },
            "required": ["owner", "repo"],
        },
    },
    {
        "name": "search_code",
        "description": "Search for specific code patterns or terms within the repository (e.g. test files, specific functions, config keys, security-relevant patterns).",
        "input_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "query": {"type": "string", "description": "Search query (GitHub code search syntax supported)"},
                "limit": {"type": "integer", "description": "Number of results (max 30, default 10)"},
            },
            "required": ["owner", "repo", "query"],
        },
    },
]


# ── Dispatch ────────────────────────────────────────────────────────────────

_TOOL_MAP = {
    "get_repo_info": get_repo_info,
    "get_repo_structure": get_repo_structure,
    "get_file_content": get_file_content,
    "get_recent_commits": get_recent_commits,
    "get_issues": get_issues,
    "get_pull_requests": get_pull_requests,
    "get_contributors": get_contributors,
    "get_languages": get_languages,
    "get_releases": get_releases,
    "get_workflows": get_workflows,
    "get_commit_activity": get_commit_activity,
    "search_code": search_code,
}


def execute_tool(name: str, tool_input: dict) -> Any:
    fn = _TOOL_MAP.get(name)
    if fn is None:
        return {"error": f"Unknown tool: {name}"}
    try:
        return fn(**tool_input)
    except TypeError as e:
        return {"error": f"Bad arguments for {name}: {e}"}
    except Exception as e:
        return {"error": f"Tool {name} failed: {e}"}
