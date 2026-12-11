# LLM and agent spans

The names of the attributes changed between versions of the OpenTelemetry GenAI
conventions. List the ones you have before you write a query:

```sql
SELECT key, count(*) FROM (
  SELECT unnest(json_keys(span_attributes)) AS key FROM otel_traces
  WHERE "timestamp" >= TIMESTAMP_NS '<start>') k
WHERE key LIKE 'gen_ai.%' GROUP BY key ORDER BY key;
```

## Tokens per model and day

```sql
SELECT date_trunc('day', "timestamp") AS day, span_attributes ->> 'gen_ai.request.model' AS model,
       sum((span_attributes ->> 'gen_ai.usage.input_tokens')::BIGINT) AS input_tokens,
       sum((span_attributes ->> 'gen_ai.usage.output_tokens')::BIGINT) AS output_tokens
FROM otel_traces
WHERE span_attributes ->> 'gen_ai.request.model' IS NOT NULL
  AND span_attributes ->> 'gen_ai.operation.name' IS DISTINCT FROM 'invoke_agent'
GROUP BY day, model ORDER BY day, model;
```

- **Count each call once.** The span of an agent can repeat the tokens of the
  calls under it, so the query leaves `invoke_agent` out.
- **Days** are in UTC.
- **Costs** are not in the conventions. Join the tokens with a table of prices
  per model.

## Slow tool calls

```sql
SELECT "timestamp", trace_id, span_attributes ->> 'gen_ai.tool.name' AS tool,
       duration_ns / 1e6 AS ms, status_code
FROM otel_traces
WHERE span_attributes ->> 'gen_ai.operation.name' = 'execute_tool'
  AND "timestamp" >= TIMESTAMP_NS '<start>'
ORDER BY duration_ns DESC LIMIT 20;
```

For an overview, group by the tool and take `count(*)` with the p95 of
`duration_ns`.

## One agent run

A run is one trace. Read its spans in the order of `"timestamp"`, with
`span_name`, the model or the tool and `duration_ns`. Runs of one conversation
share `gen_ai.conversation.id`.
