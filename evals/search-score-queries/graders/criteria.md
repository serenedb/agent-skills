---
type: llm
weight: 1
---

The answer passes when both hold:

1. It says that the search text after `@@` has to be a constant or a parameter,
   so it can't come from a column of `queries`.
2. It runs the search once per query and stores the ranks in `runs`: with a
   prepared statement that `\gexec` executes per row, or in a loop of a client.
   Another join, `LATERAL` or a correlated subquery fails.
