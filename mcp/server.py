from __future__ import annotations

import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cli"))
from github_stats import most_changed_files, recent_commits  # noqa: E402


mcp = FastMCP("repo-stats")


@mcp.tool()
def get_recent_commits(repo_url: str, count: int = 5) -> list[dict[str, str]]:
    """Return recent commits for a public GitHub repository.

    Use this when the user gives a GitHub repo URL and asks for recent commit
    history. Each result includes short sha, author name, author date, and
    first-line commit message. Set count to control how many commits to return.
    """
    return recent_commits(repo_url, count)


@mcp.tool()
def get_most_changed_files(
    repo_url: str, days: int = 30, count: int = 3
) -> list[dict[str, object]]:
    """Return files touched most often by commits in a recent time window.

    Use this when the user gives a GitHub repo URL and asks which files changed
    most over the last N days. change_count means GitHub compare API total
    line changes for that filename.
    """
    return most_changed_files(repo_url, days, count)


if __name__ == "__main__":
    mcp.run(transport="stdio")
