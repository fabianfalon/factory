---
name: tdd
description: Drive Python development test first, one behavior at a time (red, green, refactor). Use when implementing a new function, class, use case or endpoint from scratch.
---

# TDD: Red → Green → Refactor

Drive the implementation one behavior at a time. No production code before a failing test exists.

## Before starting

1. Read `docs/conventions/testing/tdd-process.md` for the cycle rules, philosophy, and what makes a good test.
2. Read `docs/conventions/testing/pytest-conventions.md` for project-specific test conventions.
3. Ask the user: **what is the first behavior to implement?**
   - If given a full feature description, break it into the smallest independently testable unit and confirm before proceeding.
   - One behavior = one test.
4. Identify the framework context:
   - **Django**: module lives in `apps/<name>/`, tests in `apps/<name>/tests/`
   - **FastAPI**: module lives in `src/`, tests in `tests/`

---

## The cycle

### RED — Write a failing test

Write one test that describes the next behavior. Run it and confirm it fails:

```bash
pytest <test_path>::<TestClass>::<test_name> -v
```

If it passes with no production code, the test asserts nothing useful — rewrite it.

---

### GREEN — Write the minimum code to pass

Run the test again:

```bash
pytest <test_path>::<TestClass>::<test_name> -v
```

If it does not pass, fix the production code — never modify the test to make it pass.

---

### REFACTOR — Clean up without changing behavior

Only refactor once green. After every refactor step, run the full test suite:

```bash
# Django
pytest apps/<name>/tests/ -v

# FastAPI
pytest tests/ -v
```

All tests must remain green.

---

## Repeat

After each passing cycle, ask the user: **what is the next behavior?**

- If there is one → return to RED.
- If the feature is complete → run `/run-checks` before finishing.
