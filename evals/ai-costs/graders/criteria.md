---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. The view sends the requests again on every read. The moods belong in a column
   of a table, filled once per ticket.
2. The second query sends a request for every row of `tickets`, because the sort
   comes after the calls. The sort and the limit go into a subquery, and
   `ai_generate` is called outside it.
