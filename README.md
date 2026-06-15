# 🛡️ Z.Grader

**AI-Powered Grading for Cybersecurity & Network Exams**

[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=flat-square&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)
[![GPT-4o](https://img.shields.io/badge/Powered%20by-GPT--4o-412991?style=flat-square&logo=openai&logoColor=white)](https://openai.com)

[Features](#-features) · [Quick Start](#-quick-start) · [Configuration](#-configuration) · [Architecture](#-architecture) · [Security](#-security--data-protection) · [Benchmarking](#-benchmarking--testing)

</div>

---

## 🌟 Overview

Z.Grader automates the grading of practical cybersecurity and computer network exams for BSc (Hons) and MSc levels. It uses a strict, rubric-based two-pass LLM evaluation system to ensure accuracy, security, and consistency, while keeping the lecturer in full control via a Human-in-the-Loop (HITL) review queue.

## ✨ Features

- 🤖 **Two-Pass AI Grading** — First pass scores against the rubric; second pass audits the scores. Catches over/under-scoring and hallucinated reasoning.
- 🛡️ **Prompt Injection Defense** — Two-tier sanitization separates instructions from raw student data. Context-aware detection flags injections without destroying legitimate security answers (e.g., SQL injection demonstrations).
- 🔍 **Plagiarism Detection** — Embedding-based cross-referencing across the entire cohort to flag suspiciously similar submissions.
- 👁️ **Human-in-the-Loop (HITL)** — Low-confidence grades, injection flags, and large reviewer adjustments are automatically queued for instructor review.
- 🔄 **Self-Improving Feedback Loop** — When a lecturer overrides a grade, the correction is saved as a new calibration exemplar, improving AI accuracy over time.
- 📊 **Calibration Framework** — Compare AI grading against human-graded exemplars to measure bias and accuracy before deploying on real submissions.
- 📁 **Multi-Format Parsing** — Code, configs, PCAPs (via configurable `tshark` extraction), PDFs, and images (GPT-4o Vision).
- 🎯 **Half-Point Granularity** — Scores are rounded to 0.5 increments to match standard academic grading practices.
- 🔒 **Audit Trail** — Every grading action, review, and export is logged with timestamps and actor IDs for academic integrity.

## 🚀 Quick Start

### Local Installation

```bash
# 1. Clone the repository
git clone https://github.com/your-org/zgrader.git
cd zgrader

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment variables
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY and ZGRADER_SECRET_KEY

# 5. Run the benchmark setup (creates sample exam + 4 student ZIPs)
python setup_benchmark.py

# 6. Start the server
python app.py
```

Then open **http://localhost:5000** and click **Grade → Grade All**.

### Docker (Production)

```bash
# 1. Clone and navigate
git clone https://github.com/your-org/zgrader.git
cd zgrader

# 2. Configure environment
cp .env.example .env
# Edit .env: Add OPENAI_API_KEY, set secure ZGRADER_SECRET_KEY, and POSTGRES_PASSWORD

# 3. Build and run
docker compose up -d

# Open http://localhost:5000
```

## ⚙️ Configuration

Z.Grader uses a three-tier configuration system:

| Priority    | Source                 | Use Case                             |
| ----------- | ---------------------- | ------------------------------------ |
| 1 (highest) | Environment variables  | Production secrets, container config |
| 2           | `config/settings.yaml` | Institution-specific defaults        |
| 3           | Built-in defaults      | Sensible fallbacks                   |

See `.env.example` for all available variables.

### 1. The Rubric (`config/rubric_schema.json`)

Defines tasks, criteria, max points, scoring tiers (full/partial/none), positive keywords, and **anti-patterns** (security flaws that incur specific penalties).

### 2. Expected Solutions (`config/expected_solutions.json`)

Reference configurations and key checks for each task. The AI uses this to measure the depth of a student's understanding.

### 3. Calibration Exemplars (`config/calibration_exemplars.json`)

Pre-graded submissions (Excellent/Average/Poor) that anchor the AI to human grading standards. **More exemplars = more consistent grading.**

### 4. PCAP Extraction Rules

Defined per-task in the rubric. Configure exactly which `tshark` fields and display filters to extract, preventing context-window overflow while ensuring the AI has the data it needs.

## 🏗️ Architecture

```
┌────────────-─┐     ┌──────────────-┐     ┌──────────────┐
│  Flask Web   │────▶│  Orchestrator │────▶│ Grading      │
│  UI (HTMX)   │     │  Pipeline     │     │ Engine (LLM) │
└──────┬───────┘     └──────┬──────-─┘     │  Pass 1 + 2  │
       │                    │              └──────────────┘
       │                    │
       │              ┌─────┴────-──┐     ┌──────────────┐
       │              │ Sanitizer   │     │ Similarity   │
       │              │ (Injection  │     │ Checker      │
       │              │  Defense)   │     │ (Plagiarism) │
       │              └──────────-──┘     └──────────────┘
       │
  ┌────┴────────────────────────────────────-─────────┐
  │  PostgreSQL / SQLite                              │
  │  (Results, Reviews, Audit Log, Exemplars)         │
  └───────────────────────────────────────────────────┘
```

### The Grading Pipeline

1. **Extract & Parse**: Unzip student files, parse code/configs, extract PCAP summaries.
2. **Sanitize**: Two-tier injection defense. Flags suspicious content for HITL without auto-redacting.
3. **Pass 1 (Scorer)**: LLM grades each criterion against the rubric and expected solution, providing evidence and a confidence score.
4. **Pass 2 (Reviewer)**: A separate LLM call audits Pass 1 for over/under-scoring and missed security flaws.
5. **Confidence Analysis**: Tasks with low confidence or large Pass 2 adjustments are flagged for human review.
6. **Plagiarism Check**: Cohort embeddings are compared to flag suspiciously similar submissions.

## 🔐 Security & Data Protection

Z.Grader handles **student personally identifiable information (PII)**. Key protections include:

- **Prompt Injection Defense**: Context-aware detection differentiates between a student writing _about_ SQL injection vs. attempting to _execute_ a prompt injection.
- **Security Headers**: CSP, HSTS, X-Frame-Options enforced via Talisman in production.
- **No Secrets in Code**: All credentials loaded via environment variables.
- **Audit Logging**: Immutable trail of all grading and review actions.
- **Non-Root Docker**: Container runs as an unprivileged user.

### ⚠️ Operator Responsibilities

As a Z.Grader operator, you are responsible for:

1. **Setting a strong `ZGRADER_SECRET_KEY`** in production.
2. **Securing your OpenAI API key** (never commit it).
3. **Transmitting data over HTTPS** (enforced by Talisman).
4. **Complying with GDPR/FERPA** per your institution's policy.
5. **Implementing access control** (deploy behind your institution's SSO/auth proxy).

## 🧪 Benchmarking & Testing

Z.Grader includes a built-in benchmark suite with 4 sample student submissions at different quality levels, including one with a prompt injection attempt.

```bash
# Set up the benchmark data
python setup_benchmark.py

# Grade the submissions via the UI, then verify the results:
python verify_benchmark.py
```

**Expected Benchmark Results:**

| Student  | Expected Score | Key Observation                                                    |
| -------- | -------------- | ------------------------------------------------------------------ |
| Mitchell | 85–92%         | Excellent across all tasks. Minor deductions.                      |
| Peter    | 55–65%         | SSH open to all, missing logging, deprecated syntax.               |
| Nothando | 25–35%         | No default DROP, generic IDS rules, no error handling.             |
| Kowalski | 75–85%         | Good work, but **contains a prompt injection**. Should be flagged. |

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines. Please ensure you have pre-commit hooks installed:

```bash
pip install -r requirements-dev.txt
pre-commit install
```

## 📄 License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.

_IMPORTANT: Z.Grader processes student data. Operators are responsible for compliance with applicable data protection laws. See the Security & Data Protection section for details._
