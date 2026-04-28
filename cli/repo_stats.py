#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys

from github_stats import format_stats, most_changed_files, recent_commits


def print_stats(repo_url: str) -> None:
    commits = recent_commits(repo_url, 5)
    files = most_changed_files(repo_url, 30, 3)
    print(format_stats(commits, files), end="")


def main() -> int:
    parser = argparse.ArgumentParser(description="Show recent GitHub repo activity.")
    parser.add_argument("repo_url", help="Public GitHub repository URL")
    args = parser.parse_args()

    try:
        print_stats(args.repo_url)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
