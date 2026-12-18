---
name: make-migration
description: Detect Django model changes and generate the migration with a conventional name. Use after a Django model is created or modified.
---

Detect model changes and generate Django migrations.

Steps:
1. Run `python manage.py migrate --check` to detect unapplied migrations
2. Run `python manage.py makemigrations --check --dry-run` to detect unmigrated model changes
3. If there are changes, read `docs/conventions/database/migration-conventions.md` for the naming convention, then ask the user to confirm the migration name
4. Run `python manage.py makemigrations --name <confirmed_name>`
5. Show the generated migration file content
6. Remind the user to review the migration for reversibility — if it has no `backwards` function, ask if that is intentional

Do not run `migrate` — only generate the migration file.
