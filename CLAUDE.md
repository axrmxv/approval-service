# Claude Standards

Layered, reusable development standards for Claude Code. This file is always loaded; the detailed rules
live under `.claude/rules/` and load by layer.

## Map of `.claude/`

```
CLAUDE.md                 ← you are here (always loaded entry point)
.claude/
  agents/                 subagent definitions (planner, reviewers, tdd-guide, …)
  rules/
    README.md             taxonomy + how to add a language / framework
    _template/            blank canonical stubs to copy when adding a layer
    common/               stack-agnostic rules — NO frontmatter → always loaded
    python/               Python delta over common — scoped to .py / pyproject.toml
    fastapi/              FastAPI delta over Python — loads with the Python scope
```

## How the layers load

Every `.md` under `.claude/rules/` is auto-loaded by Claude Code; frontmatter decides *when*.

| Layer | Loaded when | Scope |
|-------|-------------|-------|
| `common/` | always | no frontmatter |
| `python/` | a Python file is in context | `globs: **/*.py, **/*.pyi, pyproject.toml` |
| `fastapi/` | same as Python (organizational folder) | same globs as `python/` |

Each layer is a **delta** over the one above — no rule is duplicated downward. See
[.claude/rules/README.md](.claude/rules/README.md) for the full taxonomy and the checklists for adding a
new language or framework.

> **Frontmatter:** use `globs:` with an unquoted, comma-separated list. `paths:` / quoted lists
> silently fail to load ([claude-code#17204](https://github.com/anthropics/claude-code/issues/17204)).

> **Create-time / `/compact` caveat:** scoped rules do **not** load while a new file is being *created*
> and reset after `/compact`. Non-negotiable invariants therefore live in this file and `common/`.

## Security baseline (always applies — including when creating new files)

These hold regardless of which scoped rules are loaded:

- **No hardcoded secrets.** Use environment variables / a secret manager; validate required secrets at
  startup.
- **Validate all input at system boundaries** before use; never trust external data.
- **Parameterized queries only** — never build SQL by string concatenation.
- **Escape/sanitize** any user-controlled value rendered into HTML or a shell.
- **Never leak sensitive data** in errors or logs (credentials, tokens, cookies, auth headers).

Full checklist: [.claude/rules/common/security.md](.claude/rules/common/security.md).

## Core conventions (full text in `common/`)

- **Immutability** — return new objects, never mutate in place.
  ([coding-style.md](.claude/rules/common/coding-style.md))
- **KISS / DRY / YAGNI**; small focused files (≤800 lines) and functions (≤50 lines); early returns over
  deep nesting.
- **TDD, 80% coverage minimum** — test first (RED → GREEN → refactor).
  ([testing.md](.claude/rules/common/testing.md))
- **Review before merge** — `code-reviewer` + `security-reviewer`; block on CRITICAL.
  ([code-review.md](.claude/rules/common/code-review.md))
- **Research & reuse first** — search existing code/libraries before writing new.
  ([development-workflow.md](.claude/rules/common/development-workflow.md))

## Workflow

Research & reuse → plan → TDD → code review → commit. Agents and orchestration:
[agents.md](.claude/rules/common/agents.md) (authoritative reviewer roster). Commits use
`<type>: <description>` (feat/fix/refactor/docs/test/chore/perf/ci);
[git-workflow.md](.claude/rules/common/git-workflow.md).

## Commands referenced by the rules

These appear in the rules and assume the relevant toolchain is installed in the target project:

- Python format/lint: `black`, `isort`, `ruff`
- Python types: `mypy` / `pyright`
- Python security scan: `bandit -r src/`
- Python tests + coverage: `pytest --cov=src --cov-report=term-missing`
