---
name: deterministify
description: Turn the conventions a repository already has (written docs first, then patterns only the code shows) into deterministic rules with baselines. Use when the user wants the existing conventions of a repository, or of one area, enforced by tools.
disable-model-invocation: true
argument-hint: "[docs | patterns] [path ...]"
---

# Deterministify

`/create-rule` handles one convention. This skill handles all of them in a repository or an area, with the same
mechanism ladder, baseline and red/green proof. Read the `create-rule` skill (steps 2 to 6) first: every rule
here follows it.

Start from what the kit already enforces (see "What the kit already gives you" in `create-rule`): the docs in
`docs/conventions/` end with `Enforced by:` lines. `factory check` lists the docs that are still prose only.

## Modes

- `docs`: only written conventions (`AGENTS.md`, `docs/conventions/`, ADRs).
- `patterns`: only conventions the code shows: a job done in two ways (an old and a current one).
- No mode: `docs` first, then `patterns`.
- A path narrows the run: a doc or folder of docs, or an area of code.

## Principles

- **Written first.** A written convention is a decision already taken: enforce it without asking. A mined pattern
  is evidence: the user confirms which way is current when there is doubt.
- **Exact or skip.** Enforce only what a rule covers fully and without false positives. Effort is no reason to
  skip; needing to guess is.
- **Baseline.** New code must follow the rule; existing violations are listed and the list only shrinks.
- **Red, then green.** A rule counts after you saw it fail on a violation and saw the repository pass.

## Steps

1. **Survey the tooling** (create-rule step 2).
2. **Collect conventions.**
   - Written: list each statement that code can check (imports, layers, naming, forbidden calls, file placement,
     return types). Skip what needs judgment.
   - Patterns: find jobs done in more than one way (two HTTP clients, two ways to get the user model, two test
     styles). Use `git log` to tell old from current: the way recent commits use is usually current.
   - Skip what a working rule already enforces.
3. **Choose a mechanism** per convention (create-rule step 3). One rule per convention, with its own message and
   baseline. Install nothing yet.
4. **Ask once.** One message with only what the repository cannot answer: new dependencies to install,
   contradicting docs, and patterns with no clear current way. Enforce everything else without waiting.
5. **Write and prove each rule** (create-rule steps 4 and 5).
6. **Commit** one commit per convention with `/commit`; shared tooling first, in its own commit. Next to each
   written statement add `Enforced by: <tool> · <rule>`. Push nothing.
7. **Report** one line per rule: the convention, written or mined, the rule and its baseline size. Say where you
   enforced less than the doc states, and list the patterns with no clear winner. Then offer to write docs for
   the mined conventions that have none.

With dozens of conventions, build the shared pieces first (where rule tests live, the baseline mechanism), then
split the rest by area into subagents that own separate files.
