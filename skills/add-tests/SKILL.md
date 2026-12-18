---
name: add-tests
description: Add tests to existing Python code following the project's pytest conventions. Use when the user asks to add, write or create tests for a function, class, service or endpoint.
---

Generate tests for existing code following the project's pytest conventions.

## Steps

1. Ask the user:
   - **What to test**: a file path, a function/class name, or a description (e.g. "the UserService", "the create_order endpoint")
   - **Framework**: Django app (`apps/`) or FastAPI (`src/`)?
   - **What's already tested** (optional): to avoid duplicating existing tests

2. Read `docs/conventions/testing/pytest-conventions.md` before writing any test.

3. Read the source file(s) to understand:
   - What the code does
   - What inputs it accepts and what outputs/side effects it produces
   - What error cases are possible
   - Whether it has existing tests (read the test file if it exists)

4. Identify test cases following this structure:
   - **Happy path**: normal execution with valid input
   - **Edge cases**: boundary values, empty lists, zero, None
   - **Error cases**: invalid input, missing records, permission failures, domain exceptions

   For each case, name the test: `test_<what>_<condition>_<expected>` (e.g. `test_deactivate_active_user_sets_inactive`)

5. Show the proposed test cases as a list before writing code. Ask: "Should I proceed with these?"

6. Generate the test code:

### Django (`apps/<name>/tests/test_<layer>.py`)

```python
import pytest
from tests.factories import <Model>Factory
from apps.<name>.services import <Name>Service


@pytest.mark.django_db
class Test<Name>Service:
    def test_<action>_<condition>_<expected>(self) -> None:
        # Arrange
        <model> = <Model>Factory(...)

        # Act
        result = <Name>Service().<method>(...)

        # Assert
        assert result == expected
```

Rules:

- `@pytest.mark.django_db` on the class or each test that hits the database
- Use factories — never `Model.objects.create(...)` with hardcoded values
- Use `<model>.refresh_from_db()` to assert database state after mutations
- Service fixtures go in `conftest.py` at the app's `tests/` level

### FastAPI (`tests/<layer>/test_<resource>.py`)

```python
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class Test<Operation><Resource>:
    async def test_<action>_<condition>_<expected>(self, client: AsyncClient) -> None:
        # Arrange
        payload = {...}

        # Act
        response = await client.post("/<resources>/", json=payload)

        # Assert
        assert response.status_code == 201
        assert response.json()["email"] == payload["email"]
```

Rules:
- Test use cases in isolation from HTTP (unit tests in `tests/application/`)
- Test endpoints for status codes and response shape (integration tests in `tests/api/`)
- No mocks inside test files unless absolutely necessary — prefer real objects
- If mocking is needed, use `pytest-mock`'s `mocker` fixture — never `unittest.mock` directly

7. Write the test file(s). If a test file already exists, add to it — do not overwrite.

8. Run the new tests:
```bash
pytest <path/to/test_file.py> -v
```

Report the results. If tests fail, diagnose and fix before finishing.

