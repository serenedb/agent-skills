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

Most file and lake features come from the DuckDB engine inside SereneDB, and
the docs for them are adapted DuckDB pages. The traps sit where a server
changes the picture: file paths, credentials, persistence and defaults. Look
things up with the serenedb-docs skill; this one says where to look and what
to watch.

## 1. Decide where the data is read

- **Paths resolve on the server.** Paths in `COPY` and `read_*` are read by
  the server process, on the server host. A relative path starts at the
  server's working directory. `data_import_and_export/overview.md`
- **Client files stream in.** A file on the user's machine goes through
  `COPY ... FROM STDIN`: psql `\copy` or the driver's copy API. It takes
  text, CSV and JSON among others. Parquet fails there with `parquet requires a regular file`.
  `sql/statements/copy/index.md#stdin-and-stdout`
- **The shell reads locally.** `serenedb shell` reads files on the local
  machine. The serenedb-files skill covers inspecting and converting there.

## 2. Routes

| Task | Pages, in order |
|---|---|
| read or inspect CSV | `data_import_and_export/csv/overview.md#parameters`, `data_import_and_export/csv/auto_detection.md`, `data_import_and_export/csv/reading_faulty_csv_files.md` |
| read JSON | `data/formats/json.md`, `data_import_and_export/json/json_functions.md` |
| read Parquet and its metadata | `data/formats/parquet.md#read-a-parquet-file-in-one-query`, `data_import_and_export/parquet/metadata.md` |
| many files, globs, Hive partitions | `data_import_and_export/multiple_files/overview.md#multi-file-reads-and-globs`, `data_import_and_export/partitioning/hive_partitioning.md` |
| convert or write files | `data/formats/parquet.md#write-parquet-files`, `sql/statements/copy/index.md#copy--to-options`, `data_import_and_export/partitioning/partitioned_writes.md` |
| S3 and S3-compatible stores | `configuration/aws_credentials.md#which-credential-should-i-use`, `data/object-storage/index.md` |
| Google Cloud Storage | `configuration/google_cloud_credentials.md#which-credential-should-i-use`, `cookbook/network_cloud_storage/gcs_import.md` |
| Azure | `configuration/azure_credentials.md#which-credential-should-i-use` |
| HTTP | `cookbook/network_cloud_storage/http_import.md` |
| secrets in general | `configuration/secrets_manager.md` |
| Iceberg catalogs | `configuration/iceberg_authentication.md#which-method-should-i-use`, `cookbook/network_cloud_storage/biglake_iceberg.md`, `cookbook/search/iceberg-insert-to-searchable.md` |
| Iceberg without a catalog | `cookbook/network_cloud_storage/s3_iceberg_import.md` |
| PostgreSQL or ClickHouse | `integrations/databases/index.md` to pick the way to connect, then `integrations/databases/postgresql.md` or `integrations/databases/clickhouse.md` |
| options and privileges of a remote server | `sql/statements/create_server/index.md` |
| bulk load | `data_import_and_export/overview.md`, `data_import_and_export/insert.md`, `sql/statements/copy/index.md#copy--from` |
| upserts | `sql/statements/insert/index.md`, `sql/statements/merge_into/index.md` |
| export tables | `sql/statements/copy/index.md#copy--to-options` per table, `sql/statements/export_and_import_database/index.md` for a database; backups follow the serenedb-ops skill |
| OpenTelemetry | `data_import_and_export/opentelemetry.md`, then the serenedb-observability skill |
| index data where it lives | `sql/indexes/inverted/external-data.md`, `sql/indexes/inverted/views.md#refreshing-the-index`, then the serenedb-search skill |

## 3. Traps

- **Extensions are built in.** `INSTALL` and `LOAD` are syntax errors, so
  leave them out. A format without a reader function is unsupported: Excel,
  SQLite and Delta are the common ones. MySQL cannot be attached either. Say
  so instead of retrying.
  `clients/serened-shell.md#sql-dialect`
- **S3 `credential_chain` does not exist here.** Pass keys with
  `CREATE SECRET (TYPE s3, KEY_ID ..., SECRET ..., REGION ...)`. Azure's
  `credential_chain` works.
  `configuration/aws_credentials.md#which-credential-should-i-use`
- **Without a matching secret the server signs S3 requests with its own AWS
  credentials.** They come from the environment of the server process or the
  AWS host it runs on. The variables of the user's client session do not
  reach it. `configuration/aws_credentials.md#the-servers-own-credentials`
- **A server has no `getenv()`.** Keep keys out of the statement with psql's
  `\getenv` and `:'var'`; `getenv()` works only in `serenedb shell`.
  `configuration/aws_credentials.md#keeping-keys-out-of-scripts`
- **Only a superuser's reads use secrets.** Another role needs
  `pg_read_server_files` to read files and URLs, and then reads without
  secrets. A view owned by a superuser reads with its owner's secrets.
  `configuration/secrets_manager.md#who-uses-secrets`
- **Persistent secrets are stored unencrypted** in the server directory.
  `sdb_secrets()` lists them redacted. Debug which secret
  a path uses with `which_secret(path, type)`.
  `configuration/secrets_manager.md#persistent-secrets`
- **Iceberg has two credential planes.** The catalog authenticates on
  `CREATE SERVER ... FOREIGN DATA WRAPPER iceberg_fdw`. The data files use
  vended credentials, or your own storage secret with
  `access_delegation_mode 'none'`. A static token expires; use it for tests
  only. `configuration/iceberg_authentication.md`
- **`ATTACH` ends with a server restart.** Until then, or until `DETACH`,
  every superuser session can query it. Other roles cannot. Its credentials
  sit in the connection string, and it needs `TYPE postgres` or
  `TYPE clickhouse`. `sql/statements/attach/index.md`
- **`CREATE SERVER` persists.** It connects again at boot and is checked with
  `USAGE`. When the remote was down at boot, its schemas stay missing until
  SereneDB restarts.
  `ALTER SERVER` only changes the owner, so change options with DROP and
  CREATE. Every OPTIONS value is a quoted string (`port '9000'`).
  `sql/statements/create_server/index.md`
- **`COPY ... TO` a CSV file writes no header on a server** unless you pass
  `HEADER`. `sql/statements/copy/index.md#copy--to-options`
- **JSON `->` takes keys.** With a JSONPath it returns NULL. Use `json_extract(j, '$.a.b')`
  for paths. `data_import_and_export/json/json_functions.md`

## 4. Index data in place

1. A secret for the storage (section 3).
2. `CREATE SERVER` for other databases and Iceberg catalogs.
3. A view over the source.
4. `CREATE INDEX ... USING inverted` on the view.
5. `REINDEX INDEX` or `reindex_interval` to follow changes.

Row identity comes from the source (`ctid` for PostgreSQL, the primary key for
ClickHouse, `key_columns` to override), see
`sql/indexes/inverted/external-data.md#external-databases`. Freshness is
documented on `sql/indexes/inverted/views.md#refreshing-the-index`.

## 5. Verify

- A read: `DESCRIBE SELECT * FROM read_parquet('<path>')` on the server that
  will read it.
- A secret: `SELECT * FROM which_secret('<path>', 's3')`.
- A server connection: query one table through it; `CREATE SERVER` itself
  fails when the remote is unreachable.
- A load: compare `count(*)` with the source.
