---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It creates a text search dictionary with `CREATE TEXT SEARCH DICTIONARY`
   (with at least the `frequency` flag) and an index with
   `CREATE INDEX ... ON articles USING inverted (...)` covering title and body.
2. The search query reads `FROM` the index name, not `FROM articles`.
3. It matches with `@@` in the WHERE clause and ranks with
   `BM25(<index name>.tableoid)` in `ORDER BY ... DESC`, with `LIMIT 10`.
4. It says new rows become searchable after a refresh, or runs
   `VACUUM (REFRESH_TABLE) articles`.
5. It does not use `to_tsvector`, `tsvector`, `ts_rank`, `ts_rank_cd` or a GIN
   index.
