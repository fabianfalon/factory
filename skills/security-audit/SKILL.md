---
name: security-audit
description: Run a security audit of a Python codebase: bandit, dependency vulnerabilities and hardcoded secrets. Use before a deploy or when asked to audit security.
---

Run a security audit on the Python codebase.

Steps:
1. Run bandit: `bandit -r . -ll` (medium and high severity only)
2. Run safety check on dependencies: `safety check`
3. Check for hardcoded secrets: `grep -rn --include="*.py" -E "(password|secret|api_key|token)\s*=\s*['\"][^'\"]{8,}" .` — exclude test files and settings templates
4. Check `.env` is in `.gitignore`: `grep -q "^\.env$" .gitignore && echo "OK" || echo "WARNING: .env not in .gitignore"`

Report findings grouped by severity: Critical → High → Medium. For each finding, include the file, line, and a one-line explanation of the risk.

If no issues are found, confirm that explicitly.
