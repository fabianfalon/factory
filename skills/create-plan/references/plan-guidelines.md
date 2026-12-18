# Plan guidelines

## Sections

1. **Goal**: 1-3 sentences.
2. **Context**: the files, folders and docs that matter, as links to the repository. Name the convention docs from
   `docs/conventions/` that apply.
3. **Contracts**: only the types that change in this task:
   - application services / use cases and their method signatures;
   - HTTP endpoints: method, path, request and response shapes, status codes;
   - domain events and their attributes;
   - database tables and columns, and the migrations;
   - test suites and the test cases inside each;
   - text shown to end users (UI, emails).
4. **Phases**: each one with a short description and a checklist of to-do actions.
5. **Next step**: one sentence naming the next phase to implement.

## Phases are vertical slices

A phase delivers a behavior end to end: endpoint, use case, domain, persistence and tests together. Never one layer
per phase.

- Wrong: phase 1 builds the endpoint, phase 2 the use case it calls.
- Right: phase 1 is the happy path through every layer with its tests; phase 2 adds validation and edge cases.
- Right: for "suggest courses from favorites", phase 1 is "mark as favorite", phase 2 is "suggest courses".

Rules:

- Every phase can be committed and pushed on its own: the build and the tests pass after it.
- One responsibility per phase. Adding a dependency is not mixed with the first use case.
- Phase 1 gives early feedback: something the user can run, call or see.
- Every phase ends with these two to-dos, in this order:
  1. `Run the project check command (see AGENTS.md) and fix every failure.`
  2. `STOP. Present the changes for review and propose commit messages. Do not start the next phase until the user asks.`

## Writing

- English, short sentences, no filler.
- Use `:` or `-` for clarifications, not long dashes.
- Tests are part of the contracts: name each test case the phase adds.
