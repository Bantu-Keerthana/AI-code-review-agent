"""Analyzer prompts and LLM interaction for each review category."""

from __future__ import annotations
import json
import google.generativeai as genai

RESPONSE_SCHEMA_INSTRUCTION = """
Respond ONLY with a valid JSON array of issues. Each issue object must have:
- "risk_level": one of "CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"
- "title": short title of the issue
- "description": detailed explanation of the problem
- "file_path": file where the issue is (if identifiable from the diff)
- "line_range": approximate line range (if identifiable), e.g. "10-15"
- "suggestion": actionable fix recommendation

If no issues are found, return an empty array: []
Do NOT wrap the JSON in markdown code fences. Return raw JSON only.
"""

SECURITY_PROMPT = """You are an expert security code reviewer. Analyze the following code diff for security vulnerabilities.

Look for:
- SQL injection (string concatenation in queries, missing parameterization)
- Hardcoded secrets, API keys, passwords, tokens
- Cross-site scripting (XSS) — unescaped user input in HTML/templates
- Authentication/authorization flaws (missing checks, broken access control)
- Path traversal or command injection
- Insecure deserialization
- Missing input validation or sanitization
- Use of known vulnerable dependencies or functions
- SSRF (Server-Side Request Forgery)
- Insecure cryptographic practices

Be precise. Only flag real issues visible in the diff, not hypothetical ones.

{schema}

CODE DIFF:
{diff}
"""

PERFORMANCE_PROMPT = """You are an expert performance engineer. Analyze the following code diff for performance issues.

Look for:
- N+1 query patterns (database calls inside loops)
- Missing database indexes implied by new queries
- O(n²) or worse algorithmic complexity where better alternatives exist
- Unnecessary repeated computations or redundant API calls
- Large memory allocations in hot paths (e.g., loading entire tables)
- Missing pagination for list endpoints
- Blocking I/O in async contexts
- Unbounded data structures that grow with input

Only flag concrete issues visible in the diff.

{schema}

CODE DIFF:
{diff}
"""

RELIABILITY_PROMPT = """You are an expert reliability engineer. Analyze the following code diff for reliability issues.

Look for:
- Missing error handling (bare try/except, swallowed exceptions, no try/except where needed)
- Unhandled edge cases (null/None checks, empty collections, division by zero)
- Race conditions or concurrency issues
- Missing timeouts on network calls or database queries
- Resource leaks (unclosed files, connections, cursors)
- Missing retry logic for flaky external calls
- Improper state management
- Missing logging for critical operations

Only flag concrete issues visible in the diff.

{schema}

CODE DIFF:
{diff}
"""

STYLE_PROMPT = """You are an expert code quality reviewer. Analyze the following code diff for style and maintainability issues.

Look for:
- Naming convention violations (inconsistent casing, unclear names)
- Dead code or unreachable code
- Overly complex functions (too many branches, deeply nested logic)
- Missing or misleading docstrings/comments on public functions
- Magic numbers or hardcoded values that should be constants
- Code duplication within the diff
- Functions doing too many things (violating single responsibility)
- Type hint issues (missing hints on public interfaces)

Be pragmatic — only flag things that genuinely hurt readability or maintainability. Ignore minor style nitpicks.

{schema}

CODE DIFF:
{diff}
"""


def call_gemini(prompt: str, model_name: str = "gemini-2.5-flash") -> list[dict]:
    """Send a prompt to Gemini and parse the JSON response."""
    model = genai.GenerativeModel(model_name)
    response = model.generate_content(
        prompt,
        generation_config=genai.types.GenerationConfig(
            temperature=0.2,
            max_output_tokens=4096,
        ),
    )

    text = response.text.strip()
    # Strip markdown fences if the model wraps them anyway
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text[3:]
    if text.endswith("```"):
        text = text[: text.rfind("```")]
    text = text.strip()

    try:
        result = json.loads(text)
        if isinstance(result, list):
            return result
        return []
    except json.JSONDecodeError:
        print(f"[WARN] Failed to parse Gemini response as JSON:\n{text[:500]}")
        return []


def analyze_security(diff: str, model: str = "gemini-2.5-flash") -> list[dict]:
    prompt = SECURITY_PROMPT.format(schema=RESPONSE_SCHEMA_INSTRUCTION, diff=diff)
    return call_gemini(prompt, model)


def analyze_performance(diff: str, model: str = "gemini-2.5-flash") -> list[dict]:
    prompt = PERFORMANCE_PROMPT.format(schema=RESPONSE_SCHEMA_INSTRUCTION, diff=diff)
    return call_gemini(prompt, model)


def analyze_reliability(diff: str, model: str = "gemini-2.5-flash") -> list[dict]:
    prompt = RELIABILITY_PROMPT.format(schema=RESPONSE_SCHEMA_INSTRUCTION, diff=diff)
    return call_gemini(prompt, model)


def analyze_style(diff: str, model: str = "gemini-2.5-flash") -> list[dict]:
    prompt = STYLE_PROMPT.format(schema=RESPONSE_SCHEMA_INSTRUCTION, diff=diff)
    return call_gemini(prompt, model)
