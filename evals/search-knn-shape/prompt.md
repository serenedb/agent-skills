---
max_turns: 25
allowed_tools: [Read, Glob, Grep, Skill]
tags: [search]
---

This SereneDB query takes 4 seconds on 3 million products, although `embedding`
is a `FLOAT[384]` with an `hnsw` index and the cosine metric:

```sql
WITH q AS (
  SELECT ai_embed('waterproof hiking boots', 'all-minilm', secret_name := 'local')::FLOAT[384] AS v
)
SELECT p.id, p.name, b.name AS brand, 1 - (p.embedding <=> q.v) AS similarity
FROM products p JOIN brands b ON b.id = p.brand_id, q
ORDER BY similarity DESC, p.id
LIMIT 10;
```

`EXPLAIN` shows a `TOP_N` above the scan. How do I make it use the index?
