# AGENTS.md: the factory kit itself

- `bin/factory` is a single-file CLI, Python standard library only. Keep it that way.
- `skills/`, `agents/`, `core/`, `conventions/` and `template/` are what projects receive. Write them in English.
- Skills never record the tool or model that did the work, and nothing here adds AI attribution to commits or PRs.
- A change in what `init` or `sync` writes needs a test in `tests/test_factory.py`.
- Check: `python3 -m unittest discover -s tests`.
- Commits follow Conventional Commits; the repo uses `template/.githooks` as its hooks path.
