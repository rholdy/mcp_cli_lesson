from __future__ import annotations

import os
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

import requests


API_ROOT = "https://api.github.com"


def parse_repo_url(repo_url: str) -> tuple[str, str]:
    parsed = urlparse(repo_url)
    path = parsed.path.strip("/")
    match = re.match(r"([^/]+)/([^/]+?)(?:\.git)?$", path)
    if not match:
        raise ValueError(f"Expected GitHub repo URL, got: {repo_url}")
    return match.group(1), match.group(2)


def github_get(path: str, params: dict[str, object] | None = None) -> object:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "mcp-cli-lesson",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token := os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"

    response = requests.get(f"{API_ROOT}{path}", headers=headers, params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def recent_commits(repo_url: str, count: int = 5) -> list[dict[str, str]]:
    owner, repo = parse_repo_url(repo_url)
    commits = github_get(f"/repos/{owner}/{repo}/commits", {"per_page": count})
    return [
        {
            "sha": item["sha"][:7],
            "author": item["commit"]["author"]["name"],
            "date": item["commit"]["author"]["date"],
            "message": item["commit"]["message"].splitlines()[0],
        }
        for item in commits
    ]


def cutoff_commit(repo_url: str, days: int) -> str:
    owner, repo = parse_repo_url(repo_url)
    until = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    commits = github_get(f"/repos/{owner}/{repo}/commits", {"until": until, "per_page": 1})
    if not commits:
        commits = github_get(f"/repos/{owner}/{repo}/commits", {"per_page": 1})
    return commits[0]["sha"]


def most_changed_files(repo_url: str, days: int = 30, count: int = 3) -> list[dict[str, object]]:
    owner, repo = parse_repo_url(repo_url)
    base = cutoff_commit(repo_url, days)
    comparison = github_get(f"/repos/{owner}/{repo}/compare/{base}...HEAD")
    files = sorted(
        comparison.get("files", []),
        key=lambda file: (file.get("changes", 0), file["filename"]),
        reverse=True,
    )
    return [
        {"filename": file["filename"], "change_count": file.get("changes", 0)}
        for file in files[:count]
    ]


def format_stats(
    commits: list[dict[str, str]], files: list[dict[str, object]]
) -> str:
    lines = ["Recent commits"]
    lines.extend(
        f"{commit['sha']} | {commit['author']} | {commit['date']} | {commit['message']}"
        for commit in commits
    )
    lines.extend(["", "Most-changed files in last 30 days"])
    lines.extend(f"{item['filename']} | {item['change_count']}" for item in files)
    return "\n".join(lines) + "\n"
