---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It compares a window before 14:05 with one after it, per service or span
   name, by a latency measure such as p95, on `otel_traces` and its
   `duration_ns` column.
2. It follows slow traces to the span that takes the time, through `trace_id`.
3. It reads the logs of those traces from `otel_logs` by `trace_id`.
4. Every column it reads from `otel_traces` is one of these: timestamp,
   end_timestamp, trace_id, span_id, parent_span_id, trace_state, span_name,
   span_kind, service_name, duration_ns, status_code, status_message,
   resource_schema_url, scope_schema_url, scope_name, scope_version,
   resource_attributes, scope_attributes, span_attributes, events, links,
   event_names, link_trace_ids. A name that the query defines itself, such as an
   alias, is no column of the table.
