# Finding the cause of an incident

Replace the names in angle brackets. Times are in UTC, such as
`'2026-12-11 14:05:00'`. Keep the time window in every query, since it goes
through the index.

## 1. Which operation got slower

```sql
SELECT service_name, span_name,
       count(*) FILTER (WHERE "timestamp" < TIMESTAMP_NS '<start>') AS spans_before,
       count(*) FILTER (WHERE "timestamp" >= TIMESTAMP_NS '<start>') AS spans_after,
       quantile_cont(duration_ns, 0.95) FILTER (WHERE "timestamp" < TIMESTAMP_NS '<start>') / 1e6 AS p95_before_ms,
       quantile_cont(duration_ns, 0.95) FILTER (WHERE "timestamp" >= TIMESTAMP_NS '<start>') / 1e6 AS p95_after_ms
FROM otel_traces
WHERE "timestamp" BETWEEN TIMESTAMP_NS '<30 minutes before>' AND TIMESTAMP_NS '<30 minutes after>'
GROUP BY service_name, span_name
ORDER BY p95_after_ms - p95_before_ms DESC NULLS LAST LIMIT 20;
```

- Skip rows with only a few spans.
- Several operations of one request usually rise together. Step 2 tells which
  of them causes it.
- Errors: the same query with `count(*) FILTER (WHERE status_code = 'Error')`.
- A service whose spans stop after the start may be down, so compare both
  counts.

## 2. Where the time goes

A parent contains the time of its children. Subtract them to get the time a span
spends itself. It is negative when children ran in parallel.

```sql
WITH slow AS (
  SELECT trace_id FROM otel_traces
  WHERE service_name = '<service>' AND span_name = '<span>' AND "timestamp" >= TIMESTAMP_NS '<start>'
  ORDER BY duration_ns DESC LIMIT 20
), spans AS (
  SELECT * FROM otel_traces
  WHERE trace_id IN (SELECT trace_id FROM slow) AND "timestamp" >= TIMESTAMP_NS '<start>'
), children AS (
  SELECT trace_id, parent_span_id, sum(duration_ns) AS ns FROM spans GROUP BY trace_id, parent_span_id
)
SELECT s.service_name, s.span_name, count(*) AS spans,
       avg(s.duration_ns - coalesce(c.ns, 0)) / 1e6 AS own_ms
FROM spans s LEFT JOIN children c ON c.trace_id = s.trace_id AND c.parent_span_id = s.span_id
GROUP BY s.service_name, s.span_name ORDER BY own_ms DESC;
```

Run it for the window before the start as well, to see which of these times is
new.

## 3. What the slow spans share

Take the span with the most time of its own and try every attribute at once. A
value whose p95 stands out, next to others that stay fast, points to the cause.

```sql
SELECT key, span_attributes ->> key AS value, count(*) AS spans,
       quantile_cont(duration_ns, 0.95) / 1e6 AS p95_ms
FROM (SELECT unnest(json_keys(span_attributes)) AS key, span_attributes, duration_ns
      FROM otel_traces
      WHERE service_name = '<service>' AND span_name = '<span>' AND "timestamp" >= TIMESTAMP_NS '<start>') s
GROUP BY key, value HAVING count(*) > 20
ORDER BY p95_ms DESC LIMIT 20;
```

Do the same with `resource_attributes`, which holds the host and the version of
the service.

## 4. What the logs say

```sql
WITH slow AS (
  SELECT trace_id FROM otel_traces
  WHERE service_name = '<service>' AND span_name = '<span>' AND "timestamp" >= TIMESTAMP_NS '<start>'
  ORDER BY duration_ns DESC LIMIT 20
)
SELECT service_name, severity_text, body, count(*) AS lines, min("timestamp") AS first_seen
FROM otel_logs
WHERE trace_id IN (SELECT trace_id FROM slow) AND "timestamp" >= TIMESTAMP_NS '<start>'
GROUP BY service_name, severity_text, body ORDER BY lines DESC LIMIT 20;
```

Without trace ids in the logs, search `body` in the window with `@@` and look
for messages that first appear after the start.

## 5. Whether a resource is exhausted

```sql
SELECT date_trunc('minute', "timestamp") AS minute, metric_name, max(value) AS value
FROM otel_metrics_gauge
WHERE service_name = '<service>' AND "timestamp" BETWEEN TIMESTAMP_NS '<30 minutes before>' AND TIMESTAMP_NS '<30 minutes after>'
GROUP BY minute, metric_name ORDER BY metric_name, minute;
```

Counters and histograms are running totals, so compute their differences:
`data_import_and_export/opentelemetry.md#counters-and-histograms`.

## 6. Say what you know

Name a cause only with the trace, log line or metric that shows it. Give the
query with each finding, so that the user can repeat it. When two causes fit,
name both and the query that tells them apart.
