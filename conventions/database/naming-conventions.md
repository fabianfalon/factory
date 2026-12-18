# Database Naming Conventions

## Convention

Table names are plural snake_case. Column names are singular snake_case. Foreign keys follow the pattern `<referenced_table_singular>_id`. No abbreviations.

## Why

Consistent naming eliminates guessing when writing queries or migrations. Abbreviations create ambiguity over time as team members change.

## Good example

```sql
-- Table: plural, snake_case
CREATE TABLE user_profiles (
    id          BIGSERIAL PRIMARY KEY,
    user_id     BIGINT NOT NULL REFERENCES users(id),
    full_name   TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

```python
# Django model — Django handles plural table name automatically
class UserProfile(models.Model):
    user = models.ForeignKey("users.User", on_delete=models.CASCADE)
    full_name = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
```

## Bad example

```sql
-- Avoid: singular table, abbreviated column, ambiguous FK
CREATE TABLE usr_prof (
    id      SERIAL PRIMARY KEY,
    uid     INT REFERENCES usr(id),   -- ambiguous abbreviation
    fname   VARCHAR(255),             -- varchar instead of text, abbreviated name
    ts      TIMESTAMP                 -- what is "ts"?
);
```

## Rules

| Element | Convention | Example |
|---|---|---|
| Table | plural snake_case | `order_items` |
| Column | singular snake_case | `created_at` |
| Foreign key | `<table_singular>_id` | `order_id` |
| Index | `ix_<table>_<column>` | `ix_users_email` |
| Unique constraint | `uq_<table>_<column>` | `uq_users_email` |
| Primary key | `pk_<table>` | `pk_users` |

## Real-world example

A join table between `users` and `organizations` should be named `user_organizations`, with columns `user_id` and `organization_id`.

## Enforcement

**Not enforced**: Django derives table and column names from the models; checking index and constraint names needs a migration linter that is not in the kit yet. Review migrations.

## Related

- [Migration Conventions](./migration-conventions.md)
