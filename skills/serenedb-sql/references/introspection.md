# Inspecting a server

Look each name up with `describe_object`. The metadata functions are on
`reference/system-catalogs/sdb-functions.md`, too long for one `read_doc`, so read its sections.

| Question | Start with |
|---|---|
| tables, columns, views, schemas, databases | `sdb_tables()`, `sdb_columns()`, `sdb_views()`, `sdb_schemas()`, `sdb_databases()` or `information_schema` (schema-qualified) |
| indexes, inverted ones included | `sdb_indexes()`, `pg_indexes` |
| constraints, sequences, types | `sdb_constraints()`, `sdb_sequences()`, `sdb_types()` |
| functions the server has | `sdb_functions()`, or `describe_object` for one name |
| settings | `current_setting('<name>')`, `sdb_settings()`; the `sdb_flags` table holds the process flags |
| running queries | `pg_stat_activity`, `pg_backend_pid()` |
| cancel a query or close a session | `pg_cancel_backend(pid)` cancels the running statement; `pg_terminate_backend(pid)` closes the connection |
| connections | `sdb_connection_count()` |
| table, index and database sizes | `pg_relation_size()`, `pg_total_relation_size()`, `pg_indexes_size()`, `PRAGMA database_size` |
| size of an inverted index on a table | counts as 0 on its own and is part of the table's `pg_relation_size()`, see `search/visibility-and-maintenance.md#introspection` |
| memory | `sdb_memory()` |
| search index health | the `sdb_metrics` table, see `search/visibility-and-maintenance.md#introspection` |
| logs | `sdb_logs()`, empty unless `logging_storage` is `memory`; the server logs to stdout by default (`--log_storage`, `--log_level`), see `operate/logging.md` |
| PostgreSQL catalogs | `reference/system-catalogs/pg-catalog.md` lists which `pg_catalog` views are real and which are empty stubs |

Avoid:
- `truncate_sdb_logs()`, which wipes the log store for the whole server;
- `pg_current_xact_id()` and `pg_xact_status()`, which raise "not supported";
- the `es_*` functions, which serve the Elasticsearch-compatible HTTP API;
- calling `sdb_vacuum` or `sdb_reindex` directly: use the VACUUM and REINDEX
  statements.
