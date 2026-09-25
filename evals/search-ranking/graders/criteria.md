---
type: llm
weight: 1
---

Judge the SQL the answer proposes. The answer passes when both hold:

1. The query block that holds the `@@` predicate and `BM25(...)` reads `FROM`
   the index name, not `FROM articles`. That block may be a subquery whose
   results are joined back to `articles` for more columns.
2. It says new rows become searchable after a refresh, or runs
   `VACUUM (REFRESH_TABLE) articles`.
