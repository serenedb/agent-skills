# Errata: pages that are wrong today

Each row names a page, quotes what it says and gives what the server does
instead. Every row was checked against a 26.09 server. CI deletes nothing on
its own: when a page stops containing the quoted text, the check fails and the
row must go, because the page was fixed.

When a page you rely on appears here, follow the right-hand column and tell
the user the page is out of date.

| Page | The page says | True on the server |
|---|---|---|
| `sql/indexes/inverted/maintenance.md` | "sdb_nprobe" | The setting is `sdb_ivf_search_nprobe`. `SET sdb_nprobe` fails with unrecognized configuration parameter. |
| `sql/indexes/inverted/vector-search.md` | "sdb_nprobe" | The setting is `sdb_ivf_search_nprobe`. |
| `sql/functions/vector.md` | "sdb_nprobe" | The setting is `sdb_ivf_search_nprobe`. |
| `clients/langchain-serenedb/indexes.md` | "sdb_nprobe" | The server setting is `sdb_ivf_search_nprobe`. |
| `sql/indexes/inverted/maintenance.md` | "sdb_scored_terms_limit" | No such setting exists. |
| `sql/indexes/inverted/maintenance.md` | "`sdb_levenshtein_max_terms` \| `64`" | The default is 50. |
| `sql/statements/create_index/inverted.md` | "`pk` \| auto \|" | There is no `pk` option: CREATE INDEX fails with unrecognized parameter "pk". Row identity is automatic, see `sql/indexes/inverted/views.md#row-identity`. |
| `sql/indexes/inverted/external-data.md` | "is on the roadmap" | `REINDEX INDEX` refreshes an index over files, lakes and views, as a delta pass for Iceberg and file globs. See `sql/indexes/inverted/views.md#refreshing-the-index`. |
| `data_import_and_export/opentelemetry.md` | "while the table is still empty" | An inverted index can be created on a populated search table. |
| `sql/indexes/inverted/migrating-from-elasticsearch.md` | "`accent = false`" | `split_text` has no accent option. Accent folding is `normalize_tokens(..., accent := false)`. |
| `cookbook/search/geospatial-search.md` | "no `ST_X` / `ST_Y` accessor" | `ST_X` and `ST_Y` exist. |
| `sql/statements/create_server/index.md` | "Any other wrapper name is rejected" | `iceberg_fdw` exists too, see `configuration/iceberg_authentication.md`. |
| `configuration/secrets_manager.md` | "SereneDB currently supports two providers: `CONFIG` and `credential_chain`" | S3 `credential_chain` needs the aws extension, which is not built in. Use `PROVIDER config` with keys, see `configuration/aws_credentials.md`. Azure's `credential_chain` works. |
| `cookbook/network_cloud_storage/s3_export.md` | "retrieve the credentials automatically from the AWS credential chain" | Not available: the aws extension is not built in. Use `PROVIDER config`. |
| `sql/statements/copy/index.md` | "Whether or not to write a header for the CSV file. \| `BOOL` \| `true`" | On a server `COPY ... TO` a CSV file writes no header unless you pass `HEADER`. `serened shell` keeps the header. |
| `data_import_and_export/json/overview.md` | "Both of them work with the arrow operator (`->`)" | On the server `->` and `->>` take PostgreSQL keys and indexes. `j -> '$.a.b'` is NULL; use `json_extract(j, '$.a.b')`. |
| `configuration/overview.md` | "or to floating point division \| `BOOLEAN` \| `false`" | The server runs with `integer_division` on. The whole table lists shell defaults; read server values with `current_setting()`. |
| `configuration/overview.md` | "`~/.duckdb/stored_secrets`" | On a server, persistent secrets live in `<datadir>/secrets`, unencrypted. |
| `sql/functions/numeric.md` | "`/` performs floating points division" | On the server `/` on integers truncates: `5 / 2` is 2. |
| `clients/python.md` | "dbname=_system" | The default database is `postgres`. |
| `clients/java.md` | "localhost:7890/_system" | The default database is `postgres`. |
| `installation/debian.md` | "--server_endpoints" | The flag is `--listen`, for example `--listen=postgres://0.0.0.0:7890`. |
| `sql/functions/ai.md` | "ORDER BY embedding <-> ai_embed(" | The example's IVF index uses `metric = 'cosine'`, and `<->` is L2, so the query skips the index. Use `<=>`. |
| `sql/indexes/inverted/full-text-search.md` | "│ Filter: │" | Current plans label index predicates `Index Filter:` and unserved ones `Column Filter:`. |
| `compatibility/keywords_and_identifiers.md` | "Identifiers in SereneDB are always case-insensitive" | On server tables unquoted names fold to lowercase and quoted names are case-sensitive: after `CREATE TABLE MyTable`, `FROM "MyTable"` fails. |
| `sql/query_syntax/orderby/index.md` | "identical to the default sort order of PostgreSQL" | `ORDER BY ... DESC` puts NULLs last; PostgreSQL puts them first. Write `NULLS FIRST` or `NULLS LAST`. |
| `sql/statements/set/index.md` | "Not yet implemented" | `SET LOCAL` works and ends with the transaction. A plain `SET` is GLOBAL for most options and changes every session on the server; use `SET LOCAL` or `SET SESSION`. |
| `compatibility/core-sql-compatibility.md` | "able to syntactically parse any PostgreSQL-compliant statement" | SAVEPOINT, `SELECT ... FOR UPDATE`, `FETCH FIRST` and `GENERATED ... AS IDENTITY` do not parse. |

## Gaps with no page to quote

- `serened psql` runs SQL in a client-side engine attached to the server:
  `7/2` returns 3.5 there and 3 on the server. Validate on the server.
- Copied code samples can lack their `import` and `export` lines, which the
  docs build drops. Add them back (`import psycopg`, `export PATH=...`).
- A repeated `--listen` replaces the earlier one; list every endpoint in one
  comma-separated value.
- `check_sql` reports Valid for statements that fail at run time, such as `@@`
  on a relation without an inverted index.
- An `hnsw` vector opclass exists (`emb hnsw (metric = 'l2')`, tuned by
  `sdb_hnsw_ef_search`) but has no page yet. Confirm it on the server before
  relying on it.
- The Elasticsearch-compatible HTTP API (`?api=es`) has no page.
