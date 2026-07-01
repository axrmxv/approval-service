---
globs: <patterns>
---
# <Layer> Security

> Extends [common/security.md](../common/security.md). Delta only.
>
> NOTE: scoped security rules do NOT load when Claude *creates* a new file and are dropped after
> `/compact`. Keep non-negotiable, create-time invariants in the always-loaded layer (common/ or
> CLAUDE.md); put only additive tooling/config here (scanners, framework auth specifics).

## <Topic>

<Additive, layer-specific security controls.>
