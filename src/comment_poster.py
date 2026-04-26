"""Post review comments back to a GitHub pull request."""

from __future__ import annotations
import requests


def post_review_comment(repo: str, pr_number: int, body: str, token: str) -> None:
    """Post a comment on a pull request."""
    url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    resp = requests.post(url, json={"body": body}, headers=headers, timeout=30)
    resp.raise_for_status()
    print(f"✅ Review comment posted on PR #{pr_number}")


def update_or_create_comment(
    repo: str, pr_number: int, body: str, token: str, marker: str = "<!-- ai-code-review -->"
) -> None:
    """Update an existing bot comment or create a new one.

    Uses a hidden HTML marker to find previous comments from this bot,
    so re-runs update the same comment instead of spamming the PR.
    """
    body_with_marker = f"{marker}\n{body}"

    # Check for existing comment
    list_url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    resp = requests.get(list_url, headers=headers, timeout=30)
    resp.raise_for_status()

    for comment in resp.json():
        if marker in comment.get("body", ""):
            # Update existing comment
            update_url = f"https://api.github.com/repos/{repo}/issues/comments/{comment['id']}"
            requests.patch(
                update_url,
                json={"body": body_with_marker},
                headers=headers,
                timeout=30,
            ).raise_for_status()
            print(f"✅ Updated existing review comment on PR #{pr_number}")
            return

    # No existing comment found — create new one
    post_url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
    requests.post(
        post_url,
        json={"body": body_with_marker},
        headers=headers,
        timeout=30,
    ).raise_for_status()
    print(f"✅ Posted new review comment on PR #{pr_number}")
