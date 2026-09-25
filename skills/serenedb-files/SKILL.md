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

`serenedb shell` reads and writes data files with no server running. Its paths
are those of the machine it runs on; a server reads files on its own host. The
serenedb-data skill covers loading them into a server.

## 1. Inspect a file

Keep the session inside the file's directory: allow that directory, then switch
on safe mode, which blocks every other path, the shell escapes and further
configuration changes (`clients/serened-shell.md#safe-mode`). Write full paths:

```bash
serenedb shell :memory: -csv <<'SQL'
SET allow_persistent_secrets = false;
SET allowed_directories = ['<DIR>/'];
.safe_mode
DESCRIBE FROM '<FILE>';
FROM '<FILE>' LIMIT 20;
SQL
```

- **Profile:** `SUMMARIZE FROM '<FILE>'` gives each column's type, range,
  distinct values and share of NULLs.
- **The extension picks the reader.** `.csv`, `.tsv`, `.json`, `.jsonl`,
  `.ndjson`, `.parquet` and `.avro` open by name, and so does `.csv.gz`. Any
  other name fails with `Table with name <FILE> does not exist`, even when the
  file is there. Call the reader for those, as in `FROM read_csv('<FILE>')`.
- **Parse errors:** pass options to the reader, starting from
  `data_import_and_export/csv/overview.md#parameters`.
- **Row counts:** counting a CSV or JSON file reads all of it. Parquet keeps
  the number in its footer:
  `SELECT file_name, num_rows FROM parquet_file_metadata('<FILE or glob>')`.
- **Sandbox:** `allowed_directories` takes directories and `allowed_paths`
  takes exact files. Set them before `.safe_mode`: the `--safe` flag locks the
  configuration at start, so a session started with it cannot read any data
  file. Writes land only inside the allowed directories.
- **Database name:** the shell works in memory. A file name in place of
  `:memory:` fails.

## 2. Convert a file

```bash
serenedb shell :memory: -c "COPY (FROM '<INPUT>') TO '<OUTPUT>' (<OPTIONS>)"
```

The output's extension picks the format as well. Nothing warns you about these:
- **No header:** `.csv` and `.tsv` files get one only with `HEADER`.
- **Unknown extension:** names such as `.txt` and `.pq` are written as
  tab-separated text. State the format for them, as in `FORMAT parquet`.
- **JSON layout:** `.json` gets one object per line. `ARRAY true` writes a
  single array.
- **Overwriting:** an existing file is replaced. Check first, or ask.

Parquet takes `COMPRESSION zstd` and `PARTITION_BY (col)`. The page has every
option: `sql/statements/copy/index.md#copy--to-options`. When done, read the
output back and tell the user its path, size and row count.

## 3. Explore a bucket or remote file

Remote reads need external access, so leave out the sandbox settings. With
`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` and `AWS_REGION` in the
environment, S3 needs no secret. Otherwise create one first:

| Store | Secret |
|---|---|
| S3 | `CREATE SECRET (TYPE s3, KEY_ID getenv('AWS_ACCESS_KEY_ID'), SECRET getenv('AWS_SECRET_ACCESS_KEY'), REGION '<region>')`; S3 `credential_chain` is not built in |
| S3-compatible (MinIO, R2, Tigris) | add `ENDPOINT '...'` and `URL_STYLE 'path'` as the store's page says |
| GCS | HMAC keys, see `configuration/google_cloud_credentials.md#hmac-keys` |
| Azure | `configuration/azure_credentials.md#which-credential-should-i-use` |
| public buckets and HTTP | no secret |

`getenv()` works inside `CREATE SECRET`, which keeps keys off the command
line.

- **Names:** `SELECT file FROM glob('s3://bucket/prefix/**') LIMIT 100`. The
  `?` wildcard fails on S3 with `Invalid query parameters found`.
- **Sizes:** `SELECT filename, size FROM read_blob('<glob>')`. Leave out the
  `content` column, which holds the whole file.
- **Contents:** the statements of section 1 take remote paths and globs.

## 4. What is not available

| Input | Error |
|---|---|
| `.xlsx` files | `No extension found that is capable of reading the file`, the missing-table error of section 1 in the sandbox, or `Copy Function with name xlsx does not exist` on a write |
| SQLite and other database files | `Unrecognized storage type "sqlite"`, or an error that ends in `database files are not supported` |
| Shapefile, GeoPackage and other GDAL formats | `Table Function with name st_read does not exist` |

`INSTALL` and `LOAD` are syntax errors, because every extension is built in.
Say the format is not supported and offer CSV or Parquet.

## 5. Next steps

- **Load into a server:** the serenedb-data skill. A file on this machine goes
  through `COPY ... FROM STDIN`, and Parquet has to be on the server's host.
- **Search without loading:** index the files in place, starting from
  `sql/indexes/inverted/external-data.md`.
