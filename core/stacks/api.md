### HTTP APIs

- Read `docs/conventions/backend/api-design.md` before creating or modifying any endpoint.
- Plural resource nouns, accurate status codes, every list endpoint is paginated.
- All errors use the shape `{ "error": { "code", "message", "detail" } }`.
- Anything touching auth, permissions, user input or sensitive data: read `docs/conventions/security/owasp-top10.md`.
