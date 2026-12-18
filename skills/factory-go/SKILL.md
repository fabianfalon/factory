---
name: factory-go
description: Deliver a Jira ticket, a GitHub issue or a written task end to end with `factory go`, unattended, and report the pull request. Use when the user asks to do, build, deliver or implement a ticket or issue "with the factory", or gives a ticket key or issue number and asks for it to be done.
---

# Deliver with the factory

The factory plans, implements, verifies, reviews and opens the PR on its own. Your job is to start it, watch it and
bring the user only what needs a human.

## Start

From the project root (it has `factory.conf`), run in the background:

- Jira ticket: `factory go --ticket <KEY>` (e.g. `TMF3-1127`)
- GitHub issue: `factory go --issue <N>`
- Written task: `factory go <short-name> --prompt "<task with acceptance criteria>"`

If `factory.conf` is missing, say the project has no factory setup and stop. Do not run `factory init` unasked.

## While it runs

Wait for the background command to finish (do not poll in a loop). Then run `factory status` and read
`.factory/runs/<name>/state.json` for the outcome.

## When it stops

| Status | What you do |
|---|---|
| `pr-open` / `merged` / `done` | Report the PR link (or branch), what was checked, the cost and minutes, and the `## Needs a human decision` section of `.factory/runs/<name>/pr-body.md` if there is one. |
| `plan-review` | Show the plan (`.factory/runs/<name>/plan.md`) and the risk reason, and ask the user to approve. Only after a yes: `factory approve <name> --run` in the background. |
| `needs-human` | Show the reason. For an unclear ticket, list the questions to answer in the ticket; after the user fixes it, `factory go <name>` resumes. |
| `over-budget` | Show which budget, and ask whether to raise it in `factory.conf` before resuming with `factory go <name>`. |
| `failed` | Show the reason and the last log in `.factory/runs/<name>/`. After the cause is fixed, `factory go <name>` resumes the same branch. Do not fix the code yourself unless the user asks. |

## Never

- Merge, approve a plan, raise a budget or edit `factory.conf` without the user saying so.
- Push, open or comment on PRs yourself: the factory does it after its own checks.
