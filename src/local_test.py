"""Local test runner — run the pipeline on sample files without GitHub Actions.

Usage:
    export GEMINI_API_KEY="your-key"
    python -m src.local_test
    python -m src.local_test sample-bad-code/bad_api.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import google.generativeai as genai

from .pipeline import build_pipeline


def make_diff_from_file(filepath: Path) -> str:
    """Simulate a unified diff from a file (as if it were newly added)."""
    content = filepath.read_text()
    lines = content.splitlines()
    diff_lines = [
        f"diff --git a/{filepath.name} b/{filepath.name}",
        "new file mode 100644",
        f"--- /dev/null",
        f"+++ b/{filepath.name}",
        f"@@ -0,0 +1,{len(lines)} @@",
    ]
    diff_lines += [f"+{line}" for line in lines]
    return "\n".join(diff_lines)


def main() -> None:
    gemini_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_key:
        print("❌ Set GEMINI_API_KEY environment variable")
        print("   export GEMINI_API_KEY='your-key-here'")
        sys.exit(1)

    genai.configure(api_key=gemini_key)

    # Determine which file to test
    if len(sys.argv) > 1:
        target = Path(sys.argv[1])
    else:
        target = Path(__file__).parent.parent / "sample-bad-code" / "vulnerable_app.py"

    if not target.exists():
        print(f"❌ File not found: {target}")
        sys.exit(1)

    print(f"📄 Testing on: {target}")
    print(f"{'='*60}")

    diff = make_diff_from_file(target)
    print(f"📏 Diff length: {len(diff)} chars")

    print("🔍 Running LangGraph pipeline (4 parallel analyzers)...")
    print("   This may take 15-30 seconds...\n")

    pipeline = build_pipeline()
    result = pipeline.invoke({"diff": diff, "files_changed": [target.name]})

    review = result["review"]
    markdown = review.to_markdown()

    print(markdown)

    # Save output
    output_path = Path(__file__).parent.parent / "test-review-output.md"
    output_path.write_text(markdown)
    print(f"\n{'='*60}")
    print(f"💾 Full review saved to: {output_path}")
    print(f"📊 Issues found: {len(review.issues)}")
    print(f"⚠️  Overall risk: {review.overall_risk.value}")


if __name__ == "__main__":
    main()
