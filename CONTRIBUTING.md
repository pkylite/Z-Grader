# Contributing to Z.Grader

First off, thank you for your interest in improving Z.Grader! We appreciate your time and effort.

Because Z.Grader handles academic data and evaluates cybersecurity submissions, it requires a strict approach to security, data privacy, and code quality. Please read this guide carefully before submitting your first contribution.

## 📜 Code of Conduct

This project and everyone participating in it is governed by basic principles of respect and professionalism. We are committed to providing a welcoming and harassment-free experience for everyone. Please be respectful in all interactions.

## 🛡️ Security Vulnerabilities

**⚠️ Do NOT report security vulnerabilities via public GitHub issues.**

If you discover a security vulnerability (e.g., a way to bypass the prompt injection sanitization, access other students' data, or execute arbitrary code), please report it responsibly:

1. Email your findings to: `[your-security-email]`
2. Do not disclose the vulnerability publicly until it has been addressed.
3. Provide as much detail as possible to help us reproduce and fix the issue.

## 💻 Development Setup

### Prerequisites

- Python 3.11 or higher
- Git
- (Optional) Docker & Docker Compose for production testing
- (Optional) tshark/Wireshark for local PCAP parsing testing

### Local Environment

1. **Fork and Clone** the repository:

   ```bash
   git clone https://github.com/YOUR_USERNAME/zgrader.git
   cd zgrader
   ```

2. **Create a virtual environment**:

   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   pip install -r requirements-dev.txt
   ```

4. **Set up pre-commit hooks** (Required):

   ```bash
   pre-commit install
   ```

   _This ensures code formatting, linting, and private-key detection run before every commit._

5. **Configure environment variables**:

   ```bash
   cp .env.example .env
   # Edit .env and add your OPENAI_API_KEY and ZGRADER_SECRET_KEY
   ```

6. **Run the benchmark setup** to create sample data:

   ```bash
   python setup_benchmark.py
   ```

7. **Start the development server**:
   ```bash
   python app.py
   ```

## 🧰 Code Standards

### Python

- **Style Guide**: We follow PEP 8, enforced by `ruff`.
- **Type Hints**: All public function signatures must include type hints.
- **Logging**: Use Python's standard `logging` module. **Never use `print()`** for debugging or application output.
- **Error Handling**: Be explicit. Catch specific exceptions rather than bare `except:` blocks.
- **Flask Patterns**: Use the Application Factory pattern, Blueprints for routes, and `current_app` for configuration.

### Frontend (Templates / UI)

- **HTMX**: Use for server-client interactions (AJAX, polling, partial swaps). Avoid writing custom API endpoints when an HTMX partial will suffice.
- **Alpine.js**: Use strictly for local UI state (e.g., toggling a modal, managing tab visibility). Do not use Alpine for data fetching.
- **Tailwind CSS**: Style components using Tailwind utility classes. Avoid writing custom CSS in `static/css/custom.css` unless absolutely necessary.
- **No SPA Frameworks**: Do not introduce React, Vue, Angular, etc. The UI philosophy is server-rendered with progressive enhancement.

### Data Privacy (Crucial)

- **No PII in Logs**: Never log student names, IDs, or submission contents.
- **No PII in Tests**: Do not use real student data in test fixtures. Use the provided benchmark data generator (`setup_benchmark.py`).
- **Sanitization**: If modifying the `sanitizer.py`, ensure changes do not accidentally auto-redact legitimate cybersecurity terms (e.g., SQL injection payloads submitted as answers).

## 🧪 Testing and Linting

Before pushing your changes, ensure all checks pass locally:

```bash
# Run linting and formatting checks
ruff check .
ruff format --check .

# Automatically fix fixable linting/formatting issues
ruff check --fix .
ruff format .

# Run the test suite
pytest tests/ -v

# Verify benchmark accuracy (requires OPENAI_API_KEY and running setup_benchmark.py)
python verify_benchmark.py
```

## 🔄 Pull Request Process

1. **Create a Branch**:

   ```bash
   git checkout -b feature/your-feature-name
   # or
   git checkout -b fix/your-bug-fix
   ```

2. **Make your changes**: Keep PRs focused on a single feature or bug fix. Avoid mixing refactors with new features.

3. **Commit Messages**: Use clear, descriptive commit messages. We encourage [Conventional Commits](https://www.conventionalcommits.org/):
   - `feat: add support for .evtx log parsing`
   - `fix: prevent false positive injection flag on SQL answers`
   - `docs: update configuration table in README`

4. **Update Documentation**: If your change affects the UI, adds a new configuration variable, or changes the rubric schema, update the `README.md` and relevant docstrings.

5. **Submit the PR**: Open a Pull Request against the `main` branch. Fill out the PR template completely.

6. **Review**: At least one maintainer must approve the PR before merging. We will check for code quality, test coverage, and security implications.

## 🧩 Specific Contribution Guides

### Adding a New File Parser

If you need Z.Grader to support a new file type (e.g., Windows Event Logs `.evtx`, Suricata `.eve.json`):

1. Add the file extension to the appropriate set in `core/file_parser.py` (`TEXT_EXTENSIONS`, `CODE_EXTENSIONS`, or create a new category).
2. Create a new `_parse_[type]` method inside `FileParser`.
3. If the file is binary or requires an external CLI tool, handle the `subprocess` call securely (sanitize filenames, enforce timeouts).
4. Add tests in `tests/test_file_parser.py` using mock files.
5. Update `setup_benchmark.py` to include a sample of the new file type in the test submissions.

### Adding a New Grading Criterion / Rubric Feature

1. Update `config/rubric_schema.json` with the new criterion structure.
2. Update `prompts/grader_pass1.md` to instruct the LLM on how to evaluate the new criterion.
3. Update `prompts/grader_pass2.md` if the reviewer needs specific audit instructions for the criterion.
4. Add calibration exemplars (Excellent/Average/Poor) for the new criterion to `config/calibration_exemplars.json`.
5. Run the benchmark suite to ensure the AI grades the new criterion with acceptable confidence and accuracy.

### Modifying the Sanitizer

The sanitizer is the first line of defense against prompt injection. Modifying it requires extreme care:

1. **False Positives**: Cybersecurity exams naturally contain "injection-like" text. Any new detection pattern must be tested against a corpus of legitimate security answers.
2. **Context-Awareness**: Prefer adding logic to the Tier 2 (heuristic) context-checking rather than broad Tier 1 (structural) redaction.
3. **Testing**: Add specific test cases in `tests/test_sanitizer.py` demonstrating both the true positive (catches injection) and true negative (allows legitimate security answer) behavior of your change.

---

Thank you for building Z.Grader with us. Your contributions help make academic grading fairer, more secure, and more efficient for educators and students alike.
