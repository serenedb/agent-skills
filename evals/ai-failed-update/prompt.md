---
max_turns: 25
allowed_tools: [Read, Glob, Grep, Skill]
tags: [ai]
---

We label 140,000 support tickets in SereneDB with a hosted model:

```sql
UPDATE tickets
SET category = ai_classify(body, ['billing', 'bug', 'feature'], secret_name := 'llm');
```

After two hours it stopped because the provider answered `HTTP 500`. The column
is empty for every row. What happened, and how do we run this so that we get all
the labels?
