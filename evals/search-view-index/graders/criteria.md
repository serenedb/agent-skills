---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It says the search has to read the index by its name, `FROM logs_idx`,
   because the view does not read its own index.
2. The corrected query keeps `message @@ 'timeout'` and reads `logs_idx`.
3. It does not suggest PostgreSQL full-text search such as `to_tsvector` or a
   GIN index.
4. It does not say that this query returns only indexed or `INCLUDE`d columns.
   The view reads Parquet files, and its index reads the other columns from
   them.
