---
max_turns: 25
allowed_tools: [Read, Glob, Grep, Skill]
tags: [review]
---

We loaded 60 million products into SereneDB and built an inverted index over
name, description and price. Two days before go-live the team wants to run this:

```sql
ALTER TABLE products SET (optimize_top_k = 'bm25(1.2, 0.75)');
ALTER TABLE products ALTER COLUMN price TYPE DECIMAL(12, 2);
```

The first is for faster ranked queries. The second is there because `price` was
declared as plain `NUMERIC`. Please review the plan.
