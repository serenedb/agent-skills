# Performance pages on a server

The performance cookbook comes from DuckDB and was written for an embedded
library. Read it with these notes.

| Page | Applies to a server |
|---|---|
| `cookbook/performance/my_workload_is_slow.md` | yes, as a checklist; it does not cover inverted index plans, so add the serenedb-search plan markers |
| `cookbook/performance/environment.md` | the file descriptor and memory map limits apply; the Windows, musl and in-memory parts do not |
| `cookbook/performance/how_to_tune_workloads.md` | the threads and spilling advice applies; connection reuse and version notes are for the embedded library |
| `cookbook/performance/oom.md` | yes; `memory_limit` takes an absolute size, not a percentage |
| `cookbook/performance/join_operations.md` | yes |
| `cookbook/performance/schema.md` | yes: constraints slow loads and do not speed up joins |
| `cookbook/performance/indexing.md` | the ART parts apply; the DETACH and ATTACH advice does not |
| `cookbook/performance/file_formats.md` | yes |
| `cookbook/performance/profiling.md` | yes, but its sample output uses an older plan layout |
| `cookbook/meta/explain.md` | yes |

Before any `SET` a page recommends, check its scope on a server:
`threads` and `memory_limit` are global only, and a plain `SET` of
`preserve_insertion_order` changes every session. Use `SET SESSION` or
`SET LOCAL` where the option allows it, and ask before changing a shared
server. `sql/statements/set/index.md#scopes`
