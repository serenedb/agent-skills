# Inspecting a server

These are names to look up with `describe_object`, not a reference. The
`sdb_*` names exist only on the server; `serened shell` has the `duckdb_*`
equivalents. The page for the metadata functions is
`sql/functions/metadata.md`, too long for one `read_doc`, so read its sections.

| Question | Start with |
|---|---|
| tables, columns, views, schemas, databases | `sdb_tables()`, `sdb_columns()`, `sdb_views()`, `sdb_schemas()`, `sdb_databases()` or `information_schema` (schema-qualified) |
| indexes, inverted ones included | `sdb_indexes()`, `pg_indexes` |
| constraints, sequences, types | `sdb_constraints()`, `sdb_sequences()`, `sdb_types()` |
| functions the server has | `sdb_functions()`, or `describe_object` for one name |
| settings | `current_setting('<name>')`, `sdb_settings()`; the `sdb_settings` table without parentheses is the process flags |
| running queries | `pg_stat_activity`, `pg_backend_pid()` |
| cancel a query or close a session | `pg_cancel_backend(pid)` cancels the running statement; `pg_terminate_backend(pid)` closes the connection |
| connections | `sdb_connection_count()` |
| sizes | `pg_indexes_size()`, `pg_relation_size()`, `pg_total_relation_size()`, `PRAGMA database_size` |
| memory | `sdb_memory()` |
| search index health | the `sdb_metrics` table, see `sql/indexes/inverted/maintenance.md#per-index-statistics-in-sdb_metrics` |
| logs | `sdb_logs()`, empty unless `logging_storage` is `memory`; the server logs to stdout by default (`--log_storage`, `--log_level`) |
| PostgreSQL catalogs | `compatibility/system-table-compatibility.md` lists which `pg_catalog` views are real and which are empty stubs |

Avoid:
- `truncate_sdb_logs()`, which wipes the log store for the whole server;
- `pg_current_xact_id()` and `pg_xact_status()`, which raise "not supported";
- the `es_*` functions, which serve the Elasticsearch-compatible HTTP API;
- calling `serenedb_vacuum` or `serenedb_reindex` directly: use the VACUUM and
  REINDEX statements.
