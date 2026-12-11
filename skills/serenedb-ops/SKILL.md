---
name: serenedb-ops
description: >-
  Keeps a SereneDB server healthy. Covers backups and restores of the data
  directory, upgrades between releases and shutdown. Covers monitoring with
  sdb_metrics and pg_stat_activity, cancelling queries, and logs and log
  levels. Also covers resource limits and index maintenance. Use it when
  backing up, restoring, upgrading or monitoring SereneDB, when a server is
  slow, stuck or out of memory or when planning operations for production.
  Not for installing and connecting (serenedb-setup) or tuning one query
  (serenedb-sql).
license: Apache-2.0
compatibility: Needs shell access to the serened host for backups and upgrades, and a SQL connection for monitoring.
---

# Operating a SereneDB server

A server keeps everything in one data directory: the catalog, the tables and
the search indexes. Operations go through that directory and through SQL
views of the running process. Look the pages up with the serenedb-docs skill;
this one carries the routes and the checks. `serened --help` describes every
server flag.

## 1. Back up

- **A running server** backs up between `pg_backup_start` and
  `pg_backup_stop`, or through pgBackRest or a volume snapshot:
  `operations/backup.md`.
  - One superuser session has to stay open from start to stop, so copy from
    inside it, and store the `labelfile` that `pg_backup_stop` returns:

    ```bash
    psql -X -q -At -h 127.0.0.1 -p 7890 -U postgres -d postgres -v ON_ERROR_STOP=1 <<'SQL'
    SELECT pg_backup_start('nightly');
    \! rsync -a ./data/ ./backup/; echo $? > ./backup.exit
    \o ./backup.label
    SELECT labelfile FROM pg_backup_stop();
    \o
    SQL
    ```

  - The backup is good when psql exits with 0, `backup.label` is not empty and
    the copy succeeded. Files may change or disappear during the copy: `rsync`
    then exits with 24 and `tar` with 1, and both are fine.
  - `pg_backup_start` fails while a tablespace you created exists. Snapshot all
    the volumes in one operation instead, or stop the server and copy.
  - Details: `operations/backup.md#taking-a-backup` and
    `operations/backup.md#volume-snapshots`.
- **A stopped server's data directory** can be copied whole. Stop the server
  with SIGTERM (it logs `received shutdown signal, beginning shut down sequence`),
  copy the whole directory, start it again. A server started on the copy
  brings back every database, table and dictionary, with the inverted and
  vector indexes.
- **Copy what lives outside the directory too**: tablespace locations, a
  `--wal_directory` of a stopped server and the file `--hba_config` names.
  The server directory section of `releases/storage-compatibility.md` lists
  what the directory holds.
- `EXPORT DATABASE` writes one database, its dictionaries and index options
  included, and `IMPORT DATABASE` replays it. It leaves out roles and grants,
  so it adds to a server backup. `sql/statements/export_and_import_database/index.md#export-database`
- For table data outside a full backup, `COPY (SELECT ...) TO '<file>' (FORMAT parquet)`
  per table. `sql/statements/copy/index.md#copy--to-options`

## 2. Restore

1. Start serened on a copy of the backup and keep the original untouched. The
   default port is 7890, so give the copy another one next to a live server:
   `serened <copy> --listen='postgres://127.0.0.1:7891'`.
2. **Write the `labelfile` text as `backup_label` in the copy first** when the
   backup was taken with `pg_backup_start`. The server cannot detect a missing
   label and may start on inconsistent data.
   `operations/backup.md#restoring`
3. A second server on a directory in use stops with
   `the server directory is in use`; the lock of a dead process is released.
4. Check what came back. Record these right before `pg_backup_start`, and have
   the restore script run them again and compare. On a server that takes writes
   the counts differ by the rows written in between:
   - the databases: `SELECT datname FROM pg_database`
   - the tables: `SELECT database_name, schema_name, table_name FROM sdb_tables() WHERE NOT internal`
   - the row count of each main table
   - the hits of one search query, `SELECT count(*) FROM <table> WHERE <col> @@ '<word>'`,
     and the result of one vector query if the server has vectors

## 3. Upgrade

- **Test every upgrade on a copy first.** A release refuses a directory
  written in another storage version, and the release notes name the breaks.
  `releases/storage-compatibility.md`
- The procedure: stop the server, copy the directory and start the new binary
  on the copy. Run the restore checks of section 2 and only then switch.
  Keep the old binary and the untouched copy to roll back.
- Read what changed on `releases/index.md` and the release notes on GitHub;
  `releases/versioning.md` explains the version numbers.
- When the new release cannot read the old directory, rebuild from the
  sources of truth: reload tables with COPY and rerun your DDL.
  `SELECT sql FROM sdb_indexes()` returns each index with its options.

## 4. Monitor

| Question | Query |
|---|---|
| connections, maintenance backlog | `sdb_metrics` rows with a NULL `relation_id`, see `sql/indexes/inverted/maintenance.md#statistics-in-sdb_metrics` |
| table and index health | `sdb_metrics` rows with the oid of a table, or of an index over a view; an index on a table has no rows of its own |
| what is running | `SELECT pid, usename, datname, state, query FROM pg_stat_activity` |
| cancel or end a session | `pg_cancel_backend(pid)` cancels the statement; `pg_terminate_backend(pid)` closes the connection |
| memory by component | `sdb_memory()`, see `sql/functions/metadata.md#sdb_memory` |
| database sizes | `PRAGMA database_size`, see `reference/settings.md#database-size` |

Watch `num_failed_cleanups` and `num_failed_consolidations` per table, and
`num_docs` against `num_live_docs` for the backlog of deleted documents.

## 5. Logs

- The server logs to stdout by default; systemd and container runtimes
  capture it. `--log_storage` (`stdout`, `memory` or `file` with
  `--log_path`) and `--log_level` set it at start.
  `configuration/logging/index.md#log-storages`
- `CALL enable_logging(...)` changes logging for the whole server and needs a
  superuser. With `storage = 'memory'`, `sdb_logs()` returns the entries. Set
  it back when done.

## 6. Limits

- `memory_limit` is global only, so changing it changes the whole server.
  `sql/statements/set/index.md#scopes`
- `--max_connections` caps connections across all listeners: over the cap a
  PostgreSQL client gets SQLSTATE 53300 and HTTP gets 503.
- A role's `CONNECTION LIMIT` caps its sessions over all protocols: a login
  beyond it fails with `too many connections for role`. Superusers are
  exempt. `security/roles.md#role-attributes`
- `statement_timeout` and `max_execution_time` (milliseconds) cancel long
  statements with `canceling statement due to statement timeout`.
  `lock_timeout` and `idle_in_transaction_session_timeout` are accepted with a
  warning and ignored.
- Inverted indexes open many files and memory maps: raise the open files
  limit and `vm.max_map_count` as `cookbook/performance/environment.md` says.
- Out of memory: `cookbook/performance/oom.md`, `configuration/limits.md`.

## 7. Index maintenance

- Background compaction runs per table, and per index over a view or external
  data: `sql/indexes/inverted/maintenance.md#background-intervals`.
- Compact or flush by hand with `VACUUM`:
  `sql/statements/vacuum/index.md#table-and-index-maintenance`.
- An index over a view or external data follows its source only when
  refreshed, with `REINDEX INDEX` or on an interval:
  `sql/indexes/inverted/views.md#refreshing-the-index`.
