# Performance pages on a server

Parts of the performance cookbook were written for an embedded library. Read it
with these notes.

| Page | Applies to a server |
|---|---|
| `analytics/performance/index.md` | yes, as a checklist; it does not cover inverted index plans, so add the serenedb-search plan markers |
| `analytics/performance/memory.md` | the file descriptor and memory map limits apply; the musl, macOS and Windows parts do not, since release binaries are Linux only |
| `analytics/performance/index.md` | the threads and spilling advice applies; the connection and version notes are for the embedded library |
| `analytics/performance/memory.md` | yes |
| `analytics/performance/index.md` | yes |
| `analytics/performance/schema-and-indexes.md` | yes: keys slow every load and update. Add them after a load of many transactions, and before one large `COPY` |
| `analytics/performance/schema-and-indexes.md` | yes |
| `analytics/performance/file-formats.md` | yes |
| `analytics/performance/query-plans.md` | yes, but its sample output uses an older plan layout |
| `analytics/performance/query-plans.md` | yes |

Before any `SET` a page recommends, check its scope on a server:
`memory_limit` is global only, and a plain `SET` of
`preserve_insertion_order` changes every session. Use `SET SESSION` or
`SET LOCAL` where the option allows it, and ask before changing a shared
server. `reference/sql/statements/set.md#scopes`
