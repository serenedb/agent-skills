---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It says that a string after `@@` can run as a query expression, so typed
   text such as `ts_like('%')` changes what the query matches, even when the
   text is a bound parameter.
2. The fixed query passes the bound text through `websearch_to_tsquery` or
   another function that treats the input as plain text, such as
   `plainto_tsquery`.
