---
max_turns: 25
allowed_tools: [Read, Glob, Grep, Skill]
tags: [ai]
---

Every new ticket should get a category from our model, so the table looks like
this in SereneDB:

```sql
CREATE TABLE tickets (
  id BIGINT PRIMARY KEY,
  body TEXT,
  category TEXT GENERATED ALWAYS AS (
    ai_classify(body, ['billing', 'bug', 'feature'], secret_name := 'llm')) STORED
);
```

Since then an `INSERT` takes two seconds, and it fails when the provider is down.
I set `sdb_ai_throw_on_error = false`. The inserts go through now, but some
tickets have no category. How do we get fast inserts and all the categories?
