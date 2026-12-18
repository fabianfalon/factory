---
name: run-checks
description: Run the project's quality checks (format, lint, typecheck, architecture contracts, tests) and fix what fails. Use before committing, before opening a PR, and at the end of any task.
---

# Run checks

The commands live in the "Project commands" block of `AGENTS.md` (rendered from `factory.conf`).

1. If `check` is defined, run it. Otherwise run, in order and stopping at the first failure: `format`, `lint`,
   `typecheck`, `arch_check`, `test`. Skip the ones that are empty.
2. If no command is defined, say so and propose the values for `factory.conf` from what the repository uses
   (for a Python project: `ruff format .`, `ruff check . --fix`, `lint-imports`, `pytest -x -q`). Do not invent
   commands the repository cannot run.
3. Report each step: passed, failed or skipped.
4. On a failure, read the output, fix the cause and run the step again. Never weaken a check, add an ignore or skip
   a test to make it pass. After 3 failed attempts at the same failure, stop and report.
