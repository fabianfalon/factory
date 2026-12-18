### Python

- Python 3.12+. Lint and format with ruff; follow the repository's ruff configuration.
- Explicit return types on all functions. No `print()` in production code: use the logger.
- Tests with pytest: read `docs/conventions/testing/pytest-conventions.md` before writing tests.
  Test behavior, not implementation. Factories (factory_boy) over hardcoded fixtures. No mocks outside test files.
- New behavior is driven by tests: see `docs/conventions/testing/tdd-process.md` and the `/tdd` skill.
