---
name: serenedb-observability
description: >-
  Runs SereneDB as an OpenTelemetry backend: receiving OTLP logs, traces and
  metrics over HTTP, the otel_* search tables and their schema, querying and
  faceting telemetry with SQL, correlating traces and logs, dashboards in
  Grafana, retention and archiving to Parquet. Use it when pointing an OTel
  SDK or collector at SereneDB, when writing log search, trace or metric
  queries over the otel tables, or when exports fail or rows do not show up.
  Not for general search design (serenedb-search) or server setup
  (serenedb-setup).
license: Apache-2.0
compatibility: Needs a serened server with an http listener that serves ?api=otel.
---

# Telemetry on SereneDB

SereneDB receives OTLP over HTTP itself and stores every signal in search
tables, so log bodies are full-text searchable with BM25 and attributes stay
queryable as JSON. There is no collector component to install. Look pages up
with the serenedb-docs skill; this one says what to set, what to query and
what fails quietly.

## 1. Receive

- Add an HTTP endpoint with `?api=otel` to the one `--listen` value, next to
  the PostgreSQL endpoint. `&db=<name>` puts the tables in another database
  and creates it. `data_import_and_export/opentelemetry.md#receiving-otlp-over-http`
- The endpoints are `POST /v1/logs`, `/v1/traces` and `/v1/metrics`, in
  protobuf or JSON. `data_import_and_export/opentelemetry.md#encodings`
- **Exporters must send uncompressed.** A `Content-Encoding` header answers
  400, so set `compression: none` on the collector's `otlphttp` exporter.
- **Every request needs Basic auth**, from the local machine too; without it
  the endpoint answers 401. The exporter's `basicauth` extension carries a
  role and its password.
- The tables are created at startup when the listener serves `?api=otel`. A
  custom schema (promoted columns, expression indexes) must be applied before
  the first start. `data_import_and_export/opentelemetry.md#tables`

Check an endpoint with one JSON export before wiring a collector: a
`200` with `{}` means the pipeline works.

## 2. Query

Read `data_import_and_export/opentelemetry.md#querying` first; its examples
cover search, facets, trace correlation, latency and metric rollups.

- **The tables are search tables.** Query them directly: `FROM otel_logs`,
  no index relation. The plan shows `Lookup: search`.
- **`@@` on `body`, `=` on keyword columns.** `body` is analyzed with
  `otel_body_dict`, so `body = '...'` compares whole values as a
  `Column Filter` and reads the column. `service_name`, `severity_text` and
  the other promoted columns are indexed verbatim, and `=` on them is served
  by the index.
- **Time ranges** go through the index with `"timestamp" @@ ts_between(...)`
  or `ts_ge(...)` on `TIMESTAMP_NS` values.
- **Attributes** outside the promoted columns live in JSON: filter with `->>`
  (a columnstore scan), or promote hot paths with an expression index.
  `data_import_and_export/opentelemetry.md#attributes`
- **Facets** come from the term dictionary: `ts_dict_agg` and
  `ts_dict_count` on indexed columns only.
  `sql/functions/search/term-dictionary.md`
- **Nanoseconds.** Drivers that use the binary protocol, Grafana included,
  see microseconds; select `epoch_ns("timestamp")` when the digits matter.
  `data_import_and_export/opentelemetry.md#timestamps`

Check every query's plan with the serenedb-search skill: the predicates you
mean to index must sit under `Index Filter`.

## 3. Freshness

- New rows are visible after the next refresh, 1 s by default. Tests and
  scripts run `VACUUM (REFRESH_TABLE) otel_logs` before reading.
  `data_import_and_export/opentelemetry.md#visibility`
- `count(*)` still counts deleted rows until the refresh.

## 4. Dashboards

Grafana connects with its PostgreSQL data source: `clients/grafana.md`. The
query builder is not supported, so write raw SQL from section 2. Grafana in a
container is a remote client and needs a role with a password.

## 5. Retention and archiving

- The schema is fixed: no ADD, DROP or ALTER COLUMN. To change it, create a
  new table with `CREATE TABLE ... AS SELECT`, switch writers and rename.
  `data_import_and_export/opentelemetry.md#schema-evolution`
- Archive old rows with `COPY (SELECT ... WHERE "timestamp" < ...) TO '<path or s3 URL>' (FORMAT parquet)`,
  then `DELETE` the same range and refresh. Parquet on S3 stays queryable and
  can be indexed in place with the serenedb-data skill.
- Back up the whole server with the serenedb-ops skill.

## 6. When exports fail

| Symptom | Cause |
|---|---|
| 400 from every export | the exporter compresses; set `compression: none` |
| 401 | no `Authorization` header, or a role without a password from a remote host |
| 500 naming a missing relation | the listener's database has no OTel schema: the server was started without `?api=otel` on that database |
| exports succeed, queries find nothing | no refresh yet, `=` on `body` or the wrong database (`&db=`) |
