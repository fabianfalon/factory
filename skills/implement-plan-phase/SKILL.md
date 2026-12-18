---
name: implement-plan-phase
description: Implement exactly one phase of a plan file, verify it, update the plan and stop for review. Use when the user asks to implement a plan or its next phase.
disable-model-invocation: true
---

# Implement one plan phase

> Implement **one** phase per invocation, then stop. Never start the next phase without an explicit request.
> Never commit or push on your own: propose commit messages.

## Which phase

The current phase is the first one with an unchecked `- [ ]` item. If every item is checked, say the plan is
complete and stop.

## Steps

1. Get the plan path. If the user did not give it, list `.agents/plans/` and ask.
2. Read the plan, `AGENTS.md` and the convention docs listed in its Context.
3. Implement the current phase only, test first where the phase adds behavior (`docs/conventions/testing/tdd-process.md`).
   Respect the contracts of the plan. If a contract turns out to be wrong, stop and propose the change before
   continuing.
4. Run the project check command and fix every failure. Show that every new test fails without the change when
   that is not obvious.
5. Update the plan:
   - check the to-dos you completed;
   - under the phase, add a `Notes` list only for decisions or deviations a reviewer must know;
   - in the frontmatter, set `status` to `in_progress`, or `done` after the last phase, and `updated_at`.
   Do not record the tool or the model.
6. Stop. Summarize what changed and how you verified it, and propose three commit messages with different plausible
   types, numbered, so the user can answer "commit 2". Commit with `/commit` when they choose.
