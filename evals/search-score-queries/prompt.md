---
max_turns: 25
allowed_tools: [Read, Glob, Grep, Skill]
tags: [search]
---

I want to measure our product search in SereneDB. `queries(qid, text)` holds 50
search texts, and this should store the top ten of each:

```sql
INSERT INTO runs
SELECT 'baseline', q.qid, t.id, t.rank
FROM queries q, LATERAL (
  SELECT id, ROW_NUMBER() OVER (ORDER BY BM25(products_idx.tableoid) DESC) AS rank
  FROM products_idx WHERE name @@ plainto_tsquery(q.text) LIMIT 10
) t;
```

It fails with `TSQUERY expression evaluated outside an @@ match against an
inverted-indexed column`, although `name` is indexed. How do I fill `runs`?
