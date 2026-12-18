# Django App Structure

## Convention

Apps live in `apps/`, one per bounded domain. Configuration lives in `config/`. Inside an app, business logic
lives in `services.py`; views are thin HTTP adapters and models are data definitions.

## Why

When logic lives in views or models it gets copied between endpoints, hidden in `save()` side effects, and is only
testable through HTTP. Services are plain functions: callable from views, commands and tasks, and testable alone.

## Project structure

```
backend/
├── apps/
│   ├── common/                 # BaseModel, exceptions, exception handler, pagination, auth
│   └── users/                  # One folder per domain
│       ├── apps.py
│       ├── models.py           # Data definitions only
│       ├── services.py         # Business logic (may become a services/ package)
│       ├── serializers.py      # Request validation and response shape (DRF)
│       ├── views.py            # Thin: validate, call one service, serialize
│       ├── urls.py
│       ├── admin.py
│       ├── migrations/
│       └── tests/
├── config/
│   ├── settings/               # base.py, local.py, production.py, test.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── tests/factories.py          # factory_boy factories shared by every app
├── manage.py
└── pytest.ini                  # DJANGO_SETTINGS_MODULE = config.settings.test
```

## Layer responsibilities inside an app

| File | Responsibility | Never |
|---|---|---|
| `models.py` | fields, constraints, managers, `__str__` | override `save()` / `clean()` with logic |
| `services.py` | business rules, queries, transactions; raise domain exceptions | import `rest_framework` or `django.http` |
| `serializers.py` | validate input, shape output | `fields = "__all__"` |
| `views.py` | validate with a serializer, call one service, serialize, return | query the ORM (`.objects`) |
| `admin.py` | admin registration | |

Use `get_user_model()` or `settings.AUTH_USER_MODEL` for the user model, never another app's `User` class.
Register apps with their dotted path: `"apps.billing"`.

## Good example

```python
# apps/users/services.py
def deactivate_user(user_id: UUID) -> User:
    user = get_user_model().objects.filter(pk=user_id).first()
    if user is None:
        raise NotFoundError("User not found", code="user_not_found")
    user.is_active = False
    user.save(update_fields=["is_active"])
    return user


# apps/users/views.py
class UserDeactivateView(APIView):
    def post(self, request: Request, user_id: UUID) -> Response:
        services.deactivate_user(user_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
```

## Bad example

```python
# Logic hidden in the model, query in the view
class User(models.Model):
    def save(self, *args, **kwargs) -> None:
        super().save(*args, **kwargs)
        send_welcome_email(self)  # side effect on every save


class UserDeactivateView(APIView):
    def post(self, request: Request, user_id: UUID) -> Response:
        user = User.objects.get(pk=user_id)  # ORM in the view
        ...
```

## Adding a new app

Use the `/new-django-app` skill. By hand: create `apps/<name>/` with `apps.py`, `models.py`, `services.py`,
`migrations/__init__.py` and `tests/`; register `"apps.<name>"`; include its `urls.py` in `config/urls.py`.

## Enforcement

Enforced by: `tests/architecture/test_factory_rules.py` · `django-models-data-only` (no `save()`/`clean()` overrides in models)
Enforced by: `tests/architecture/test_factory_rules.py` · `django-views-without-orm`
Enforced by: `tests/architecture/test_factory_rules.py` · `django-services-without-http`
Enforced by: `tests/architecture/test_factory_rules.py` · `django-serializers-explicit-fields`
Enforced by: `tests/architecture/test_factory_rules.py` · `django-user-model-indirection` and ruff `TID251` (`django.contrib.auth.models.User`)

**Not enforced**: "one app per bounded domain" and "services hold the business rules" need judgment; review them.

## Related

- [Naming Conventions](../database/naming-conventions.md)
- [Migration Conventions](../database/migration-conventions.md)
- [API Design](./api-design.md)
