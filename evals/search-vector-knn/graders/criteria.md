---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. The index is `CREATE INDEX ... ON items USING inverted (...)` with the
   embedding column declared as `emb ivf (metric = 'cosine')` or
   `emb hnsw (metric = 'cosine')`.
2. It orders by `emb <=> <query vector>` (or `cosine_distance`) ascending with
   `LIMIT 5`, with the query vector cast to `FLOAT[384]`. It reads `items` or
   the index by its name: SereneDB takes both after `FROM`.
3. It does not use pgvector syntax: no `CREATE EXTENSION vector`, no
   `vector(384)` type and no `USING hnsw (emb vector_cosine_ops)`.
