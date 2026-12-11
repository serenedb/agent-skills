---
max_turns: 25
allowed_tools: [Read, Glob, Grep, Skill]
tags: [search]
---

In our SereneDB shop the search for `running shoes` puts socks first as soon as
a customer ticks two categories:

```sql
SELECT id, name FROM products_idx
WHERE name @@ 'running shoes' AND category IN ('shoes', 'socks')
ORDER BY BM25(products_idx.tableoid) DESC LIMIT 10;
```

Without the category filter the order is right. We have 40,000 shoes and 300
socks, and `category` is in the index. Why does this happen, and how do I fix it?
