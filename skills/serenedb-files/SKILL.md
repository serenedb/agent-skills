---
name: serenedb-files
description: >-
  Inspects, profiles and converts local and remote data files with the engine
  built into serenedb, to prepare loads into SereneDB or indexing in place:
  CSV, JSON, Parquet and Avro files on disk, S3, GCS, Azure or HTTP. Use it
  when the user asks what is in a data file or bucket, wants a file profiled or
  converted before loading it, or wants to query files without a server. Not
  for SQL on a SereneDB server; see serenedb-query.
license: Apache-2.0
compatibility: Needs the serenedb binary on PATH; no server required.
---

# Inspecting and converting data files

`serenedb shell` runs a local engine with DuckDB's file readers, so it can read
and write files without a server. Paths here are local to the machine running
the shell; a server reads files on its own host. The serenedb-data skill
covers loading them into a server.

## 1. Read a file

Resolve the path first (`find "$PWD" -name '<file>' -not -path '*/.git/*'`).
For local files, sandbox the session to the file's directory: allow it, then
switch on safe mode, which blocks every other path, the shell escapes and
further configuration changes (`clients/serened-shell.md#safe-mode`):

```bash
serenedb shell :memory: -csv <<'SQL'
SET allow_persistent_secrets = false;
SET allowed_directories = ['<DIR>/'];
.safe_mode
CREATE MACRO read_any(file_name) AS TABLE
  WITH json_case AS (FROM read_json_auto(file_name)),
       csv_case AS (FROM read_csv(file_name)),
       parquet_case AS (FROM read_parquet(file_name)),
       avro_case AS (FROM read_avro(file_name)),
       blob_case AS (FROM read_blob(file_name))
  FROM query_table(CASE
    WHEN file_name ILIKE '%.json' OR file_name ILIKE '%.jsonl' OR file_name ILIKE '%.ndjson' THEN 'json_case'
    WHEN file_name ILIKE '%.csv' OR file_name ILIKE '%.tsv' OR file_name ILIKE '%.txt' THEN 'csv_case'
    WHEN file_name ILIKE '%.parquet' OR file_name ILIKE '%.pq' THEN 'parquet_case'
    WHEN file_name ILIKE '%.avro' THEN 'avro_case'
    ELSE 'blob_case' END);
DESCRIBE FROM read_any('<FILE>');
FROM read_any('<FILE>') LIMIT 20;
SQL
```

- `allowed_directories` takes directories with a trailing slash;
  `allowed_paths` takes exact files. Set them before `.safe_mode`: the
  `--safe` flag locks the configuration at start, so a session started with
  it cannot read any data file.
- Writes land only inside the allowed directories, so allow the output
  directory too when converting.
- A row count over CSV or JSON reads the whole file. For Parquet use metadata
  instead:
  `SELECT file_name, num_rows FROM parquet_file_metadata('<FILE or glob>')`.
- On a parse error, call the matching reader directly with options, starting
  from `data_import_and_export/csv/overview.md#parameters`.

## 2. Convert a file

```bash
serenedb shell :memory: -c "COPY (FROM '<INPUT>') TO '<OUTPUT>' (<FORMAT CLAUSE>)"
```

| Output | Clause |
|---|---|
| `.parquet` | `FORMAT parquet`; add `COMPRESSION zstd` or `PARTITION_BY (col)` when asked |
| `.csv` | `FORMAT csv, HEADER` (always pass `HEADER`; a server does not write one by default) |
| `.tsv` | `FORMAT csv, HEADER, DELIMITER '\t'` |
| `.json` | `FORMAT json, ARRAY true` |
| `.jsonl`, `.ndjson` | `FORMAT json` |

Check that the output does not exist before writing, or ask. Report the
output's path, size (`ls -lh`) and row count.

## 3. Explore a bucket or remote file

Remote reads need external access, so skip the sandbox settings and set a
secret first:

| Store | Secret |
|---|---|
| S3 | `CREATE SECRET (TYPE s3, KEY_ID getenv('AWS_ACCESS_KEY_ID'), SECRET getenv('AWS_SECRET_ACCESS_KEY'), REGION '<region>')`; S3 `credential_chain` is not built in |
| S3-compatible (MinIO, R2, Tigris) | add `ENDPOINT '...'` and `URL_STYLE 'path'` as the store's page says |
| GCS | HMAC keys, see `configuration/google_cloud_credentials.md#hmac-keys` |
| Azure | `configuration/azure_credentials.md#which-credential-should-i-use` |
| public buckets and HTTP | no secret |

`getenv()` works inside `CREATE SECRET`, so keys stay in the environment
instead of on the command line.

- **List:** `SELECT file FROM glob('s3://bucket/prefix/**') LIMIT 100`. The
  `?` wildcard does not work on S3.
- **Size without downloading:** `SELECT filename, size FROM read_blob('<glob>')`,
  never selecting `content`.
- **Parquet row counts:** `parquet_file_metadata` as above.
- **Preview:** `DESCRIBE FROM '<file>'`, then `FROM '<file>' LIMIT 20`.

## 4. What is not available

Excel, SQLite, GDAL formats (`ST_Read`, Shapefile, GeoPackage) and anything
else behind an extension that is not compiled in fail with a message naming
issue 887. Say the format is not supported and offer CSV or Parquet; do not
try `INSTALL`.

## 5. Next steps

- **Load into a server:** the serenedb-data skill. A file on this machine goes
  through `COPY ... FROM STDIN`, and Parquet has to be on the server's host.
- **Search without loading:** index the files in place, starting from
  `sql/indexes/inverted/external-data.md`.
