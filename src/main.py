"""Main entry point for the AI Code Review Agent."""

from __future__ import annotations
import os
import sys

import google.generativeai as genai

from .diff_fetcher import fetch_pr_diff, fetch_pr_files, truncate_diff
from .pipeline import build_pipeline
from .comment_poster import update_or_create_comment


def main() -> None:
    # ── Load environment variables ──────────────────────────────────────
    gemini_key = os.environ.get("GEMINI_API_KEY")
    github_token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")  # e.g. "user/repo"
    pr_number_str = os.environ.get("PR_NUMBER")

    if not all([gemini_key, github_token, repo, pr_number_str]):
        print("❌ Missing required environment variables.")
        print("   Need: GEMINI_API_KEY, GITHUB_TOKEN, GITHUB_REPOSITORY, PR_NUMBER")
        sys.exit(1)

    pr_number = int(pr_number_str)

    # ── Configure Gemini ────────────────────────────────────────────────
    genai.configure(api_key=gemini_key)

    # ── Fetch PR diff ───────────────────────────────────────────────────
    print(f"📥 Fetching diff for {repo}#{pr_number}...")
    diff = fetch_pr_diff(repo, pr_number, github_token)
    diff = truncate_diff(diff)

    if not diff.strip():
        print("ℹ️  Empty diff — nothing to review.")
        return

    files = fetch_pr_files(repo, pr_number, github_token)
    print(f"📁 Files changed: {len(files)}")

    # ── Run LangGraph pipeline ──────────────────────────────────────────
    print("🔍 Running AI analysis pipeline...")
    pipeline = build_pipeline()
    result = pipeline.invoke({"diff": diff, "files_changed": files})

    review = result["review"]
    markdown = review.to_markdown()

    # ── Post comment to PR ──────────────────────────────────────────────
    print("💬 Posting review to PR...")
    update_or_create_comment(repo, pr_number, markdown, github_token)
    print("✅ Done!")


if __name__ == "__main__":
    main()
