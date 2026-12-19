# factory

<div align="center"><img alt="Version" src="https://img.shields.io/badge/version-0.7.1-blue"><img alt="Python" src="https://img.shields.io/badge/python-3.10%2B%20stdlib%20only-3776AB?logo=python&logoColor=white"><img alt="Tests" src="https://img.shields.io/badge/tests-83%20passing-brightgreen"><img alt="Agents" src="https://img.shields.io/badge/agents-Claude%20Code%20%7C%20Grok%20Build-8A2BE2"><img alt="License" src="https://img.shields.io/badge/license-MIT-green"></div>

<p align="center">
🇺🇸 <a href="./README.md">English</a> | 🇪🇸 <a href="./README.es.md">Español</a>
</p>

**factory** is my personal software factory for working with AI agents such as Claude Code and Grok Build. You install
it once and apply it to any project, new or existing, so that agents follow my conventions and what they deliver
arrives already checked. There are two ways to use it: as support while you code with the agent yourself, or by
handing it a whole task so it works alone and gives you back a pull request ready for review.

## Table of contents

- [The problem it solves](#the-problem-it-solves)
- [How it works](#how-it-works)
  - [1. Prepare the project](#1-prepare-the-project)
  - [2. Work with your agent day to day](#2-work-with-your-agent-day-to-day)
  - [3. Hand over a whole task with `factory go`](#3-hand-over-a-whole-task-with-factory-go)
  - [Why you can trust the result](#why-you-can-trust-the-result)
- [Installation](#installation)
- [Reference](#reference)
  - [Commands](#commands)
  - [What `init` adds](#what-init-adds)
  - [Rules, not prose](#rules-not-prose)
  - [Skills and subagents](#skills-and-subagents)
  - [Configuration](#configuration)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

## The problem it solves

AI agents write code fast, but left on their own they keep making the same mistakes: they skip the project's
conventions even when they are written down, they say the tests pass when they do not, they write tests that check
nothing, they mix several changes in one commit, or they sign commits with the name of the model. And when you
correct them, they have forgotten it by the next session.

The idea behind factory is that what matters should not depend on the agent behaving well, but on checks it cannot
skip:

- **Conventions become rules that run.** Instead of writing "views do not query the database" and hoping the agent
  reads it, an architecture test fails when it does. What no rule can check stays as a document, marked as not
  enforced.
- **Some barriers cannot be turned off by the agent.** Git hooks reject badly written commits or commits with AI
  attribution, and a guard blocks dangerous commands such as `git push --force` or `git reset --hard`, in both
  Claude Code and Grok Build.
- **The factory does not take the agent's word for it: it checks for itself.** When it works alone, it runs the
  checks, verifies that the new tests really prove something, and asks another model to review the change before
  opening the PR.

Two things are never automated: **commits carry no AI attribution**, and **merging into `main` is always a human
decision**.

## How it works

### 1. Prepare the project

From your project's folder you run `factory init` with the stacks it uses (for example Python, Django and
PostgreSQL). The factory adds to the repo everything the agents need, and never overwrites your files:

- an `AGENTS.md` with the working principles, the rules of your stack and the project commands. Claude Code reads it
  through `CLAUDE.md` and Grok Build reads it directly, so both agents get the same instructions;
- the convention docs for your stacks, in `docs/conventions/`;
- the rules that run: a shared ruff configuration and architecture tests;
- the git hooks and the command guard, plus the Claude Code and Grok Build settings that turn them on;
- a `factory.conf` where you say how your project's checks run (lint, tests and so on).

If the project already exists and has code that breaks a rule, you do not have to fix everything at once: today's
violations are recorded in a baseline that can only shrink. New code follows the rules from day one and old code
gets cleaned up little by little.

Later, when the kit changes, `factory sync` updates those files in the project without touching the ones you
changed yourself.

### 2. Work with your agent day to day

For normal work, where you steer the agent, the factory provides skills (instructions the agent loads when it needs
them) so you always follow the same cycle:

```
/create-plan  →  /implement-plan-phase  →  /run-checks  →  /commit  →  (repeat per phase)  →  /create-pull-request
                         ↑                                                                         │
                 correction from you  →  /create-rule  (a rule that fails in seconds)  ←  /review-pr
```

First comes a plan split into small phases, each one delivering something that works end to end. The agent
implements a single phase, runs the checks, commits and stops so you can review it. At the end it opens a pull
request that explains why the change was made and how it was verified.

The most important part is the arrow going back. When you correct the agent, for example because it put business
logic in a model, telling it is not enough: `/create-rule` turns that correction into a rule that fails in seconds
next time, so you never have to repeat it.

### 3. Hand over a whole task with `factory go`

When the task is clear, you can give all of it to the factory and let it work alone. The simplest way is one command
with the ticket:

```bash
factory go --ticket TMF3-1127    # Jira: an agent reads the ticket (read-only) and writes the task
factory go --issue 42            # GitHub: read with gh, no agent needed
```

Or, inside Claude Code, just ask: *"do TMF3-1127 with the factory"*. The `factory-go` skill starts it in the
background and comes back only with the PR, or with what needs you (a plan to approve, an unclear ticket). The
branch (`fix/TMF3-1127-...`) and every commit (`... [TMF3-1127]`) carry the ticket key.

You can also write the task yourself. It works best with acceptance criteria, that is, concrete examples of what
must happen:

```bash
factory go word-count --prompt "Add GET /v1/word-count?text=<text> returning {words, unique}.

Acceptance criteria:
- 'the cat the hat' returns words 4 and unique 3
- an empty or missing text returns 422"
```

From there the factory coordinates several agents, each with a different role:

1. **It reads the ticket** (when you pass one). If it has no clear acceptance criteria, it stops before writing any
   code and lists the questions to answer in the ticket.
2. **It prepares an isolated workspace.** It creates a `feat/word-count` branch from `dev` in a separate working copy
   (a git *worktree*). Your project folder is not touched, and you can keep working in it.
3. **A planner agent writes the plan** and rates its risk. If the task touches something sensitive, such as
   authentication, payments, data migrations or a public API, the factory stops and waits for you to review the
   plan and approve it with `factory approve`. It does not rely only on the model: words like *security* or
   *permission* in the task raise the risk on their own. The plan stays out of the repository and goes into the PR
   description.
4. **Another agent writes acceptance tests from your criteria.** These tests are stored outside the project and the
   agent that writes the code never sees them; it only gets a "contract" with the names of the functions and routes
   it must respect. That is why they are called *sealed* tests: the implementer cannot bend the code to the tests,
   it has to do what the task asks.
   This happens when the task has acceptance criteria, and also for high-risk plans without them: then the tests
   come from the task and the approved plan.
5. **The implementer agent codes the plan phase by phase.** After each phase, the factory checks on its own that the
   work is committed and that the project's checks pass, and then ticks the phase off in the plan. If something
   fails, it sends the error back to the agent and asks it to redo that same phase.
6. **The factory verifies the result.** It checks three things:
   - that the tests the implementer wrote **fail** on the code from before the change. If they also pass on the old
     code, they prove nothing (this is the *red check*);
   - that the sealed tests pass. When one fails, the implementer does not get the test, only a description of the
     symptom (for example, "mul(0, 5) should be 0");
   - that the sealed tests of earlier features still pass, so nothing already delivered breaks.
7. **A reviewer agent, on a different model, reviews the change.** It can approve it, ask for changes (which go back
   to the implementer) or say that a human is needed. When it approves with minor remarks, the implementer gets one
   round to fix the cheap ones. Anything a person must decide (for example, existing data that will now be
   rejected) goes to the top of the PR.
8. **The factory opens the pull request.** First it brings in the latest changes from `dev` and runs the checks
   again. The PR includes the why, what was checked, and the review as a comment. Here it stops: you do the merge.

Meanwhile you can follow progress with `factory status`. Everything is recorded in `.factory/runs/`: what each agent
was asked, what it answered, how long it took and what it cost. For reference, a small real feature (an endpoint
with its domain rule and four acceptance criteria) cost about $1.50 and about 3 agent minutes.

<!-- Experimental: if rendering fails, preview on GitHub -->
```mermaid
graph TD
  A[branch and worktree from dev] --> B[the planner writes the plan]
  B -->|high risk| H[waits for your approval]
  B --> C[another agent writes sealed tests]
  C --> D[the implementer codes one phase]
  D -->|checks fail| D
  D --> E[the factory verifies]
  E -->|symptoms| D
  E --> F[a reviewer on another model]
  F -->|asks for changes| D
  F --> G[pull request into dev]
  G -->|only with trust earned| M[automatic merge into dev]
```

### Why you can trust the result

The factory accepts nothing it has not checked itself, and it also sets limits so a task cannot get out of hand:

- **Budgets.** Each task has a cost and a minutes limit, and there is a daily limit across all projects. The limit
  is checked before every agent call; when it is reached, the task pauses and you can resume it with
  `factory go NAME`.
- **Trust is earned.** Every delivery leaves a record with data such as whether it went right the first time, how
  many corrections it needed and what it cost. `factory stats` sums them up, and `factory trust` tells you whether
  the project has had enough good deliveries in a row.
- **Automatic merge only once it is earned.** By default the factory never merges. If you set `automerge = dev`, it
  merges into `dev` only when all of these hold: trust is earned, the PR's CI is green, the review approved it, the
  plan was not high risk and no paths marked as sensitive (`risky_paths`) were touched. It never merges into `main`.
- **The agents stay in their worktree.** Each agent works in its own git worktree, and a shell guard blocks what an
  unattended agent must not do: installing packages, using Docker, reading credentials or connecting to databases.
  The guard reads the command text, so it stops mistakes, not an agent set on getting round it. Where Claude Code's
  OS sandbox works (macOS, or Linux with the setup below), `sandbox = on` adds it: every shell command of the agent
  can only write inside its worktree, has no network unless you allow domains (`sandbox_domains`) and cannot reach
  Docker. Work that needs services, such as starting the environment or running Playwright, belongs in the
  project's commands (`setup`, `e2e`), which the factory runs itself. A container per delivery, the real boundary,
  is on the roadmap.

## Installation

You need Python 3.10 or later (the factory uses only the standard library, so there are no dependencies to
install) and `git`. For it to work alone you also need `gh`, the GitHub CLI, and the CLI of at least one agent:
`claude`, or `grok` for Grok Build. `agent` still starts the same Grok Build CLI.

The agent sandbox (`sandbox = on`) is optional. macOS has it built in, so there is nothing to install. Linux needs
`bubblewrap` and `socat` (`sudo apt-get install bubblewrap socat`). Native Windows has no sandbox; under WSL2 follow
the Linux steps.

**Ubuntu 24.04 and later.** AppArmor restricts user namespaces (`kernel.apparmor_restrict_unprivileged_userns = 1`)
and its `bwrap-userns-restrict` profile lets bubblewrap start but denies the capability Claude Code needs inside it.
Every sandboxed command then fails with `apply-seccomp: ... nested userns is capability-restricted`. `factory check`
detects this and deliveries stop before any agent runs. Claude Code's troubleshooting page describes an AppArmor
profile for `/usr/bin/bwrap` and, as a last resort, turning the restriction off; both are system-wide changes. Unless
you want them, keep `sandbox = off`: the guard still applies.

```bash
git clone https://github.com/fabianfalon/factory.git ~/Projects/factory
ln -s ~/Projects/factory/bin/factory ~/.local/bin/factory
factory version
```

To see the whole flow before using it on a real project, run the demo: it builds a toy project with a local remote
and runs `factory go --ticket DEMO-1` with scripted agents, so no tokens are spent.

```bash
factory demo              # then follow the scenarios it prints: failing checks, vacuous tests, risky plans...
```

That is enough to apply the factory to your projects and to use `factory go`, because both read the skills and
prompts straight from this repo. To prepare a project:

```bash
cd my-project
git switch -c chore/factory-setup
factory init --stacks python,django,postgres   # --git-init for a new folder, --python-root backend if needed
# fill in your project's commands in factory.conf: check, lint, test...
factory sync
factory check --run
```

When it is ready, commit it to `dev`. That way the hooks and the guard apply to everyone working on the repo,
including the agents of `factory go`.

If you also want the skills and subagents available in any Claude Code or Grok Build session, you can link them with
`factory install`. It is optional:

```bash
factory install --dry-run   # shows what it would link and what it would skip
factory install
```

> [!WARNING]
> `install` never overwrites something that is not its own: if a skill with the same name already exists (for
> example from another playbook), it skips it and tells you. So if you have another kit installed, you would end up
> with a mix of both. It is best to uninstall one before installing the other. `factory uninstall` removes only what
> points into this repo.

## Reference

This part is for looking things up: the commands, the files the factory adds, the rules it checks and the `factory.conf` settings.

### Commands

| Command | What it does |
|---|---|
| `factory init [PATH] [--stacks a,b]` | Apply the kit to a project. Never overwrites your files. |
| `factory sync [PATH] [--force]` | Refresh managed files and the `AGENTS.md` blocks. Locally changed files are kept unless `--force`. |
| `factory check [PATH] [--run]` | Check the setup (and run the project's check command). |
| `factory prose [PATH]` | Tokens the agent instructions cost per session, against `prose_budget`. |
| `factory go --ticket KEY` / `--issue N` | Deliver a Jira ticket or a GitHub issue headless. |
| `factory go NAME --prompt "..."` | Deliver a written task. `--task-file` instead of `--prompt`; no flags to resume, including after `failed`. |
| `factory demo [DIR]` | The whole flow on a toy project with scripted agents (no tokens). |
| `factory approve NAME [--run]` | Approve a plan waiting in `plan-review`. |
| `factory status` | Every delivery, its state, cost and minutes. |
| `factory clean NAME [--forget]` | Remove the worktree of a delivery. The branch is kept. |
| `factory acceptance list\|show\|drop` | Inspect or drop sealed acceptance suites. |
| `factory stats [--all] [--days N]` | First-pass rate, acceptance, cost and minutes per delivery. |
| `factory trust` | Has this project earned automerge into the integration branch? |
| `factory runners` | The resolved agent commands for each role. |
| `factory install [--dry-run] [--force]` / `uninstall` | Link or unlink skills and subagents for Claude Code and Grok Build. |

### What `init` adds

| Path | Owner | What |
|---|---|---|
| `AGENTS.md` | blocks: kit · Project notes: you | core principles, stack rules, project commands, conventions index |
| `CLAUDE.md` | you | `@AGENTS.md` (Grok Build reads `AGENTS.md` directly) |
| `factory.conf` | you | stacks, branches, commands, delivery settings |
| `docs/conventions/` | kit | convention docs for the selected stacks |
| `.githooks/commit-msg` | kit | Conventional Commits, rejects AI attribution trailers |
| `.githooks/pre-push` | kit | refuses pushes to protected branches and edits to migrations already on the integration branch |
| `ruff.factory.toml` | kit | shared ruff rules; the project's ruff config `extend`s it |
| `<python_root>/tests/architecture/test_factory_rules.py` | kit | architecture rules with a shrink-only baseline |
| `.factory/hooks/guard-shell.py` | kit | blocks `--no-verify`, force-push, push to main, `reset --hard`, `export`/`printenv`, `gh pr merge` |
| `.claude/settings.json` | merged | attribution off, deny rules, the guard as a `PreToolUse` hook |
| `.cursor/hooks.json` | merged | the guard as a `beforeShellExecution` hook |
| `.github/pull_request_template.md` | you | Why, What changes, Evidence, How I verified it, Risk and rollback |

### Rules, not prose

Every convention doc ends with how it is enforced (`Enforced by:` or `**Not enforced**: <why>`), and
`factory check` warns about docs that are prose only.

<details>
<summary>The rules and what they catch</summary>

| Rule | Where | Catches |
|---|---|---|
| `django-models-data-only` | architecture test | `save()` / `clean()` overrides in models |
| `django-views-without-orm` | architecture test | `.objects` in views: queries belong in services |
| `django-services-without-http` | architecture test | `rest_framework` / `django.http` in services |
| `django-serializers-explicit-fields` | architecture test | `fields = "__all__"` |
| `django-user-model-indirection` | architecture test + ruff `TID251` | another app's `User` class, `django.contrib.auth.models.User` |
| `django-migrations-named` / `-reversible` | architecture test | `NNNN_auto_*` names, `RunPython` without reverse |
| migrations immutable | `pre-push` | edits to migrations already on the integration branch |
| `fastapi-domain-pure` | architecture test | FastAPI, Pydantic, ORMs, HTTP clients in `src/domain` |
| `fastapi-application-framework-free` | architecture test | FastAPI, ORMs, HTTP clients in use cases |
| `fastapi-wiring-in-dependencies` | architecture test | `src.infrastructure` imported outside `dependencies.py` |
| layers | import-linter | `api → infrastructure → application → domain` |
| no `unittest.mock`, no `print`, typed functions, bandit | ruff | |

Adopting the rules in an existing project: `ruff check . --add-noqa` and
`FACTORY_BASELINE_WRITE=1 pytest tests/architecture` record today's violations. Both baselines only shrink.

</details>

### Skills and subagents

| Skill | Use it when |
|---|---|
| `create-plan` | a task touches several layers or needs more than one commit |
| `implement-plan-phase` | implement the next phase of a plan, then stop for review |
| `commit` | commit: Conventional Commits, no AI attribution, never pushes on its own |
| `create-pull-request` | open or update a PR with evidence and how it was verified |
| `review-pr` | review a branch or PR against the conventions and the 4 R's |
| `run-checks` | run the project's check commands and fix failures |
| `create-rule` | you corrected the agent: make it a rule, or a short doc if no rule can check it |
| `deterministify` | enforce the conventions a repository already has |
| `tdd`, `add-tests` | test-first development, tests for existing code |
| `new-endpoint`, `new-django-app`, `new-django-project`, `make-migration` | scaffolding for the stack |
| `security-audit` | bandit, dependency audit, hardcoded secrets |
| `factory-go` | deliver a ticket or issue with the factory and report the PR |

Subagents: `architect` (Opus), `code-review` (Sonnet), `run-checks` (Haiku). In Grok Build they inherit the model, and
the read-only ones run with `readonly: true`.

### Configuration

`factory.conf` lives in each project and belongs to you. The main delivery settings:

<details>
<summary>Delivery, acceptance, budgets and trust</summary>

| Key | Default | Meaning |
|---|---|---|
| `runner_plan` / `runner_implement` / `runner_review` / `runner_acceptance` | `claude-plan` / `claude` / `claude-review` / `claude` | runner per role, from `runners.conf` |
| `model_plan` / `model_implement` / `model_review` / `model_acceptance` | empty (CLI default) | model per role; prefer a different one for review and acceptance |
| `plan_approval` | `auto` | `auto`: high risk waits · `human`: every plan waits · `off` |
| `review` / `pr` | `on` / `on` | reviewer step / push and open a PR |
| `max_attempts` / `max_review_cycles` | `3` / `2` | feedback rounds per phase / per review |
| `test_files` | empty | command to run given test files, e.g. `pytest -q {files}`; enables red check and acceptance |
| `require_tests` | `on` | a change without tests goes back to the implementer |
| `jira_site` / `runner_ticket` | empty / `claude-ticket` | where tickets are read, and the agent that reads them (read-only) |
| `branch_pattern` / `commit_suffix` | ticket default / `[{key}]` | branch name and commit suffix of ticket deliveries |
| `plan_in_repo` | `off` | `off`: the plan goes into the PR description, not into the code |
| `risk_keywords` | security, permission, payment... | words in the task that make the plan high risk |
| `review_polish` | `on` | one round to fix the reviewer's should-fix remarks |
| `sandbox` | `off` | `on`: OS sandbox for the agents' commands (see Installation) |
| `sandbox_domains` | empty | domains the agents' commands may reach, e.g. `pypi.org` |
| `acceptance` | `auto` | sealed tests when the task has acceptance criteria or the plan risk is high · `on` · `off` |
| `max_feature_cost_usd` / `max_feature_minutes` / `daily_cost_usd` | `10` / `90` / `30` | budgets, checked before every agent call |
| `automerge` | `off` | `dev`: merge into the integration branch when trust is earned |
| `risky_paths` | empty | globs a human must always merge, e.g. `*/migrations/*,*/auth/*` |
| `trust_window` / `trust_min_deliveries` / `trust_first_pass_rate` | `10` / `5` / `0.7` | what earns trust |
| `ci_wait` / `ci_timeout` / `merge_method` | `on` / `1800` / `merge` | a PR without CI checks is never merged |

Runner commands live in `runners.conf`. Override them in `~/.factory/runners.conf` or `.factory/runners.conf`.

</details>

## Roadmap

- [x] Base: managed `AGENTS.md`, skills and subagents for Claude Code and Grok Build, hooks and shell guard (0.1.0)
- [x] Deterministic conventions: shared ruff config, architecture tests, shrink-only baselines (0.2.0)
- [x] Headless delivery: `factory go` from task to pull request (0.3.0)
- [x] Trust: sealed acceptance, budgets, delivery stats and a trust gate for automerge into `dev` (0.4.0)
- [x] Unattended from a ticket: `--ticket` (Jira) and `--issue` (GitHub), deterministic risk, plan out of the
      repository, review polish, human decisions in the PR, `factory demo` and the `factory-go` skill (0.5.0)
- [x] Hardening from real runs: sealed acceptance for high-risk plans, the implementer kept in its worktree, `e2e`
      in verification, atomic state with one process per delivery, `init` proposes the commands, optional agent
      sandbox (0.6.0, 0.7.x)
- [ ] **A container per delivery**: the agent, the checks and the tests run in a hardened container built from the
      project, with its own services (database, cache) from a compose file and no access to the host
- [ ] **GitHub triggers**: a label on an issue starts the delivery, `/approve` resumes a plan waiting for review,
      and the factory reports its progress on the issue. Only labels from allowed users count
- [ ] **`factory serve`**: one process on a dedicated server that watches GitHub (outbound only, no open ports),
      runs a queue of deliveries in parallel with dependencies, and shows a dashboard to follow them and approve
      plans
- [ ] Security of the server: defense in depth, least-privilege tokens, no inbound ports (details in the roadmap)
- [x] Verify the Grok Build runner end to end
- [ ] Shared ESLint config for the frontend and a Django-DDD stack
- [ ] Codex support

Details in [`docs/roadmap.md`](docs/roadmap.md).

## Contributing

This is a personal kit, but issues and ideas are welcome. To work on it:

```bash
python3 -m unittest discover -s tests   # init, sync, check, install, hooks, guard and 46 factory go scenarios
# red/green proof of every rule (needs a python with pytest and ruff):
FACTORY_TEST_PYTHON=<PATH_TO_PYTHON_WITH_PYTEST_AND_RUFF> python3 -m unittest discover -s tests
```

- `bin/factory` uses only the Python standard library. Keep it that way.
- The `factory go` tests use scripted agents and a fake `gh` (`tests/fakes/`): no tokens are spent.
- Commits follow Conventional Commits. The repo uses `template/.githooks` as its hooks path, so AI attribution
  lines are rejected here too.
- Pull requests run [TestProctor](https://github.com/testproctor/testproctor) so a green suite cannot land if the
  tests were weakened.

## License

[MIT](LICENSE) © 2026 Fabián Falón
