---
type: object
cluster: {cluster}
universe: live
status: stub
entity: {path to the owning file}
---

# {Name}

{One sentence. If the product word and the file/type name differ, say both.}

## Why this shape

{The load-bearing why, not a field tour.}

## Shape

- {keys, constraints, or owning files}

Citations: `{path}:{line}`

## Connected to

Document each relationship from this object's perspective. Use the relationship type that matches what is actually true; do not infer ownership, information flow, or execution order from another relationship.

- **owns:** {objects or files this object is authoritative for}
- **owned-by:** {the canonical owner of this object}
- **joins:** {objects connected through a shared key, interface, or boundary}
- **reads-from:** {objects or artifacts whose information this object consumes}
- **writes-to:** {objects or artifacts this object produces or updates}
- **depends-on:** {required capabilities, objects, or conditions; explain what becomes unavailable if the dependency is absent}
- **looks-like-but-is-not:** {similar objects that must not be conflated}

Use only applicable relationship types. Remove unused fields rather than leaving empty placeholders. Link to exact paths or named objects.

## If you change this

- **Hits:** {objects, files, consumers, or processes affected; explain how}
- **Does not hit:** {nearby objects or processes that remain unaffected}
- **Required follow-up:** {references, contracts, checks, or consumers that must be updated or revalidated}

Describe information and change-impact consequences separately from execution order. State an execution dependency only when one object or process genuinely must finish before another can begin.

## Surfaces

| Surface | Role |
|---|---|
| {who} | {reads / writes / none} |

## See

- Source: `{path}`