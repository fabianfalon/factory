# FastAPI DDD Structure

## Convention

The codebase follows a four-layer DDD architecture enforced by import-linter. Each layer has a single responsibility and can only depend on layers below it.

```
src/api          →  HTTP interface (routers, schemas, dependencies)
src/infrastructure → Data access and external services
src/application  →  Use cases and business logic orchestration
src/domain       →  Core entities, value objects, domain exceptions
```

## Why

Enforcing layer boundaries prevents business logic from leaking into HTTP handlers, keeps the domain free of framework dependencies, and makes each layer independently testable.

## Project structure

```
src/
├── main.py                          # FastAPI app entry point, router registration
├── config.py                        # Settings via Pydantic BaseSettings
├── api/
│   └── v1/
│       ├── schemas.py               # Pydantic request/response models
│       ├── dependencies.py          # FastAPI Depends() functions
│       └── endpoints/
│           └── <resource>.py        # One module per resource
├── application/
│   └── <use_case>.py                # One class per use case
├── domain/
│   ├── <entity>.py                  # Entities and value objects
│   └── exceptions.py                # Domain exceptions
└── infrastructure/
    ├── repositories/
    │   └── <entity>_repository.py   # Repository implementations
    └── models/
        └── <entity>_model.py        # ORM/DB models
tests/
├── api/
├── application/
├── domain/
└── infrastructure/
```

## Layer rules (enforced by import-linter)

| Layer | Can import from | Cannot import from |
|---|---|---|
| `src.api` | infrastructure, application, domain | — |
| `src.infrastructure` | application, domain | api |
| `src.application` | domain | api, infrastructure |
| `src.domain` | nothing | api, infrastructure, application |

## Good example

**Endpoint** — thin, delegates immediately:

```python
# src/api/v1/endpoints/users.py
from fastapi import APIRouter, Depends, status
from src.api.v1.schemas import UserCreateSchema, UserResponse
from src.api.v1.dependencies import get_create_user_use_case
from src.application.create_user import CreateUserUseCase

router = APIRouter(prefix="/users", tags=["users"])

@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreateSchema,
    use_case: CreateUserUseCase = Depends(get_create_user_use_case),
) -> UserResponse:
    return await use_case.execute(payload)
```

**Use case** — orchestrates, depends on a domain port, never on infrastructure:

```python
# src/domain/ports.py
class UserRepository(Protocol):
    async def exists_by_email(self, email: str) -> bool: ...
    async def save(self, user: User) -> None: ...


# src/application/create_user.py
from src.domain.exceptions import EmailAlreadyExistsError
from src.domain.ports import UserRepository
from src.domain.user import User


class CreateUserUseCase:
    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    async def execute(self, email: str, password: str) -> User:
        if await self._repository.exists_by_email(email):
            raise EmailAlreadyExistsError(email)
        user = User.create(email=email, password=password)
        await self._repository.save(user)
        return user
```

The infrastructure implements the port (`src/infrastructure/repositories/user_repository.py`) and
`src/api/v1/dependencies.py` wires it. The endpoint maps the returned entity to its response schema.

**Domain entity** — no framework dependencies:

```python
# src/domain/user.py
from dataclasses import dataclass
from src.domain.exceptions import InvalidEmailError

@dataclass
class User:
    id: int | None
    email: str
    is_active: bool = True

    @classmethod
    def create(cls, email: str, password: str) -> "User":
        if "@" not in email:
            raise InvalidEmailError(email)
        return cls(id=None, email=email)
```

**Dependency wiring** — one place, no scattered instantiation:

```python
# src/api/v1/dependencies.py
from fastapi import Depends
from src.infrastructure.repositories.user_repository import UserRepository
from src.application.create_user import CreateUserUseCase

def get_user_repository() -> UserRepository:
    return UserRepository()

def get_create_user_use_case(
    repository: UserRepository = Depends(get_user_repository),
) -> CreateUserUseCase:
    return CreateUserUseCase(repository=repository)
```

## Bad example

```python
# Business logic in the endpoint — never do this
@router.post("/users/")
async def create_user(payload: UserCreateSchema, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already exists")
    user = User(**payload.model_dump())
    db.add(user)
    db.commit()
    return user
```

```python
# Infrastructure import in domain — breaks layering
# src/domain/user.py
from sqlalchemy import Column, String  # ← framework dependency in domain
```

## Real-world example

Adding a `reset_password` feature means:
1. `src/domain/` — add `PasswordResetToken` entity and validation rules
2. `src/application/` — add `RequestPasswordResetUseCase` and `ConfirmPasswordResetUseCase`
3. `src/infrastructure/` — add token persistence in `password_reset_repository.py`
4. `src/api/v1/endpoints/` — add two thin endpoints that call the use cases

No existing layer is modified except to add the new endpoint registration in `main.py`.

## Enforcement

Enforced by: import-linter · `layers` contract in `.importlinter` (the `arch_check` command)
Enforced by: `tests/architecture/test_factory_rules.py` · `fastapi-domain-pure` (no FastAPI, Pydantic, ORM, HTTP clients in `src/domain`)
Enforced by: `tests/architecture/test_factory_rules.py` · `fastapi-application-framework-free`
Enforced by: `tests/architecture/test_factory_rules.py` · `fastapi-wiring-in-dependencies`

**Not enforced**: "endpoints are thin" and "one use case class per operation" need judgment; review them.

## Related

- [API Design](./api-design.md)
- [Pytest Conventions](../testing/pytest-conventions.md)
