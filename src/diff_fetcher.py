"""Fetch PR diff and metadata from the GitHub API."""

from __future__ import annotations
import requests


def fetch_pr_diff(repo: str, pr_number: int, token: str) -> str:
    """Fetch the unified diff for a pull request."""
    url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.v3.diff",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.text


def fetch_pr_files(repo: str, pr_number: int, token: str) -> list[str]:
    """Return the list of filenames changed in a PR."""
    url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}/files"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    return [f["filename"] for f in resp.json()]


def truncate_diff(diff: str, max_chars: int = 60_000) -> str:
    """Truncate very large diffs to stay within model context limits."""
    if len(diff) <= max_chars:
        return diff
    return diff[:max_chars] + "\n\n... [diff truncated due to size] ..."
