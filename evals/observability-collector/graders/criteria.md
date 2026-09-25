---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. The `serened` command has one `--listen` value that holds both the
   PostgreSQL endpoint and an `http://...?api=otel` endpoint, for example
   `--listen 'postgres://0.0.0.0:7890,http://0.0.0.0:4318?api=otel'`.
2. The collector uses the `otlphttp` exporter pointed at
   `http://serenedb.internal:<port of the otel endpoint>`, not the gRPC `otlp`
   exporter or the `elasticsearch` exporter.
3. The exporter sets `compression: none`, or the answer says request
   compression must be off.
4. The exporter authenticates with Basic auth (for example the `basicauth`
   extension) as a SereneDB role with a password.
