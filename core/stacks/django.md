### Django

- Read `docs/conventions/backend/django-app-structure.md` before creating or modifying apps.
- One app per bounded domain under `apps/`: no catch-all `utils` apps.
- Business logic lives in `services.py`. Views are thin (serializer, one service call, response) and never query
  the ORM. Models are data definitions: no logic in `save()` or `clean()`.
- User model through `get_user_model()` or `settings.AUTH_USER_MODEL`.
- After any model change, generate the migration with `/make-migration`. Never edit a migration that is already
  on the integration branch.
- Architecture rules run in `tests/architecture/`. A rule failure message says what to do instead.
