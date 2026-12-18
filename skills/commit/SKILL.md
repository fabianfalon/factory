---
name: commit
description: Commit the current changes with a Conventional Commit message and no AI attribution. Use when the user asks to commit, save the work or create a commit, in any wording.
---

# Commit

Create one commit for one logical change. Follow `docs/conventions/workflow/conventional-commits.md`.

## Steps

1. Read the state: `git status`, `git diff HEAD`, untracked files, the current branch and `git log --oneline -10`.
   If there is nothing to commit, say so and stop.
2. Branch. If the current branch is the main or integration branch (see "Project commands" in `AGENTS.md`;
   `main`, `master`, `develop` and `dev` by default), propose `<type>/<short-slug>`, wait for a yes and create it.
   On a feature branch, commit there.
3. Scope of the commit. If the changes hold more than one logical change, propose how to split them and commit
   them one by one. If there are unstaged changes, ask whether to stage all of them or which files.
4. Message:

   ```text
   <type>(<scope>): <summary>

   <body: the why, wrapped at 72 columns>
   ```

   - `type`: feat, fix, refactor, perf, test, docs, build, ci, chore, style, revert. Prefer the most specific one
     (`perf` over `refactor`, `ci` over `build`). Add `!` after the scope for a breaking change.
   - `scope`: the app, module or area. Omit it when the change is global.
   - `summary`: imperative, lowercase, no period, 72 characters at most for the whole first line.
   - `body`: what problem it solves or what risk it removes. Skip it only for trivial changes.
   - Reference the issue when there is one: `(#12)`.
5. Show the message and wait for confirmation, unless the user already gave or approved it.
6. Commit with `git commit -F <file>` (a temporary file outside the repository) so the body keeps its format.
   If the `commit-msg` hook rejects it, read its output, fix the message and try again. Never use `--no-verify`.
7. Do not push. Offer: push the branch, or push and open a PR with `/create-pull-request`.

## Never

- `Co-Authored-By`, `Generated with` or any other line that names an AI tool or model. The author is the person
  who directs the work.
- Past tense (`fixed`), capitalized summaries, vague messages (`update stuff`), several concerns in one commit.
