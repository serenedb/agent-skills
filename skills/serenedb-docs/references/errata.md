# Errata: pages that are wrong today

Each row names a page, quotes what it says and gives what the server does
instead. Every row is checked against the serened build the skills target:
when a page stops containing the quoted text, the check fails and the row
must go, because the page was fixed.

When a page you rely on appears here, follow the right-hand column and tell
the user the page is out of date.

| Page | The page says | True on the server |
|---|---|---|
| `sql/indexes/inverted/vector-search.md` | "The same query against the base table returns exact distances from a full scan" | The base-table kNN uses the vector index and returns the same approximate neighbours. `SET sdb_ann_force_exact = true` returns exact ones. |
| `sql/indexes/inverted/index.md` | "against the base table still answers, but from a full scan of the table" | The base-table kNN uses the vector index, with approximate results. |
| `sql/functions/search/term-dictionary.md` | "Point one at a base table or any other relation" | `ts_dict_*` over a base table work when an inverted index covers the column. |
| `sql/functions/docs.md` | "A role without a password only works from the local machine." | Only `postgres` logs in without a password, and only from the local machine. Any other role without one gets 401. |
| `compatibility/core-sql-compatibility.md` | "identifiers are case-insensitive everywhere, even when quoted" | `serenedb shell` treats quoted identifiers as case-sensitive, like a server session. |
| `clients/serened-shell.md` | "roles and privileges, search, jobs" | Search works in `serenedb shell`: inverted indexes and `@@` run locally. |
| `data_import_and_export/opentelemetry.md` | "a role without `INSERT` on a table the export writes to answers `403`" | Only a role that can still read the table gets 403. A role with no privileges on it gets 503 with `the OpenTelemetry schema is missing`, which clients retry. |

An older release ships older pages, and its known mistakes are listed under
Older releases below.

## Gaps with no page to quote

- `serenedb psql` runs SQL in a client-side engine attached to the server:
  its plans show `POSTGRES_SCAN` and `@@` fails there. Validate on the server.
- `check_sql` reports Valid for statements that fail at run time, such as `@@`
  in a select list or a CASE. Read the plan, not only the verdict.
- Match `langchain-serenedb` to the server release. 26.11.2 and 26.12.1
  refuse servers older than themselves. On 26.12.1 and later servers, releases
  before 26.12.1 fail every write with
  `unrecognized VACUUM option "refresh_table"`.

## Older releases

A release of 26.09.2 or older ships pages with these mistakes, fixed later:

- `sdb_nprobe` is `sdb_ivf_search_nprobe`, and `sdb_scored_terms_limit` does
  not exist.
- There is no `pk` index option; indexes over views and files refresh with
  `REINDEX INDEX`, not DROP and CREATE.
- The configuration reference lists shell defaults: on a server
  `integer_division` is on, `preserve_identifier_case` is off, the schema is
  `public` and secrets live in `<datadir>/secrets`.
- Identifiers fold to lowercase unless quoted, and quoted ones are
  case-sensitive, whatever the identifiers page says.
- S3 `PROVIDER credential_chain` is not available; COPY TO a CSV file writes
  no header on a server; JSON `->` takes keys, not JSONPath.
- Vector indexes default to `sq8` quantization for `l2`, `ip` and `cosine`,
  and HNSW exists (`emb hnsw (metric = 'l2')`).
- The Python and Java pages connect to a `_system` database, and the
  JavaScript, C++, C#, Rust and R pages pass no user or database. Connect as
  user `postgres` to database `postgres`.
- The Debian page shows a `--server_endpoints` flag; the flag is `--listen`.
- Code samples lose their lines that start with `import` or `export`, such
  as Python and Java imports. Add them back before running a sample.
