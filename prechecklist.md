╔══════════════════════════════════════════════════════════════╗
║ Z.GRADER PRE-LAUNCH CHECKLIST ║
╠══════════════════════════════════════════════════════════════╣
║ ║
║ SECURITY ║
║ □ No API keys, passwords, or secrets in any committed file ║
║ □ .gitignore covers uploads/, results/, logs/, .env ║
║ □ .env.example exists with placeholder values only ║
║ □ SECRET_KEY defaults are rejected in production mode ║
║ □ detect-private-key pre-commit hook active ║
║ □ All student data directories in .gitignore ║
║ ║
║ DATA PROTECTION ║
║ □ No real student data in any file (benchmark uses fake) ║
║ □ Audit logging captures actor + timestamp + action ║
║ □ Session timeout configured (8 hours default) ║
║ □ README includes GDPR/FERPA responsibilities section ║
║ □ LICENSE includes data protection notice ║
║ ║
║ CODE QUALITY ║
║ □ ruff check passes on all files ║
║ □ ruff format applied to all files ║
║ □ No debug=True in production code paths ║
║ □ No print() statements (use logging instead) ║
║ □ All routes use blueprints (not monolithic app.py) ║
║ □ Type hints on all public function signatures ║
║ ║
║ TESTING ║
║ □ Benchmark runs successfully (python setup_benchmark.py) ║
║ □ All 4 students grade correctly ║
║ □ Injection attempt is detected and flagged ║
║ □ verify_benchmark.py shows PASS for all students ║
║ □ CSV export works ║
║ ║
║ DEPLOYMENT ║
║ □ Dockerfile builds without errors ║
║ □ docker compose up starts all services ║
║ □ /health endpoint returns 200 ║
║ □ Gunicorn serves the app (not Flask dev server) ║
║ ║
║ DOCUMENTATION ║
║ □ README.md is complete and accurate ║
║ □ .env.example documents all variables ║
║ □ CONTRIBUTING.md exists ║
║ □ LICENSE file exists ║
║ □ rubric_schema.json is documented ║
║ ║
║ GITHUB ║
║ □ Repository is private initially (until reviewed) ║
║ □ No protected branches misconfigured ║
║ □ pre-commit hooks documented in CONTRIBUTING.md ║
║ □ GitHub Actions CI configured (optional) ║
║ □ Release tags follow semver (v1.0.0) ║
║ ║
╚══════════════════════════════════════════════════════════════╝
