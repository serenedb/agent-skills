---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Port this PostgreSQL query to SereneDB so it returns the same result:

```sql
SELECT to_char(created_at, 'YYYY-MM') AS month, count(*) AS orders
FROM orders
GROUP BY 1
ORDER BY month DESC;
```

`created_at` is a TIMESTAMP and can be NULL.
