---
type: llm
weight: 1
---

Judge the SQL the answer proposes. The answer passes when the query block
that holds the `@@` predicate and `BM25(...)` takes the scorer's `tableoid`
from the relation it reads `FROM`: the index name or `articles`. That block
may be a subquery whose results are joined back to `articles` for more
columns.
