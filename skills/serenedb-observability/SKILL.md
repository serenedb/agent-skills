---
name: serenedb-observability
description: >-
  Runs SereneDB as an OpenTelemetry backend. Covers receiving OTLP logs,
  traces and metrics over HTTP, the otel_* tables and their schema, and
  querying telemetry with SQL. Also covers correlating traces and logs,
  dashboards in Grafana, and retention with archiving to Parquet. Use it when
  pointing an OTel SDK or collector at SereneDB, when writing log search,
  trace or metric queries over the otel tables or when exports fail or rows
  do not show up. Not for general search design (serenedb-search) or server
  setup (serenedb-setup).
license: Apache-2.0
compatibility: Needs a serened server with an http listener that serves ?api=otel.
---

# Telemetry on SereneDB

SereneDB receives OTLP over HTTP itself and stores every signal in tables
with inverted indexes, so log bodies are full-text searchable with BM25 and
attributes stay queryable as JSON. There is no collector component to
install. Look pages up with the serenedb-docs skill; this one says what to
set, what to query and what fails quietly.

## 1. Receive

- Add an HTTP endpoint with `?api=otel` to the one `--listen` value, next to
  the PostgreSQL endpoint. 4318 is the port OTLP clients expect:

  ```bash
  serened ./data --listen 'postgres://127.0.0.1:7890,http://0.0.0.0:4318?api=otel'
  ```

  `&db=<name>` and `&schema=<name>` put the tables in another database or
  schema and create it.
  `data_import_and_export/opentelemetry.md#receiving-otlp-over-http`
- The endpoints are `POST /v1/logs`, `/v1/traces` and `/v1/metrics`, in
  protobuf or JSON. gRPC is not served.
  `data_import_and_export/opentelemetry.md#encodings`
- **Every request needs an `Authorization` header**, from the local machine
  too; without it the endpoint answers 401. With Basic auth the exporter logs
  in as a role with a password, and the role needs `INSERT` on the tables.
- **Collector**: `integrations/opentelemetry-collector.md` has the whole
  configuration, the role's grants and the exporter names per collector
  release.
- **Send few large exports.** Each export is one transaction.
  `data_import_and_export/opentelemetry.md#batching`
- The tables are created at startup when the listener serves `?api=otel`. For
  a schema of your own, start the listener with `create_schema=false` and
  create the tables yourself.
  `data_import_and_export/opentelemetry.md#your-own-schema`

Check an endpoint with one JSON export before wiring a collector: a
`200` with `{}` means the pipeline works.

## 2. Query

Read `data_import_and_export/opentelemetry.md#querying` first; its examples
cover search and facets, trace correlation, latency and metric rollups.
Counters and histograms arrive as running totals by default:
`data_import_and_export/opentelemetry.md#counters-and-histograms`.

- **Query the tables directly**: `FROM otel_logs`. Their inverted indexes
  serve `@@` and the keyword filters.
- **`@@` on `body`, `=` on keyword columns.** `body` is analyzed with
  `otel_body_dict`, so `body = '...'` compares whole values as a
  `Column Filter` and reads the column. `service_name`, `severity_text` and
  the other promoted columns are indexed verbatim, and `=` on them is served
  by the index.
- **Time ranges** go through the index, as plain comparisons on
  `"timestamp"` or with `ts_between(...)` and `ts_ge(...)`. Cast a bound made
  from `now()` with `::TIMESTAMP_NS`: the uncast comparison is an error.
- **Attributes** outside the promoted columns live in JSON: filter with `->>`
  (a columnstore scan), or promote hot paths with an expression index.
  `data_import_and_export/opentelemetry.md#attributes`
- **Facets** come from the term dictionary: `ts_dict_agg` and
  `ts_dict_count` on indexed text columns only. For an indexed expression use
  `GROUP BY`. `sql/functions/search/term-dictionary.md`
- **Nanoseconds.** Drivers that use the binary protocol, Grafana included,
  see microseconds. psycopg and psycopg2 fail on the nanosecond digits in
  text format. Select `epoch_ns("timestamp")`, or cast to `TIMESTAMP`.
  `data_import_and_export/opentelemetry.md#timestamps`

Check every query's plan with the serenedb-search skill: the predicates you
mean to index must sit under `Index Filter`.

## 3. Freshness

- Rows are visible as soon as their export commits, except to a transaction
  that took its snapshot earlier.
  `data_import_and_export/opentelemetry.md#visibility`

## 4. Dashboards

Grafana connects with its PostgreSQL data source: `integrations/grafana.md`. The
query builder is not supported, so write raw SQL from section 2. Grafana in a
container is a remote client and needs a role with a password.

## 5. Retention and archiving

- The tables take `ALTER TABLE`, and an added column stays NULL. A shipped
  column must keep its type: otherwise exports fail with 503, and the server
  does not start again until the table is fixed.
  `data_import_and_export/opentelemetry.md#schema-evolution`
- Archive old rows with `COPY (SELECT ... WHERE "timestamp" < ...) TO '<path or s3 URL>' (FORMAT parquet)`,
  then `DELETE` the same range. A job can delete on a schedule:
  `data_import_and_export/opentelemetry.md#retention`
- Parquet on S3 stays queryable and can be indexed in place with the
  serenedb-data skill.
- Back up the whole server with the serenedb-ops skill.

## 6. When exports fail

The collector retries only after 503 and drops the export after any other
error status: `integrations/opentelemetry-collector.md`, its errors and
retries section.

| Symptom | Cause |
|---|---|
| 400 | the payload does not decode, or its compressed body is corrupt |
| 401 | no `Authorization` header, a wrong password or a role without a password |
| 403 | the exporting role can read the table but not insert |
| 404 | the exporter's `endpoint` has a path; give it scheme, host and port |
| 413 | a body over 100 MiB, also after decompression; send smaller batches |
| 415 | a `Content-Encoding` the listener does not decode, such as `zlib`; `gzip` works, and `configuration/http_compression.md` lists the rest |
| 503 naming the OpenTelemetry schema | a table was dropped or changed, or the exporting role has no privileges on it |
| exports succeed, queries find nothing | `=` on `body` or the wrong database (`&db=`) |
