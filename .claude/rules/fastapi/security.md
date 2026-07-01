---
globs: **/*.py, **/*.pyi, pyproject.toml
---
# FastAPI Security

> Extends [python/security.md](../python/security.md) and [common/security.md](../common/security.md).
> FastAPI-specific, additive controls.

## Response Models

- Never include passwords, password hashes, access tokens, refresh tokens, or internal auth state in
  response models.

## CORS

- Keep CORS origins environment-specific.
- Do not combine wildcard origins with credentialed CORS.

## Authentication

- Validate JWT expiry, issuer, audience, and algorithm.
- Rate-limit auth and write-heavy endpoints.

## Logging

- Redact credentials, cookies, authorization headers, and tokens from logs.
