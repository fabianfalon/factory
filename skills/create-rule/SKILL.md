---
name: create-rule
description: Turn one convention into a deterministic rule (linter configuration, import contract, architecture test or hook) that fails in seconds, and document it in a few lines. Use after the user corrects you on a convention, or when they describe one to enforce.
---

# Create a rule

A convention written in prose holds only if the agent reads it and a reviewer catches the miss. A rule fails in
seconds and tells the agent what to do instead. Make it a rule when a rule can check it exactly; otherwise
document it briefly with the reason.

## Input

- No argument: take the convention from the conversation (what the user corrected, and your version before).
- With a description: take it from the description and the code.

## What the kit already gives you

Projects set up with `factory init` have:

- `ruff.factory.toml` at the root, extended by the project's ruff config: the shared ruff rules, including banned
  APIs (`TID251`). Kit-owned: add project rules in the project's own config with `extend-select` or
  `flake8-tidy-imports.banned-api`, never in `ruff.factory.toml`.
- `tests/architecture/test_factory_rules.py`: kit rules with a shrink-only baseline in `factory_baseline.toml`.
  Kit-owned: write project rules in a separate `tests/architecture/test_project_rules.py` with the same pattern.
- `.githooks/` and the shell guard.

If the convention is generic (it would hold in any project of the stack), say so in the report: it belongs in the
kit, not only in this project.

Baselines:

- ruff: `ruff check . --add-noqa` records today's violations as `# noqa` comments; RUF100 fails when one is no
  longer needed, so the baseline only shrinks.
- architecture tests: `FACTORY_BASELINE_WRITE=1 pytest tests/architecture` writes the baseline; the test fails
  on new violations and on fixed entries that were not removed.

## Steps

1. **Pin it down.** One sentence each: what code must or must not do; its scope (folders, layers, file types); its
   exceptions; why the team wants it; one real example that follows it and one that breaks it. Ask once, all
   questions together, only if it can be read two ways or the scope is unclear.
2. **Survey the tooling.** Read `pyproject.toml`, `ruff.toml`, `.importlinter`, `setup.cfg`, `package.json`,
   ESLint and TypeScript config, `.githooks/`, CI workflows and the project commands in `AGENTS.md`. Know which
   command runs which tool, where a new rule goes, and how existing code is exempted today.
3. **Choose the mechanism.** Take the first rung that covers the whole convention without guessing, and check that
   the installed version supports it:
   1. the type system or the formatter;
   2. a built-in rule of an installed linter (ruff, ESLint);
   3. a configurable generic rule: ruff `flake8-tidy-imports.banned-api`, an import-linter contract, ESLint
      `no-restricted-imports` / `no-restricted-syntax`;
   4. a community plugin for an installed linter (needs the user's yes);
   5. a project architecture test with pytest (AST or import inspection) in `tests/architecture/`, next to the
      kit's `test_factory_rules.py`, or a small check script run by the check command;
   6. nothing checks it exactly: go to step 6 and write only the doc.
   If a rule already covers part of it, extend it. If it exists but does not fire, repair it.
4. **Write the rule.** As an error for the whole scope. Its message says what to do instead and ends with
   `Convention: docs/conventions/<path>.md`. Run it: what fails today is the **baseline**. Record the baseline by
   file (per-file ignores, a contract's `ignore_imports`, an allow-list in the test) and note that it only shrinks.
   Fix violations instead only when there is a safe autofix or a handful of one-line changes.
5. **Prove it.** Red: it fails on a violation outside the baseline (keep the case as a rule test when the tool
   allows it, or prove it with a temporary file and delete it). Green: the project check command passes. Make sure
   the check command, the pre-commit or pre-push hook and CI run it.
6. **Document it** in `docs/conventions/<area>/<name>.md`:

   ```markdown
   # <title>

   <the convention in one sentence>

   **Why**: <reason>

   Enforced by: <tool> · <rule>
   ```

   Without a rule, replace the last line with `**Not enforced**: <why no rule can check it>` and add the shortest
   good and bad example. Add it to the conventions index in `AGENTS.md` (Project notes) if it is project-specific.
7. **Commit** with `/commit`: the rule, its tests, its baseline and the doc together. Do not push.
8. **Report** in a few lines: the convention, the rule and the size of its baseline (or why it stays a doc), and
   how to migrate a baseline file.
