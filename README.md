# 🤖 AI Code Review Agent

An intelligent GitHub Actions bot that automatically reviews pull requests using **Gemini 2.5 Flash** and a **LangGraph** multi-stage pipeline. It analyzes code diffs across four categories — security, performance, reliability, and style — and posts structured review comments directly on your PRs.

## ✨ Features

- **Automated PR reviews** — triggers on every pull request (open, sync, ready)
- **Multi-stage analysis** — four parallel analyzer nodes powered by LangGraph
- **Risk classification** — every issue is rated CRITICAL / HIGH / MEDIUM / LOW / INFO
- **Smart commenting** — updates the same comment on re-runs instead of spamming the PR
- **Structured reports** — Markdown-formatted review with summary table and detailed findings
- **Free to run** — uses Gemini free tier + GitHub Actions (free for public repos)

## 🏗️ Architecture

<p align="center">
  <img src="docs/architecture.svg" alt="Architecture diagram" width="680"/>
</p>

## 🚀 Quick Setup

### 1. Fork or clone this repo

```bash
git clone https://github.com/YOUR_USERNAME/ai-code-review-agent.git
cd ai-code-review-agent
```

### 2. Get a free Gemini API key

Go to [Google AI Studio](https://aistudio.google.com/apikey) and create a free API key.

### 3. Add repository secrets

In your GitHub repo, go to **Settings → Secrets and variables → Actions** and add:

| Secret | Value |
|--------|-------|
| `GEMINI_API_KEY` | Your Gemini API key |

> `GITHUB_TOKEN` is automatically provided by GitHub Actions — no setup needed.

### 4. Create a pull request

Open any PR on your repo and the bot will automatically analyze the code and post a review comment.

## 📁 Project Structure

```
ai-code-review-agent/
├── .github/workflows/
│   └── code-review.yml       # GitHub Actions workflow
├── src/
│   ├── __init__.py
│   ├── main.py                # Entry point (GitHub Actions)
│   ├── diff_fetcher.py        # Fetches PR diffs from GitHub API
│   ├── analyzers.py           # Gemini prompts for each review category
│   ├── pipeline.py            # LangGraph multi-stage pipeline
│   ├── comment_poster.py      # Posts/updates review comments on PRs
│   ├── models.py              # Data models (Issue, ReviewResult, etc.)
│   ├── local_test.py          # Run pipeline locally on any file
│   └── benchmark.py           # Model comparison benchmark suite
├── sample-bad-code/
│   ├── vulnerable_app.py      # 12+ intentional issues
│   └── bad_api.py             # 6+ intentional issues
├── docs/
│   └── architecture.svg       # Architecture diagram
├── requirements.txt
└── README.md
```

## 📊 Benchmarking

Run the benchmark suite to compare model performance on the sample files:

```bash
export GEMINI_API_KEY="your-key"
python -m src.benchmark
```

The benchmark scores each model on recall (what percentage of known issues it found), false positive rate, and latency. Results are saved to `benchmark-results.md`.

You can add more models by editing the `models` list in `benchmark.py`.

## 🔍 Risk Classification Rubric

| Level | Emoji | Criteria |
|-------|-------|----------|
| CRITICAL | 🔴 | Active security vulnerability, data leak, auth bypass |
| HIGH | 🟠 | Likely production bug, missing error handling on critical paths |
| MEDIUM | 🟡 | Performance issue, reliability gap, potential edge case |
| LOW | 🔵 | Code smell, minor style issue, missing documentation |
| INFO | ℹ️ | Suggestion, best practice, minor improvement |

## 🧪 Testing with Demo PRs

The `sample-bad-code/` directory contains intentionally vulnerable and poorly written code. Create branches from these files and open PRs to see the bot in action:

```bash
git checkout -b test/bad-security
# Edit files in sample-bad-code/
git push origin test/bad-security
# Open a PR → watch the bot review it
```

## 🛠️ Local Development

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Set environment variables
export GEMINI_API_KEY="your-key"
export GITHUB_TOKEN="your-github-pat"
export GITHUB_REPOSITORY="your-user/your-repo"
export PR_NUMBER="1"

# Run
python -m src.main
```

## 📄 Tech Stack

- **[Gemini 2.5 Flash](https://ai.google.dev/)** — fast, free AI model for code analysis
- **[LangGraph](https://github.com/langchain-ai/langgraph)** — orchestrates parallel multi-stage pipeline
- **[GitHub Actions](https://github.com/features/actions)** — CI/CD trigger and runtime
- **[GitHub REST API](https://docs.github.com/en/rest)** — fetches diffs, posts comments
- **Python 3.11** — core language

## 📝 License

MIT
