---
name: serenedb-data
description: >-
  Gets data into and around SereneDB: CSV, JSON and Parquet files, S3, GCS,
  Azure and HTTP storage with secrets, Iceberg catalogs, PostgreSQL and
  ClickHouse through ATTACH or CREATE SERVER, bulk loading with COPY, exports
  and indexing lake data in place. Use it when loading, querying or indexing
  data that lives outside SereneDB tables, or when credentials, catalogs or
  COPY fail. Not for search queries themselves (serenedb-search) or telemetry
  ingest (serenedb-observability).
license: Apache-2.0
compatibility: Server features (CREATE SERVER, secrets on the server) need a running serened; file reads also work in serenedb shell.
---

# Data in and around SereneDB

Most traps here come from running on a server: file paths, credentials,
persistence and defaults. Look things up with the serenedb-docs skill; this one
says where to look and what to watch.

## 1. Decide where the data is read

- **Paths resolve on the server.** Paths in `COPY` and `read_*` are read by
  the server process, on the server host. A relative path starts at the
  server's working directory. `data/index.md`
- **Client files stream in.** A file on the user's machine goes through
  `COPY ... FROM STDIN`: psql `\copy` or the driver's copy API. It takes
  text, CSV and JSON among others. Parquet fails there with `parquet requires a regular file`.
  `reference/sql/statements/copy.md#stdin-and-stdout`
- **The shell reads locally.** `serenedb shell` reads files on the local
  machine. The serenedb-files skill covers inspecting and converting there.

## 2. Routes

| Task | Pages, in order |
|---|---|
| read or inspect CSV | `data/formats/csv.md#parameters`, `data/formats/csv-detection-and-errors.md`, `data/formats/csv-detection-and-errors.md` |
| read JSON | `data/formats/json.md`, `reference/sql/functions/json.md` |
| read Parquet and its metadata | `data/formats/parquet.md#read-a-parquet-file-in-one-query`, `data/formats/parquet-metadata-and-encryption.md` |
| many files, globs, Hive partitions | `data/many-files.md#glob-patterns`, `data/partitioned-files.md` |
| convert or write files | `data/formats/parquet.md#write-parquet-files`, `reference/sql/statements/copy.md#copy--to-options`, `data/partitioned-files.md` |
| S3 and S3-compatible stores | `data/object-storage/credentials.md#which-credential-should-i-use`, `data/object-storage/index.md` |
| Google Cloud Storage | `data/object-storage/google-cloud-storage.md#which-credential-should-i-use`, `data/object-storage/google-cloud-storage.md` |
| Azure | `data/object-storage/azure.md#which-credential-should-i-use` |
| HTTP | `data/object-storage/http.md` |
| secrets in general | `data/object-storage/credentials.md` |
| Iceberg catalogs | `data/formats/iceberg.md#which-method-should-i-use`, `data/formats/iceberg.md`, `search/recipes/indexing/iceberg.md` |
| Iceberg without a catalog | `data/formats/iceberg.md` |
| PostgreSQL or ClickHouse | `integrations/databases/index.md` to pick the way to connect, then `integrations/databases/postgresql.md` or `integrations/databases/clickhouse.md` |
| options and privileges of a remote server | `reference/sql/statements/create-server.md` |
| bulk load | `data/index.md`, `data/index.md`, `reference/sql/statements/copy.md#copy--from` |
| upserts | `reference/sql/statements/insert.md`, `reference/sql/statements/merge-into.md` |
| export tables | `reference/sql/statements/copy.md#copy--to-options` per table, `reference/sql/statements/export-import-database.md` for a database; backups follow the serenedb-ops skill |
| OpenTelemetry | `data/opentelemetry.md`, then the serenedb-observability skill |
| index data where it lives | `search/files-and-data-lakes.md`, `search/views.md#refreshing-the-index`, then the serenedb-search skill |

## 3. Traps

- **Extensions are built in.** `INSTALL` and `LOAD` are syntax errors, so
  leave them out. A format without a reader function is unsupported: Excel,
  SQLite and Delta are the common ones. MySQL cannot be attached either. Say
  so instead of retrying.
  `reference/cli/serenedb-shell.md#sql-dialect`
- **S3 `credential_chain` does not exist here.** Pass keys with
  `CREATE SECRET (TYPE s3, KEY_ID ..., SECRET ..., REGION ...)`. Azure's
  `credential_chain` works.
  `data/object-storage/credentials.md#which-credential-should-i-use`
- **Without a matching secret the server signs S3 requests with its own AWS
  credentials.** They come from the environment of the server process or the
  AWS host it runs on. The variables of the user's client session do not
  reach it. `data/object-storage/credentials.md#the-servers-own-credentials`
- **A server has no `getenv()`.** Keep keys out of the statement with psql's
  `\getenv` and `:'var'`; `getenv()` works only in `serenedb shell`.
  `data/object-storage/credentials.md#keeping-keys-out-of-scripts`
- **Only a superuser's reads use secrets.** Another role needs
  `pg_read_server_files` to read files and URLs, and then reads without
  secrets. A view owned by a superuser reads with its owner's secrets.
  `data/object-storage/credentials.md#who-uses-secrets`
- **Persistent secrets are stored unencrypted** in the server directory.
  `sdb_secrets()` lists them redacted. Debug which secret
  a path uses with `which_secret(path, type)`.
  `data/object-storage/credentials.md#temporary-and-persistent-secrets`
- **Iceberg has two credential planes.** The catalog authenticates on
  `CREATE SERVER ... FOREIGN DATA WRAPPER iceberg_fdw`. The data files use
  vended credentials, or your own storage secret with
  `access_delegation_mode 'none'`. A static token expires; use it for tests
  only. `data/formats/iceberg.md`
- **`ATTACH` ends with a server restart.** Until then, or until `DETACH`,
  every superuser session can query it. Other roles cannot. Its credentials
  sit in the connection string, and it needs `TYPE postgres` or
  `TYPE clickhouse`. `reference/sql/statements/attach.md`
- **`CREATE SERVER` persists.** It connects again at boot and is checked with
  `USAGE`. When the remote was down at boot, its schemas stay missing until
  SereneDB restarts.
  `ALTER SERVER` only changes the owner, so change options with DROP and
  CREATE. Every OPTIONS value is a quoted string (`port '9000'`).
  `reference/sql/statements/create-server.md`
- **`COPY ... TO` a CSV file writes no header on a server** unless you pass
  `HEADER`. `reference/sql/statements/copy.md#copy--to-options`
- **JSON `->` takes keys.** With a JSONPath it returns NULL. Use `json_extract(j, '$.a.b')`
  for paths. `reference/sql/functions/json.md`

## 4. Index data in place

1. A secret for the storage (section 3).
2. `CREATE SERVER` for other databases and Iceberg catalogs.
3. A view over the source.
4. `CREATE INDEX ... USING inverted` on the view.
5. `REINDEX INDEX` or `reindex_interval` to follow changes.

Row identity comes from the source (`ctid` for PostgreSQL, the primary key for
ClickHouse, `key_columns` to override), see
`search/files-and-data-lakes.md#external-databases`. Freshness is
documented on `search/views.md#refreshing-the-index`.

## 5. Verify

- A read: `DESCRIBE SELECT * FROM read_parquet('<path>')` on the server that
  will read it.
- A secret: `SELECT * FROM which_secret('<path>', 's3')`.
- A server connection: query one table through it; `CREATE SERVER` itself
  fails when the remote is unreachable.
- A load: compare `count(*)` with the source.
