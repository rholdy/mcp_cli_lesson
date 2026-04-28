from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

import tiktoken


ROOT = Path(__file__).resolve().parents[1]
CLI_SCRIPT = ROOT / "cli" / "repo_stats.py"
SERVER_PATH = ROOT / "mcp" / "server.py"
REPOS = [
    ("pallets/click", "https://github.com/pallets/click"),
    ("vercel/next.js", "https://github.com/vercel/next.js"),
    ("torvalds/linux", "https://github.com/torvalds/linux"),
]


TOOLS_LIST = {
    "tools": [
        {
            "name": "get_recent_commits",
            "description": (
                "Return recent commits for a public GitHub repository. Each result "
                "includes short sha, author name, author date, and first-line commit message."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "repo_url": {"type": "string"},
                    "count": {"type": "integer", "default": 5},
                },
                "required": ["repo_url"],
            },
        },
        {
            "name": "get_most_changed_files",
            "description": (
                "Return files with the highest GitHub compare API line-change counts "
                "in a recent time window."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "repo_url": {"type": "string"},
                    "days": {"type": "integer", "default": 30},
                    "count": {"type": "integer", "default": 3},
                },
                "required": ["repo_url"],
            },
        },
    ]
}


def load_mcp_server():
    spec = importlib.util.spec_from_file_location("repo_stats_mcp_server", SERVER_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def load_github_stats():
    spec = importlib.util.spec_from_file_location(
        "repo_stats_github_stats", ROOT / "cli" / "github_stats.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def count_tokens(text: str) -> int:
    encoding = tiktoken.get_encoding("cl100k_base")
    return len(encoding.encode(text))


def run_cli(repo_url: str) -> tuple[str, float, int]:
    command = [sys.executable, str(CLI_SCRIPT), repo_url]
    start = time.perf_counter()
    result = subprocess.run(command, text=True, capture_output=True, check=True)
    wall_time = time.perf_counter() - start
    token_text = " ".join(command) + "\n" + result.stdout
    return result.stdout, wall_time, count_tokens(token_text)


def run_mcp(server, repo_url: str) -> tuple[dict[str, object], float, int]:
    start = time.perf_counter()
    commits = server.get_recent_commits(repo_url, 5)
    files = server.get_most_changed_files(repo_url, 30, 3)
    wall_time = time.perf_counter() - start

    requests = [
        {
            "type": "tool_use",
            "name": "get_recent_commits",
            "input": {"repo_url": repo_url, "count": 5},
        },
        {
            "type": "tool_use",
            "name": "get_most_changed_files",
            "input": {"repo_url": repo_url, "days": 30, "count": 3},
        },
    ]
    results = [
        {"type": "tool_result", "name": "get_recent_commits", "content": commits},
        {"type": "tool_result", "name": "get_most_changed_files", "content": files},
    ]
    token_text = json.dumps(TOOLS_LIST) + json.dumps(requests) + json.dumps(results)
    return {"commits": commits, "files": files}, wall_time, count_tokens(token_text)


def markdown_table(rows: list[dict[str, object]]) -> str:
    lines = [
        "| repo | cli_tokens | mcp_tokens | mcp/cli ratio | cli_wall_time | mcp_wall_time |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['repo']} | {row['cli_tokens']} | {row['mcp_tokens']} | "
            f"{row['ratio']:.2f} | {row['cli_wall_time']:.2f}s | {row['mcp_wall_time']:.2f}s |"
        )
    return "\n".join(lines)


def main() -> int:
    server = load_mcp_server()
    github_stats = load_github_stats()
    rows = []
    for name, url in REPOS:
        cli_stdout, cli_wall_time, cli_tokens = run_cli(url)
        mcp_result, mcp_wall_time, mcp_tokens = run_mcp(server, url)
        mcp_stdout = github_stats.format_stats(
            mcp_result["commits"], mcp_result["files"]
        )
        if cli_stdout != mcp_stdout:
            raise RuntimeError(f"CLI and MCP logical output differed for {name}")
        rows.append(
            {
                "repo": name,
                "cli_tokens": cli_tokens,
                "mcp_tokens": mcp_tokens,
                "ratio": mcp_tokens / cli_tokens,
                "cli_wall_time": cli_wall_time,
                "mcp_wall_time": mcp_wall_time,
            }
        )

    print(markdown_table(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
