---
name: serenedb-data
description: >-
  Gets data into and around SereneDB: CSV, JSON and Parquet files, S3, GCS,
  Azure and HTTP storage with secrets, Iceberg catalogs, PostgreSQL and
  ClickHouse through ATTACH or CREATE SERVER, bulk loading with COPY, exports,
  OpenTelemetry ingest and indexing lake data in place. Use it when loading,
  querying or indexing data that lives outside SereneDB tables, or when
  credentials, catalogs or COPY fail. Not for search queries themselves; see
  serenedb-search.
license: Apache-2.0
compatibility: Server features (CREATE SERVER, secrets on the server, OTel) need a running serened; file reads also work in serened shell.
---

# Data in and around SereneDB

Most file and lake features come from the DuckDB engine inside SereneDB, and
the docs for them are adapted DuckDB pages. The traps sit where a server
changes the picture: file paths, credentials, persistence and defaults. Look
things up with the serenedb-docs skill; this one says where to look and what
to watch.

## 1. Decide where the data is read

- **Paths resolve on the server.** Paths in `COPY` and `read_*` are read by
  the server process, on the server host, relative to its working directory.
  A file on the user's machine goes through `COPY ... FROM STDIN`: psql
  `\copy` or the driver's copy API. `COPY FROM STDIN` takes text, CSV and
  binary, not Parquet. `data_import_and_export/overview.md`
- **The shell reads locally.** `serened shell` reads files on the local
  machine, with DuckDB defaults. The serenedb-files skill covers inspecting and
  converting there.

## 2. Routes

| Task | Pages, in order |
|---|---|
| read or inspect CSV | `data_import_and_export/csv/overview.md#parameters`, `data_import_and_export/csv/auto_detection.md`, `data_import_and_export/csv/reading_faulty_csv_files.md` |
| read JSON | `data_import_and_export/json/loading_json.md`, `data_import_and_export/json/json_functions.md` |
| read Parquet and its metadata | `data_import_and_export/parquet/overview.md#read_parquet-function`, `data_import_and_export/parquet/metadata.md` |
| many files, globs, Hive partitions | `data_import_and_export/multiple_files/overview.md#multi-file-reads-and-globs`, `data_import_and_export/partitioning/hive_partitioning.md` |
| convert or write files | `data_import_and_export/parquet/overview.md#writing-to-parquet-files`, `sql/statements/copy/index.md#copy--to-options`, `data_import_and_export/partitioning/partitioned_writes.md` |
| S3 and S3-compatible stores | `configuration/aws_credentials.md#which-credential-should-i-use`, `cookbook/network_cloud_storage/s3_import.md` |
| Google Cloud Storage | `configuration/google_cloud_credentials.md#which-credential-should-i-use`, `cookbook/network_cloud_storage/gcs_import.md` |
| Azure | `configuration/azure_credentials.md#which-credential-should-i-use` |
| HTTP | `cookbook/network_cloud_storage/http_import.md` |
| secrets in general | `configuration/secrets_manager.md` |
| Iceberg catalogs | `configuration/iceberg_authentication.md#which-method-should-i-use`, `cookbook/network_cloud_storage/biglake_iceberg.md`, `cookbook/search/iceberg-insert-to-searchable.md` |
| Iceberg without a catalog | `cookbook/network_cloud_storage/s3_iceberg_import.md` |
| PostgreSQL or ClickHouse | `sql/statements/create_server/index.md`, then `sql/statements/attach/postgres.md` for session-only use |
| bulk load | `data_import_and_export/overview.md`, `data_import_and_export/insert.md`, `sql/statements/copy/index.md#copy--from` |
| upserts | `sql/statements/insert/index.md`, `sql/statements/merge_into/index.md` |
| export a database | `sql/statements/export_and_import_database/index.md` |
| OpenTelemetry | `data_import_and_export/opentelemetry.md`: receiving, tables, querying, visibility |
| index data where it lives | `sql/indexes/inverted/external-data.md`, `sql/indexes/inverted/views.md#refreshing-the-index`, then the serenedb-search skill |

## 3. Traps

- **Extensions are compiled in.** `INSTALL` and `LOAD` of a bundled extension
  do nothing. Anything else fails and names issue 887: there is no Excel,
  SQLite, MySQL, Delta or aws extension. Say the format is unsupported instead
  of retrying.
- **S3 `credential_chain` does not exist here.** Use
  `CREATE SECRET (TYPE s3, PROVIDER config, KEY_ID ..., SECRET ..., REGION ...)`
  or a public bucket. Azure's `credential_chain` works.
  `configuration/aws_credentials.md`
- **Persistent secrets are stored unencrypted** in the server's
  `<datadir>/secrets`. `sdb_secrets()` lists them redacted. Debug which secret
  a path uses with `which_secret(path, type)`.
  `configuration/secrets_manager.md#persistent-secrets`
- **Iceberg has two credential planes.** The catalog authenticates on
  `CREATE SERVER ... FOREIGN DATA WRAPPER iceberg_fdw`. The data files use
  vended credentials, or your own storage secret with
  `access_delegation_mode 'none'`. A static token expires; use it for tests
  only. `configuration/iceberg_authentication.md`
- **The CREATE SERVER page lists only postgres_fdw and clickhouse_fdw.**
  `iceberg_fdw` works as the Iceberg pages show.
- **`ATTACH` is session-only**, keeps its credentials in the connection string
  and has no access control. `CREATE SERVER` persists, replays at boot and is
  checked with `USAGE`. It has no ALTER, so change options with DROP and
  CREATE, and every OPTIONS value is a quoted string (`port '9000'`).
  `sql/statements/create_server/index.md`
- **`COPY ... TO` a CSV file writes no header on a server** unless you pass
  `HEADER`; the COPY page says otherwise.
- **JSON `->` is not JSONPath on the server.** Use `json_extract(j, '$.a.b')`
  for paths. `data_import_and_export/json/json_functions.md`
- **OpenTelemetry ingest.** It needs an HTTP endpoint with `?api=otel` (and
  `&db=` to pick the database). Exporters must send uncompressed. Query the
  tables with `@@`, not `=`, and refresh before reading new rows.
  `data_import_and_export/opentelemetry.md#receiving-otlp-over-http`
- **Search-backed tables have a fixed schema.** No ADD, DROP or ALTER COLUMN,
  so apply a custom OTel schema before the first start.
  `data_import_and_export/opentelemetry.md#schema-evolution`

## 4. Index data in place

1. A secret for the storage (section 3).
2. A server or catalog for other databases and Iceberg.
3. A view over the source.
4. `CREATE INDEX ... USING inverted` on the view.
5. `REINDEX INDEX` or `reindex_interval` to follow changes.

Row identity comes from the source (`ctid` for PostgreSQL, the primary key for
ClickHouse, `key_columns` to override), see
`sql/indexes/inverted/external-data.md#external-databases`. Freshness is
documented on `sql/indexes/inverted/views.md#refreshing-the-index`; the
freshness section of external-data.md is stale.

## 5. Verify

- A read: `DESCRIBE SELECT * FROM read_parquet('<path>')` on the server that
  will read it.
- A secret: `SELECT * FROM which_secret('<path>', 's3')`.
- A server connection: query one table through it; `CREATE SERVER` itself
  fails when the remote is unreachable.
- A load: compare `count(*)` with the source, and refresh before searching.
