### FastAPI (DDD)

- Read `docs/conventions/backend/fastapi-ddd-structure.md` before creating or modifying anything.
- Four layers: `api → infrastructure → application → domain`, enforced by import-linter (the `arch_check` command).
- Endpoints are thin: validate with Pydantic, delegate to one use case class per operation in `src/application/`.
- Use cases depend on domain ports (`Protocol`), never on infrastructure, FastAPI or an ORM.
- The domain has zero framework dependencies. Only `src/api/v1/dependencies.py` imports `src.infrastructure`.
- Architecture rules run in `tests/architecture/`. A rule failure message says what to do instead.
