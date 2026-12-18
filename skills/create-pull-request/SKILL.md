---
name: create-pull-request
description: Write the title and description of a pull request with evidence of what the change does, and open or update it with gh. Use when the user asks to open, create or update a PR.
---

# Create a pull request

## Before

- The branch is pushed, the project check command passed, and the commits follow the conventions.
- The base is the integration branch from "Project commands" in `AGENTS.md` (`dev` by default), or `main` when the
  project has no integration branch. Never target a branch the user did not confirm.

## Title

Conventional Commits format: `type(scope): summary`, the same rules as a commit subject.

## Body

1. Use the repository's `.github/pull_request_template.md`, or [`references/pull-request-template.md`](references/pull-request-template.md).
2. Copy it to a temporary file outside the repository and fill it with facts from the diff and from this session.
3. Delete sections that do not apply and every HTML comment.
4. Run `gh pr create --base <base> --title "<title>" --body-file <file> --assignee @me`, or `gh pr edit` when the
   PR exists. Show the URL.

Rules per section:

- **Why**: the problem, not the solution. Link the issue.
- **What changes**: 2-5 bullets with decisions, trade-offs and non-obvious effects. Not the commit list.
- **Evidence**: the behavior before and after, so a reviewer sees it without running the code:
  - API or script: the same request or command on both sides, and each output, in code blocks;
  - UI: screenshots before and after with the same viewport;
  - architecture: a Mermaid diagram before and after.
  Delete it when nothing can be observed outside the tests.
- **How I verified it**: the commands you ran and their real result, and what you did not check. Never list a
  check you did not run.
- **Risk and rollback**: migrations, flags or manual steps, and how to undo each. "Revert this PR" when that is enough.

## Never

- Lines that name an AI tool or model ("Generated with…", authorship sections). If your tool adds a footer, remove it.
- Merging. Suggesting a merge into the main branch.
