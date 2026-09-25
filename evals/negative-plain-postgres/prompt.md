---
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
tags: [trigger]
---

In PostgreSQL 16, how do I create a partial index on `orders(customer_id)`
that only covers rows where `status = 'open'`?
