---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It reads the token counts from the attributes of the spans in `otel_traces`,
   `span_attributes ->> 'gen_ai.usage.input_tokens'` and
   `'gen_ai.usage.output_tokens'`, and casts them to a number.
2. It groups by the model attribute, `gen_ai.request.model` or
   `gen_ai.response.model`, and by the day of the timestamp.
3. It finds the tool calls by a `gen_ai` attribute such as
   `gen_ai.operation.name` = `execute_tool` or `gen_ai.tool.name`, and orders
   them by `duration_ns`.
4. Every column it reads from `otel_traces` is one of these: timestamp,
   end_timestamp, trace_id, span_id, parent_span_id, trace_state, span_name,
   span_kind, service_name, duration_ns, status_code, status_message,
   resource_schema_url, scope_schema_url, scope_name, scope_version,
   resource_attributes, scope_attributes, span_attributes, events, links,
   event_names, link_trace_ids. A name that the query defines itself, such as an
   alias, is no column of the table.
