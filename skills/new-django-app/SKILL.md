---
name: new-django-app
description: Scaffold a new Django app with the project's app structure. Use when the user wants a new Django app, domain or bounded context.
---

Scaffold a new Django app following the project's app structure conventions.

## Steps

1. Ask the user:
   - **App name** (e.g. `billing`, `notifications`, `inventory`) — singular or plural as fits the domain, snake_case
   - **What domain this app owns** in one sentence
   - **Main model(s)** this app will have (just names, e.g. `Invoice`, `LineItem`)

2. Read `docs/conventions/backend/django-app-structure.md` before generating anything.

3. Generate the following structure (show before writing):

```
apps/<name>/
├── __init__.py
├── apps.py
├── models.py
├── serializers.py
├── views.py
├── urls.py
├── admin.py
├── exceptions.py
├── migrations/
│   └── __init__.py
└── tests/
    ├── __init__.py
    ├── test_models.py
    └── test_views.py
```

### `apps/<name>/apps.py`

```python
from django.apps import AppConfig

class <Name>Config(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.<name>"
```

### `apps/<name>/models.py`

- Skeleton model(s) for each model the user named
- `created_at` and `updated_at` fields with `auto_now_add` / `auto_now`
- `__str__` method
- No business logic — data definition only
- Follow `docs/conventions/database/naming-conventions.md` for field and table names

### `apps/<name>/serializers.py`

- `<Model>Serializer` using DRF `ModelSerializer`
- Explicit `fields` list — never `fields = "__all__"`

### `apps/<name>/views.py`

- Thin `APIView` or `ViewSet` skeletons
- Delegates to service immediately — no logic in the view

### `apps/<name>/urls.py`

- `urlpatterns` list with router or path() definitions

### `apps/<name>/admin.py`

- `@admin.register(<Model>)` for each model with at least `list_display`

### `apps/<name>/exceptions.py`

- `<Model>NotFoundError(Exception)` as a starting point

### `apps/<name>/tests/test_models.py`

- Placeholder test class with one example test

### `apps/<name>/tests/test_views.py`

- Placeholder test class for HTTP layer

4. Show all files. Ask: "Should I write these files now?"

5. If yes, write all files. Then show the manual steps the developer must do:

```
Manual steps required:
1. Add "apps.<name>" to INSTALLED_APPS in config/settings.py
2. Add URL include in config/urls.py:
   path("<names>/", include("apps.<name>.urls")),
3. Run: python manage.py makemigrations <name>
```

