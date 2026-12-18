---
name: new-endpoint
description: Scaffold a FastAPI endpoint across the four DDD layers (schema, endpoint, use case, domain, repository, wiring). Use when the user wants a new API route, operation or resource in a FastAPI backend.
---

Scaffold a complete FastAPI endpoint following the four-layer DDD structure.

## Steps

1. Ask the user:
   - **Resource name** (e.g. `order`, `invoice`, `product`) — singular, lowercase
   - **Operation** (e.g. `create`, `get`, `list`, `update`, `delete`, or a custom action like `cancel`, `approve`)
   - **HTTP method and path** (e.g. `POST /orders/`, `GET /orders/{order_id}`)
   - **What the use case does** in one sentence (this becomes the use case docstring and the commit body)

2. Read `docs/conventions/backend/fastapi-ddd-structure.md` to confirm layer rules before generating anything.

3. Generate the following files (show each before writing):

### `src/api/v1/schemas.py` (add to existing file or create)

- `<Resource><Operation>Schema` for the request body (if applicable)
- `<Resource>Response` for the response (if it doesn't already exist)
- All fields explicitly typed — no `Any`
- Use `model_config = ConfigDict(from_attributes=True)` if mapping from ORM

### `src/api/v1/endpoints/<resource>.py` (create or add to existing)

- Router with `prefix="/<resources>"` and `tags=["<resources>"]`
- Endpoint function: thin — validate input, call use case, return response
- Correct HTTP status code (201 for create, 200 for get/update, 204 for delete)
- Use case injected via `Depends(get_<operation>_<resource>_use_case)`

### `src/application/<operation>_<resource>.py`

- Class `<Operation><Resource>UseCase`
- Constructor receives repository (or other infra deps) via `__init__`
- Single `async def execute(...)` method
- Owns the business logic: validation, domain calls, persistence
- No FastAPI or SQLAlchemy imports — only domain and repository interfaces

### `src/domain/<resource>.py` (create or extend if exists)

- Dataclass entity with no framework dependencies
- Factory classmethod `create(...)` that validates invariants
- Domain exception if a new one is needed: add to `src/domain/exceptions.py`

### `src/infrastructure/repositories/<resource>_repository.py` (create or extend)

- Class `<Resource>Repository`
- Methods needed by the use case (e.g. `save`, `get_by_id`, `exists_by_email`)
- SQLAlchemy or asyncpg queries here — never in use cases or domain

### `src/api/v1/dependencies.py` (add new functions)

- `get_<resource>_repository()` — returns repository instance
- `get_<operation>_<resource>_use_case(repo = Depends(...))` — wires the use case

4. After showing all files, ask: "Should I write these files now?"

5. If yes, write all files. Then:
   - Remind the user to register the router in `src/main.py` if it's a new resource
   - Run the `arch_check` project command to verify no layer boundary violations
   - Run `/run-checks` to validate linting and tests pass

## Rules

- If the resource already has files, extend them — do not create duplicates
