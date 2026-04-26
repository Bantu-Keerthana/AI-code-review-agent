"""LangGraph pipeline for multi-stage AI code review."""

from __future__ import annotations
from langgraph.graph import StateGraph, START, END

from .models import (
    PipelineState,
    ReviewResult,
    Issue,
    IssueCategory,
    RiskLevel,
)
from .analyzers import (
    analyze_security,
    analyze_performance,
    analyze_reliability,
    analyze_style,
)


# ---------------------------------------------------------------------------
# Pipeline nodes
# ---------------------------------------------------------------------------

def context_builder(state: PipelineState) -> PipelineState:
    """Parse the diff to extract metadata like changed files."""
    diff = state["diff"]
    files = []
    for line in diff.splitlines():
        if line.startswith("diff --git"):
            parts = line.split(" b/")
            if len(parts) == 2:
                files.append(parts[1])

    file_list = ", ".join(files) if files else "unknown"
    context = f"Files changed: {file_list}\nDiff length: {len(diff)} chars"

    return {**state, "files_changed": files, "context": context}


def security_node(state: PipelineState) -> PipelineState:
    """Run security analysis."""
    issues = analyze_security(state["diff"])
    return {**state, "security_issues": issues}


def performance_node(state: PipelineState) -> PipelineState:
    """Run performance analysis."""
    issues = analyze_performance(state["diff"])
    return {**state, "performance_issues": issues}


def reliability_node(state: PipelineState) -> PipelineState:
    """Run reliability analysis."""
    issues = analyze_reliability(state["diff"])
    return {**state, "reliability_issues": issues}


def style_node(state: PipelineState) -> PipelineState:
    """Run style analysis."""
    issues = analyze_style(state["diff"])
    return {**state, "style_issues": issues}


def _parse_issues(raw: list[dict], category: IssueCategory) -> list[Issue]:
    """Convert raw JSON dicts into Issue objects."""
    issues = []
    for item in raw:
        try:
            risk = RiskLevel(item.get("risk_level", "LOW").upper())
        except ValueError:
            risk = RiskLevel.LOW
        issues.append(
            Issue(
                category=category,
                risk_level=risk,
                title=item.get("title", "Untitled"),
                description=item.get("description", ""),
                file_path=item.get("file_path", ""),
                line_range=item.get("line_range", ""),
                suggestion=item.get("suggestion", ""),
            )
        )
    return issues


def aggregator(state: PipelineState) -> PipelineState:
    """Aggregate all analyzer outputs into a final ReviewResult."""
    all_issues: list[Issue] = []
    all_issues += _parse_issues(state.get("security_issues", []), IssueCategory.SECURITY)
    all_issues += _parse_issues(state.get("performance_issues", []), IssueCategory.PERFORMANCE)
    all_issues += _parse_issues(state.get("reliability_issues", []), IssueCategory.RELIABILITY)
    all_issues += _parse_issues(state.get("style_issues", []), IssueCategory.STYLE)

    # Sort: critical first, then high, medium, etc.
    priority = {RiskLevel.CRITICAL: 0, RiskLevel.HIGH: 1, RiskLevel.MEDIUM: 2, RiskLevel.LOW: 3, RiskLevel.INFO: 4}
    all_issues.sort(key=lambda i: priority.get(i.risk_level, 5))

    files = state.get("files_changed", [])
    summary = (
        f"Reviewed **{len(files)}** file(s) and found **{len(all_issues)}** issue(s) "
        f"across security, performance, reliability, and style categories."
    )

    review = ReviewResult(issues=all_issues, summary=summary)
    review.compute_overall_risk()
    return {**state, "review": review}


# ---------------------------------------------------------------------------
# Build the graph
# ---------------------------------------------------------------------------

def build_pipeline() -> StateGraph:
    """Construct and compile the LangGraph review pipeline."""
    graph = StateGraph(PipelineState)

    # Add nodes
    graph.add_node("context_builder", context_builder)
    graph.add_node("security", security_node)
    graph.add_node("performance", performance_node)
    graph.add_node("reliability", reliability_node)
    graph.add_node("style", style_node)
    graph.add_node("aggregator", aggregator)

    # Edges: context_builder fans out to all 4 analyzers in parallel
    graph.add_edge(START, "context_builder")
    graph.add_edge("context_builder", "security")
    graph.add_edge("context_builder", "performance")
    graph.add_edge("context_builder", "reliability")
    graph.add_edge("context_builder", "style")

    # All analyzers converge into aggregator
    graph.add_edge("security", "aggregator")
    graph.add_edge("performance", "aggregator")
    graph.add_edge("reliability", "aggregator")
    graph.add_edge("style", "aggregator")

    graph.add_edge("aggregator", END)

    return graph.compile()
