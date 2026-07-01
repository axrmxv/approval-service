---
globs: **/*.py, **/*.pyi, pyproject.toml
---
# FastAPI Testing

> Extends [python/testing.md](../python/testing.md). FastAPI-specific test conventions.

## Dependency Overrides

- Override the exact dependency used by `Depends`.
- Clear `app.dependency_overrides` after tests.

## Clients

- Prefer async test clients for async applications.
