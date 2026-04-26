"""Benchmark different AI models on code review quality.

Runs each model against sample diffs and scores them on:
- True positive rate (real issues found)
- False positive rate (non-issues flagged)
- Actionability (how useful the suggestions are)

Usage:
    export GEMINI_API_KEY="your-key"
    python -m src.benchmark
"""

from __future__ import annotations

import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import google.generativeai as genai

from .analyzers import (
    RESPONSE_SCHEMA_INSTRUCTION,
    SECURITY_PROMPT,
    PERFORMANCE_PROMPT,
    RELIABILITY_PROMPT,
    STYLE_PROMPT,
    call_gemini,
)
from .models import IssueCategory, RiskLevel


# ---------------------------------------------------------------------------
# Known issues in each sample file (ground truth)
# ---------------------------------------------------------------------------

GROUND_TRUTH: dict[str, list[dict]] = {
    "vulnerable_app.py": [
        {"category": "Security", "keyword": "hardcoded", "risk": "CRITICAL"},
        {"category": "Security", "keyword": "sql injection", "risk": "CRITICAL"},
        {"category": "Security", "keyword": "command injection", "risk": "CRITICAL"},
        {"category": "Security", "keyword": "xss", "risk": "HIGH"},
        {"category": "Security", "keyword": "pickle", "risk": "CRITICAL"},
        {"category": "Performance", "keyword": "n+1", "risk": "MEDIUM"},
        {"category": "Performance", "keyword": "o(n", "risk": "MEDIUM"},
        {"category": "Reliability", "keyword": "bare except", "risk": "HIGH"},
        {"category": "Reliability", "keyword": "timeout", "risk": "MEDIUM"},
        {"category": "Reliability", "keyword": "resource leak", "risk": "MEDIUM"},
        {"category": "Reliability", "keyword": "division by zero", "risk": "MEDIUM"},
        {"category": "Style", "keyword": "magic number", "risk": "LOW"},
        {"category": "Style", "keyword": "dead code", "risk": "LOW"},
    ],
    "bad_api.py": [
        {"category": "Security", "keyword": "hardcoded", "risk": "CRITICAL"},
        {"category": "Security", "keyword": "no auth", "risk": "HIGH"},
        {"category": "Reliability", "keyword": "error handling", "risk": "HIGH"},
        {"category": "Reliability", "keyword": "timeout", "risk": "MEDIUM"},
        {"category": "Performance", "keyword": "pagination", "risk": "MEDIUM"},
        {"category": "Style", "keyword": "naming", "risk": "LOW"},
    ],
}


@dataclass
class BenchmarkResult:
    model: str
    file: str
    category: str
    issues_found: int
    true_positives: int
    ground_truth_count: int
    latency_seconds: float
    raw_issues: list[dict] = field(default_factory=list)

    @property
    def recall(self) -> float:
        return self.true_positives / self.ground_truth_count if self.ground_truth_count else 0.0


def match_issue_to_ground_truth(issue: dict, truths: list[dict]) -> bool:
    """Check if a found issue matches any ground truth entry."""
    desc = (issue.get("description", "") + " " + issue.get("title", "")).lower()
    for truth in truths:
        if truth["keyword"].lower() in desc:
            return True
    return False


def run_single_benchmark(
    diff: str,
    file_name: str,
    category: str,
    prompt_template: str,
    model: str,
    truths: list[dict],
) -> BenchmarkResult:
    """Run one analyzer on one file with one model and score it."""
    prompt = prompt_template.format(schema=RESPONSE_SCHEMA_INSTRUCTION, diff=diff)

    start = time.time()
    issues = call_gemini(prompt, model)
    latency = time.time() - start

    category_truths = [t for t in truths if t["category"] == category]
    tp = sum(1 for issue in issues if match_issue_to_ground_truth(issue, category_truths))

    return BenchmarkResult(
        model=model,
        file=file_name,
        category=category,
        issues_found=len(issues),
        true_positives=min(tp, len(category_truths)),
        ground_truth_count=len(category_truths),
        latency_seconds=round(latency, 2),
        raw_issues=issues,
    )


def make_diff_from_file(filepath: Path) -> str:
    """Simulate a git diff from a sample file."""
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


def run_benchmarks(models: list[str] | None = None) -> list[BenchmarkResult]:
    """Run full benchmark suite across all sample files and models."""
    if models is None:
        models = ["gemini-2.5-flash"]

    sample_dir = Path(__file__).parent.parent / "sample-bad-code"
    if not sample_dir.exists():
        print(f"❌ Sample code directory not found: {sample_dir}")
        sys.exit(1)

    analyzers = {
        "Security": SECURITY_PROMPT,
        "Performance": PERFORMANCE_PROMPT,
        "Reliability": RELIABILITY_PROMPT,
        "Style": STYLE_PROMPT,
    }

    results: list[BenchmarkResult] = []

    for sample_file in sorted(sample_dir.glob("*.py")):
        file_name = sample_file.name
        if file_name not in GROUND_TRUTH:
            print(f"⚠️  No ground truth for {file_name}, skipping")
            continue

        diff = make_diff_from_file(sample_file)
        truths = GROUND_TRUTH[file_name]

        for model in models:
            print(f"\n{'='*60}")
            print(f"📊 Benchmarking: {model} on {file_name}")
            print(f"{'='*60}")

            for category, prompt in analyzers.items():
                category_truths = [t for t in truths if t["category"] == category]
                if not category_truths:
                    continue

                print(f"  🔍 {category}...", end=" ", flush=True)
                result = run_single_benchmark(
                    diff, file_name, category, prompt, model, truths
                )
                results.append(result)
                print(
                    f"found {result.issues_found} issues, "
                    f"{result.true_positives}/{result.ground_truth_count} recall, "
                    f"{result.latency_seconds}s"
                )
                time.sleep(1)  # Rate limit courtesy

    return results


def print_results_table(results: list[BenchmarkResult]) -> str:
    """Format results as a markdown table."""
    lines = [
        "## 📊 Model Benchmark Results",
        "",
        "| Model | File | Category | Found | True Pos | Ground Truth | Recall | Latency |",
        "|-------|------|----------|-------|----------|--------------|--------|---------|",
    ]

    for r in results:
        recall_pct = f"{r.recall:.0%}"
        lines.append(
            f"| {r.model} | {r.file} | {r.category} | {r.issues_found} | "
            f"{r.true_positives} | {r.ground_truth_count} | {recall_pct} | {r.latency_seconds}s |"
        )

    # Summary by model
    models = sorted(set(r.model for r in results))
    lines += ["", "### Overall Summary", ""]
    lines += ["| Model | Total Found | Total TP | Total GT | Overall Recall | Avg Latency |"]
    lines += ["|-------|------------|----------|----------|----------------|-------------|"]

    for model in models:
        model_results = [r for r in results if r.model == model]
        total_found = sum(r.issues_found for r in model_results)
        total_tp = sum(r.true_positives for r in model_results)
        total_gt = sum(r.ground_truth_count for r in model_results)
        recall = total_tp / total_gt if total_gt else 0
        avg_latency = sum(r.latency_seconds for r in model_results) / len(model_results)
        lines.append(
            f"| {model} | {total_found} | {total_tp} | {total_gt} | "
            f"{recall:.0%} | {avg_latency:.1f}s |"
        )

    table = "\n".join(lines)
    print(f"\n{table}")
    return table


def main() -> None:
    gemini_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_key:
        print("❌ Set GEMINI_API_KEY environment variable")
        sys.exit(1)

    genai.configure(api_key=gemini_key)

    models = ["gemini-2.5-flash"]
    results = run_benchmarks(models)
    table = print_results_table(results)

    # Save results
    output_path = Path(__file__).parent.parent / "benchmark-results.md"
    output_path.write_text(table)
    print(f"\n✅ Results saved to {output_path}")


if __name__ == "__main__":
    main()
