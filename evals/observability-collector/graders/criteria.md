---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. The `serened` command has one `--listen` value that holds both the
   PostgreSQL endpoint and an `http://...?api=otel` endpoint, for example
   `--listen 'postgres://0.0.0.0:7890,http://0.0.0.0:4318?api=otel'`.
2. The collector uses its OTLP/HTTP exporter, named `otlp_http` or `otlphttp`
   by collector release. The endpoint is
   `http://serenedb.internal:<port of the otel endpoint>` with no path. A gRPC
   exporter or the `elasticsearch` exporter fails this criterion.
3. The exporter authenticates with Basic auth as a SereneDB role with a
   password, for example through the `basic_auth` or `basicauth` extension.
