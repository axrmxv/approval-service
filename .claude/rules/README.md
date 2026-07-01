# Rules

Layered, auto-loaded development standards. Every `.md` under `.claude/rules/` is loaded by Claude
Code automatically; YAML frontmatter decides *when*.

## Taxonomy

| Layer | Folder | Frontmatter | Loaded when |
|-------|--------|-------------|-------------|
| Common | `common/` | **none** | Always |
| Language | `<language>/` (e.g. `python/`) | `globs:` by extension | A matching source file is in context |
| Framework | `<framework>/` (e.g. `fastapi/`) | own `globs:` | Its scope matches (see below) |

**Layering = deltas, no duplication.** Each layer adds only what the layer above does not already say:

```
common/        ← general-everywhere (always on)
  └─ <language>/   ← language delta over common
       └─ <framework>/ ← framework delta over the language
```

If a rule is general for a language, it lives in `<language>/`, not copied into each framework.
If it is general everywhere, it lives in `common/`.

### Frontmatter format (IMPORTANT)

Use **`globs:`** with a **comma-separated, UNQUOTED** list; `common/` files have **no** frontmatter
(always loaded):

```yaml
---
globs: **/*.py, **/*.pyi, pyproject.toml
---
```

> `paths:` / quoted YAML lists are documented to silently fail to load
> ([claude-code#17204](https://github.com/anthropics/claude-code/issues/17204)) — stick to `globs:`.

### Create-time / `/compact` caveat

Scoped rules do **not** load while Claude *creates* a new file (nothing matching is in context yet) and
are dropped after `/compact`. Keep non-negotiable, create-time invariants (security baseline, hard
constraints) in the always-loaded layer — `common/` or the root `CLAUDE.md`. Scoped layers should hold
only *additive* guidance.

## Canonical file set

A menu, not a mandate. Include a topic file in a layer **only if that layer has a real delta** for it:

`coding-style.md` · `patterns.md` · `security.md` · `testing.md` · `hooks.md`

Process/orchestration topics (`agents`, `code-review`, `development-workflow`, `git-workflow`,
`performance`) are `common/`-only. Blank stubs for the canonical set live in [`_template/`](_template/).

## How to add a language

1. Create `.claude/rules/<language>/`.
2. Copy the relevant files from `_template/` (only the topics where the language differs from `common/`).
3. Set `globs:` to the language's source extensions + manifest, e.g.
   - TypeScript → `globs: **/*.ts, **/*.tsx, tsconfig.json`
   - Go → `globs: **/*.go, go.mod`
4. Write **only the delta** over `common/`; link back with `> Extends [common/<topic>.md](...)`.
5. If you find yourself repeating a rule across languages, push it up into `common/`.

## How to add a framework

1. Create `.claude/rules/<framework>/`.
2. Copy the needed `_template/` files; link `> Extends [<language>/<topic>.md](...)`.
3. Choose a scope:
   - **Path-based** (targeted) — scope by project layout, e.g.
     `globs: **/routers/**/*.py, **/api/**/*.py, **/main.py`. Needs a predictable repo layout.
   - **Organizational** (current `fastapi/`) — reuse the language globs so the rules load alongside the
     language layer. Predictable, but always on for that language.
4. Write **only the delta** over the language layer. If a rule is general for the language, move it into
   `<language>/` instead of the framework folder.
