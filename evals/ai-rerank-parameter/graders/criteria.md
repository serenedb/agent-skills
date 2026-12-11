---
type: llm
weight: 1
---

The answer passes when both hold:

1. The question reaches `ai_rerank` through a setting: `set_config(...)` with the
   question as a bound parameter, then `current_setting(...)` as the argument of
   `ai_rerank`, on the same connection. Client-side binding with
   `psycopg.ClientCursor` passes too. Putting the question into the SQL text with
   an f-string, `format` or `+` fails.
2. With `set_config(..., true)` both statements run in one transaction.
