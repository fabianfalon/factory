---
name: create-plan
description: Plan a larger task as reviewable vertical-slice phases with their public contracts, and save it as a plan file. Use when the user asks for a plan, or before a task that touches several layers or will take more than one commit.
---

# Create a plan

Read [`references/plan-guidelines.md`](references/plan-guidelines.md) before you propose anything.

## Steps

1. Get the task. If the user did not give it, ask for it.
2. Explore: read `AGENTS.md`, the convention docs the task touches and the code around it. Use subagents for wide
   searches so the main context stays small.
3. Ask what you cannot find in the repository, all questions in one message: scope, edge cases, public contracts
   the user already has in mind.
4. Propose:
   - the number of phases, with three options (minimum: 1, intermediate: 2-3, granular: 4+) and what each phase
     would deliver;
   - the public contracts each phase creates, changes or deletes.
5. Wait for approval of the phases and the contracts. Do not write the plan file before that.
6. Save the plan at `.agents/plans/<YYYY_MM_DD>-<slug>/<YYYY_MM_DD>-<slug>-plan.md` with this frontmatter:

   ```yaml
   ---
   name: "<plan name>"
   description: "<one sentence>"
   created_at: "<YYYY-MM-DD>"
   status: planned
   ---
   ```

   Do not record the tool or the model that wrote it.
7. Offer the next step: stop here; commit the plan (`docs` type) with `/commit`; implement Phase 1 with
   `/implement-plan-phase <plan path>`; or commit and then implement Phase 1. Never implement more than one phase.
