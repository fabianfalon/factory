# Migration Conventions

## Convention

Migrations are immutable once applied to any environment. New changes always go in new migration files. Migrations must be reversible unless data loss is intentional and documented.

## Why

Editing applied migrations causes state divergence between environments and breaks rollback capability. Irreversible migrations without documentation make incident recovery harder.

## Good example

```python
# New migration for a new change
# 0023_add_user_phone_number.py

from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("accounts", "0022_user_add_verified_at")]

    operations = [
        migrations.AddField(
            model_name="user",
            name="phone_number",
            field=models.TextField(null=True, blank=True),
        )
    ]
```

Reversible data migration:

```python
def forwards(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    User.objects.filter(phone_number="").update(phone_number=None)

def backwards(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    User.objects.filter(phone_number=None).update(phone_number="")

class Migration(migrations.Migration):
    operations = [migrations.RunPython(forwards, backwards)]
```

## Bad example

```python
# Editing an existing migration — never do this
# 0022_user_add_verified_at.py  ← already applied in staging

class Migration(migrations.Migration):
    operations = [
        migrations.AddField(...),
        migrations.AddField(  # ← added after the fact
            model_name="user",
            name="phone_number",
            ...
        ),
    ]
```

## Rules

- Name migrations with the pattern `<sequence>_<action>_<model>_<field>` — e.g. `0023_add_user_phone_number`, never `0023_auto_20240301`
- Always include a `backwards` function unless the operation is truly irreversible
- If irreversible, add a comment explaining why: `# Irreversible: data deleted intentionally per GDPR request`
- Run `python manage.py migrate --check` in CI to catch unapplied migrations

## Real-world example

Adding a `NOT NULL` column requires two migrations: one to add the column as nullable, one to backfill data, and optionally a third to add the `NOT NULL` constraint after backfill.

## Enforcement

Enforced by: `.githooks/pre-push` (refuses changes to migrations that exist on the integration branch)
Enforced by: `tests/architecture/test_factory_rules.py` · `django-migrations-named` (no `NNNN_auto_*` names)
Enforced by: `tests/architecture/test_factory_rules.py` · `django-migrations-reversible` (`RunPython`/`RunSQL` need a reverse or `# Irreversible: <why>`)
Enforced by: `python manage.py makemigrations --check --dry-run` in the `check` command (no model change without migration)

## Related

- [Naming Conventions](./naming-conventions.md)
