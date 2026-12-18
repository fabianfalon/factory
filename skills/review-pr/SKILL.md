---
name: review-pr
description: Review the current branch or a PR against the project conventions and the 4 R's (risk, readability, reliability, resilience), and report findings by severity. Use when the user asks for a review before merging.
---

# Review a PR

## Get the change

- Branch: `git diff <base>...HEAD` and `git log <base>..HEAD --oneline`, where `<base>` is the integration branch
  from `AGENTS.md`, or `main`.
- PR number: `gh pr diff <n>` and `gh pr view <n>`.
- On the base branch itself: ask which branch or PR to review.

For a large diff, delegate the review to the `code-review` subagent and focus on its findings.

## Check, in order

1. **Commits**: `docs/conventions/workflow/conventional-commits.md`. No AI attribution lines.
2. **Security**: `docs/conventions/security/owasp-top10.md` on the changed code. Ownership checks on IDs that come
   from the user, input validated at the boundary, no secrets, parameterized SQL.
3. **Architecture**: the structure doc of the area (`backend/django-app-structure.md`,
   `backend/fastapi-ddd-structure.md`, `frontend/vue-best-practices.md`).
4. **API**: `backend/api-design.md` when endpoints change.
5. **Database**: `database/` docs when migrations change. Reversible? Safe on large tables?
6. **Tests**: `testing/pytest-conventions.md`. Do new tests fail without the change? Do they test behavior?

Then the 4 R's, each one with a finding or an explicit "OK":

- **Risk**: can it break production or open a hole? Backward-incompatible changes, unsafe migrations, destructive
  operations without guards, no rollback path.
- **Readability**: will the next person understand it? Names, size of functions, duplication, comments that explain
  the what.
- **Reliability**: does it work and do we know it? Useful tests, error paths, timeouts on outbound calls,
  pagination, explicit types.
- **Resilience**: what happens when a dependency fails? Bounded retries with backoff, idempotency, partial failures.

## Report

```
## Review

### OK
- <what passed, including each R>

### Must fix
- [CRITICAL] <problem and expected fix> - <file>:<line>

### Should fix
- [WARNING] <problem and expected fix> - <file>:<line>

### Suggestions
- <optional improvement>

Verdict: APPROVED | APPROVED WITH SUGGESTIONS | CHANGES REQUIRED
```

When the factory asks for a final `VERDICT:` line, end with exactly that line (`PASS`, `FAIL` or `NEEDS_HUMAN`). The verdict above is for a review a person reads.

- CRITICAL: security hole, broken layer boundary, missing auth or ownership check, data loss.
- WARNING: convention violation, missing test, wrong status code.
- Be specific: file, line and what the fix should be. Do not rewrite the code in the review.
- When you cannot decide without more context, say so. A review with no findings is a valid result.
- When the same convention shows up twice, propose `/create-rule` for it.
