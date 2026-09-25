# Errata: pages that are wrong today

Each row names a page, quotes what it says and gives what the server does
instead. Every row is checked against the serened build the skills target:
when a page stops containing the quoted text, the check fails and the row
must go, because the page was fixed.

When a page you rely on appears here, follow the right-hand column and tell
the user the page is out of date.

| Page | The page says | True on the server |
|---|---|---|

The table is empty for the targeted build. An older release ships older pages,
and its known mistakes are listed under Older releases below.

## Gaps with no page to quote

- `serened psql` runs SQL in a client-side engine attached to the server:
  `7/2` returns 3.5 there and 3 on the server. Validate on the server.
- `check_sql` reports Valid for statements that fail at run time, such as `@@`
  on a relation without an inverted index. Read the plan, not only the verdict.
- `langchain-serenedb` 26.9.3 and earlier send `sdb_nprobe` (every search with
  `nprobe` fails on 26.09.1 and later) and create dictionaries with the option
  list that 26.09.2 and later reject (hybrid and full-text dictionaries fail).
  The fix is serenedb/langchain-serenedb#6; until a release carries it, avoid
  `IVFQueryOptions(nprobe=...)` and create dictionaries yourself.
- No page covers backups, restores or moving a data directory to a new
  release; the serenedb-ops skill has the checked procedure.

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
