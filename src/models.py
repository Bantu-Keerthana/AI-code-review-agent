"""Data models for the AI Code Review pipeline."""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import TypedDict


class RiskLevel(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class IssueCategory(str, Enum):
    SECURITY = "Security"
    PERFORMANCE = "Performance"
    RELIABILITY = "Reliability"
    STYLE = "Style"


@dataclass
class Issue:
    category: IssueCategory
    risk_level: RiskLevel
    title: str
    description: str
    file_path: str = ""
    line_range: str = ""
    suggestion: str = ""

    def to_markdown(self) -> str:
        emoji = {
            RiskLevel.CRITICAL: "🔴",
            RiskLevel.HIGH: "🟠",
            RiskLevel.MEDIUM: "🟡",
            RiskLevel.LOW: "🔵",
            RiskLevel.INFO: "ℹ️",
        }
        icon = emoji.get(self.risk_level, "⚪")
        location = ""
        if self.file_path:
            location = f" in `{self.file_path}`"
            if self.line_range:
                location += f" (lines {self.line_range})"

        lines = [
            f"### {icon} [{self.risk_level.value}] {self.title}",
            f"**Category:** {self.category.value}{location}",
            "",
            self.description,
        ]
        if self.suggestion:
            lines += ["", f"**Suggestion:** {self.suggestion}"]
        return "\n".join(lines)


@dataclass
class ReviewResult:
    issues: list[Issue] = field(default_factory=list)
    summary: str = ""
    overall_risk: RiskLevel = RiskLevel.LOW

    def compute_overall_risk(self) -> None:
        if not self.issues:
            self.overall_risk = RiskLevel.LOW
            return
        priority = [RiskLevel.CRITICAL, RiskLevel.HIGH, RiskLevel.MEDIUM, RiskLevel.LOW, RiskLevel.INFO]
        for level in priority:
            if any(i.risk_level == level for i in self.issues):
                self.overall_risk = level
                return

    def to_markdown(self) -> str:
        self.compute_overall_risk()
        risk_badge = {
            RiskLevel.CRITICAL: "🔴 CRITICAL",
            RiskLevel.HIGH: "🟠 HIGH",
            RiskLevel.MEDIUM: "🟡 MEDIUM",
            RiskLevel.LOW: "🟢 LOW",
            RiskLevel.INFO: "ℹ️ INFO",
        }

        lines = [
            "# 🤖 AI Code Review Report",
            "",
            f"**Overall Risk Level:** {risk_badge.get(self.overall_risk, 'Unknown')}",
            "",
        ]

        if self.summary:
            lines += [self.summary, ""]

        if not self.issues:
            lines += ["✅ No significant issues found. Code looks good!"]
            return "\n".join(lines)

        # Stats
        by_category = {}
        for issue in self.issues:
            by_category.setdefault(issue.category.value, []).append(issue)

        lines += ["## 📊 Summary", ""]
        lines += [f"| Category | Issues |", f"|----------|--------|"]
        for cat, issues in by_category.items():
            lines.append(f"| {cat} | {len(issues)} |")
        lines += ["", "---", ""]

        # Issues grouped by risk level
        lines += ["## 🔍 Detailed Findings", ""]
        priority = [RiskLevel.CRITICAL, RiskLevel.HIGH, RiskLevel.MEDIUM, RiskLevel.LOW, RiskLevel.INFO]
        for level in priority:
            level_issues = [i for i in self.issues if i.risk_level == level]
            if level_issues:
                for issue in level_issues:
                    lines += [issue.to_markdown(), "", "---", ""]

        lines += [
            "",
            "<sub>Powered by AI Code Review Agent — "
            "[Gemini 2.5 Flash](https://ai.google.dev/) + "
            "[LangGraph](https://github.com/langchain-ai/langgraph)</sub>",
        ]
        return "\n".join(lines)


class PipelineState(TypedDict, total=False):
    """State that flows through the LangGraph pipeline."""
    diff: str
    files_changed: list[str]
    context: str
    security_issues: list[dict]
    performance_issues: list[dict]
    reliability_issues: list[dict]
    style_issues: list[dict]
    review: ReviewResult
