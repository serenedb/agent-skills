---
name: serenedb-ops
description: >-
  Keeps a SereneDB server healthy: backups and restores of the data
  directory, upgrades between releases, monitoring connections, queries,
  memory and search index health with sdb_metrics and pg_stat_activity,
  cancelling queries, logs and log levels, resource limits, shutdown and
  index maintenance. Use it when backing up, restoring, upgrading or
  monitoring SereneDB, when a server is slow, stuck or out of memory or when
  planning operations for production. Not for installing and connecting
  (serenedb-setup) or tuning one query (serenedb-sql).
license: Apache-2.0
compatibility: Needs shell access to the serened host for backups and upgrades, and a SQL connection for monitoring.
---

# Operating a SereneDB server

A server keeps everything in one data directory: the catalog, the tables and
the search indexes. Operations go through that directory and through SQL
views of the running process. Look the pages up with the serenedb-docs skill;
this one carries the routes and the checks.

## 1. Back up

- **A running server** backs up between `pg_backup_start` and
  `pg_backup_stop`, or through pgBackRest or a volume snapshot:
  `operations/backup.md`.
- **A stopped server's data directory** can be copied whole. Stop the server
  with SIGTERM (it logs `received shutdown signal, beginning shut down sequence`),
  copy the whole directory, start it again. A server started on the copy
  brings back every database, table, dictionary, inverted and vector index.
  What the directory holds, and what lives outside it, is in the Server
  directory section of `releases/storage-compatibility.md`.
- `EXPORT DATABASE` writes the dictionaries and the index options, and
  `IMPORT DATABASE` replays them. `sql/statements/export_and_import_database/index.md`
- For table data outside a full backup, `COPY (SELECT ...) TO '<file>' (FORMAT parquet)`
  per table. `sql/statements/copy/index.md#copy--to-options`

## 2. Restore

1. Start serened on a copy of the backup, never on the only copy:
   `serened <copy> --listen='postgres://127.0.0.1:<port>'`.
   A backup taken with `pg_backup_start` restores as
   `operations/backup.md#restoring` says.
2. A second server on a directory in use stops with
   `the server directory is in use`; the lock of a dead process is released.
3. Check what came back: `SELECT datname FROM pg_database`, then per database
   `SELECT schema_name, table_name FROM sdb_tables()`, row counts of the
   main tables, one search query and one vector query.

## 3. Upgrade

- **Test every upgrade on a copy first.** A release refuses a directory
  written in another storage version, and the release notes name the breaks.
  `releases/storage-compatibility.md`
- The procedure: stop the server, copy the directory, start the new binary on
  the copy, run the restore checks of section 2 and only then switch.
  Keep the old binary and the untouched copy to roll back.
- Read what changed on `releases/index.md` and the release notes on GitHub;
  `releases/versioning.md` explains the version numbers.
- When the new release cannot read the old directory, rebuild from the
  sources of truth: reload tables with COPY and rerun your DDL.

## 4. Monitor

| Question | Query |
|---|---|
| connections, maintenance backlog, per-index health | `sdb_metrics`: process-wide rows have a NULL `relation_id`, table rows carry the table oid and an index over a view has rows of its own; see `sql/indexes/inverted/maintenance.md#introspection` |
| what is running | `SELECT pid, usename, datname, state, query FROM pg_stat_activity` |
| cancel or end a session | `pg_cancel_backend(pid)` cancels the statement; `pg_terminate_backend(pid)` closes the connection |
| memory by component | `sdb_memory()`, see `sql/functions/metadata.md` by section |
| database sizes | `PRAGMA database_size`, see `configuration/pragmas.md` |

Watch `num_failed_cleanups` and `num_failed_consolidations` per table, and
`num_docs` against `num_live_docs` for the backlog of deleted documents.

## 5. Logs

- The server logs to stdout by default; systemd and container runtimes
  capture it. `--log_storage` (`stdout`, `memory` or `file` with
  `--log_path`) and `--log_level` set it at start.
  `configuration/logging/index.md`
- `CALL enable_logging(...)` changes logging for the whole server, not the
  session. With `storage = 'memory'`, `sdb_logs()` returns the entries. Set
  it back when done.

## 6. Limits

- `memory_limit` is global only, so changing it changes the whole server.
  `sql/statements/set/index.md#scopes`
- `--max_connections` caps connections across all listeners: over the cap a
  PostgreSQL client gets SQLSTATE 53300 and HTTP gets 503.
- `statement_timeout` and `max_execution_time` (milliseconds) cancel long
  statements with `canceling statement due to statement timeout`.
  `lock_timeout` and `idle_in_transaction_session_timeout` are accepted with a
  warning and ignored.
- Inverted indexes open many files and memory maps: raise the open files
  limit and `vm.max_map_count` as `cookbook/performance/environment.md` says.
- Out of memory: `cookbook/performance/oom.md`, `configuration/limits.md`.

## 7. Index maintenance

Background compaction runs per table, and per index over a view or external
data: `sql/indexes/inverted/maintenance.md#background-intervals`. Manual runs
use `VACUUM` (`sql/statements/vacuum/index.md#table-and-index-maintenance`)
and `REINDEX INDEX` for indexes over views and external data.
