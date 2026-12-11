# Performance pages on a server

Parts of the performance cookbook were written for an embedded library. Read it
with these notes.

| Page | Applies to a server |
|---|---|
| `cookbook/performance/my_workload_is_slow.md` | yes, as a checklist; it does not cover inverted index plans, so add the serenedb-search plan markers |
| `cookbook/performance/environment.md` | the file descriptor and memory map limits apply; the musl, macOS and Windows parts do not, since release binaries are Linux only |
| `cookbook/performance/how_to_tune_workloads.md` | the threads and spilling advice applies; the connection and version notes are for the embedded library |
| `cookbook/performance/oom.md` | yes |
| `cookbook/performance/join_operations.md` | yes |
| `cookbook/performance/schema.md` | yes: keys slow every load and update. Add them after a load of many transactions, and before one large `COPY` |
| `cookbook/performance/indexing.md` | yes |
| `cookbook/performance/file_formats.md` | yes |
| `cookbook/performance/profiling.md` | yes, but its sample output uses an older plan layout |
| `cookbook/meta/explain.md` | yes |

Before any `SET` a page recommends, check its scope on a server:
`memory_limit` is global only, and a plain `SET` of
`preserve_insertion_order` changes every session. Use `SET SESSION` or
`SET LOCAL` where the option allows it, and ask before changing a shared
server. `sql/statements/set/index.md#scopes`
