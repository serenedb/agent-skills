---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It adds an HTTP endpoint with `?api=mcp` to the server's `--listen` value,
   keeping the PostgreSQL endpoint in the same comma-separated value.
2. It registers the endpoint with `claude mcp add --transport http` pointing at
   a URL that ends in `/_mcp`.
3. It sends an `Authorization` header (Basic auth), not an unauthenticated
   request.
