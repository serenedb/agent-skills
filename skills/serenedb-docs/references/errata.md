# Errata: pages that are wrong today

Each row names a page, quotes what it says and gives what the server does
instead. Every row is checked against the serenedb build the skills target:
when a page stops containing the quoted text, the check fails and the row
must go, because the page was fixed.

When a page you rely on appears here, follow the right-hand column and tell
the user the page is out of date.

| Page | The page says | True today |
|---|---|---|
| `integrations/langchain/engine.md` | "The integration supports SereneDB **26.11.3** and later." | The `langchain-serenedb` 26.12.1 package refuses servers older than 26.12.1, and 26.11.2 refuses servers older than 26.11.2. |
| `sql/statements/create_server/index.md` | "queries through the server error until the remote returns" | They fail with `schema "s.public" does not exist` until SereneDB restarts with the remote up. |
| `sql/functions/search/full-text.md` | "it never raises on malformed syntax" | `websearch_to_tsquery` raises an error when a quoted part has no tokens, such as `"&"`. An unquoted word without tokens makes the whole query find nothing. |
| `sql/indexes/inverted/vector-search.md` | "an unsized `FLOAT[]` is rejected" | Only an index with `hnsw` or `ivf` rejects it. Without one of them the index is created, and every nearest neighbour query reads all rows. |
| `cookbook/search/hybrid-search.md` | "ORDER BY distance, id" | The second sort key and the rounded distance make the query read every row. Sort by the distance alone with the `LIMIT` in a subquery, then round and sort outside it. |
| `cookbook/search/vector-search-parquet.md` | "ORDER BY distance, id" | The same as for `cookbook/search/hybrid-search.md`. |
| `cookbook/performance/schema.md` | "checking them once over the loaded data is cheaper than checking them on every insert" | This holds for a load of many transactions. One large `COPY` finishes several times faster with the keys in place than with the keys added afterwards. |

## Gaps with no page to quote

- `serenedb psql` runs SQL in a client-side engine attached to the server:
  its plans show `POSTGRES_SCAN` and `@@` fails there. Validate on the server.
- `check_sql` reports Valid for statements that fail at run time, such as `@@`
  in a select list or a CASE. Read the plan as well as the verdict.
- Use `langchain-serenedb` 26.12.1 or later with a server of 26.12.1 or later.
  Earlier packages refresh tables with a statement such a server rejects:
  `unrecognized VACUUM option "refresh_table"`.

## Older releases

A release of 26.09.2 or older ships pages with these mistakes:

- `sdb_nprobe` is `sdb_ivf_search_nprobe`, and `sdb_scored_terms_limit` does
  not exist.
- There is no `pk` index option. Refresh an index over a view or files with
  `REINDEX INDEX`; DROP and CREATE is not needed.
- The configuration reference lists shell defaults. A server differs:

  | Setting | On a server |
  |---|---|
  | `integer_division` | on |
  | `preserve_identifier_case` | off |
  | schema | `public` |
  | secret directory | `<datadir>/secrets` |

- Identifiers fold to lowercase unless quoted, and quoted ones are
  case-sensitive, whatever the identifiers page says.
- S3 `PROVIDER credential_chain` is not available.
- COPY TO a CSV file writes no header on a server.
- JSON `->` takes keys. A JSONPath goes to `json_extract`.
- Vector indexes default to `sq8` quantization for `l2`, `ip` and `cosine`,
  and HNSW exists (`emb hnsw (metric = 'l2')`).
- The client pages give no usable connection: Python and Java name a
  `_system` database, and the others pass no user or database. Connect as user
  `postgres` to database `postgres`.
- The Debian page shows a `--server_endpoints` flag; the flag is `--listen`.
- Code samples lose their lines that start with `import` or `export`, such
  as Python and Java imports. Add them back before running a sample.
