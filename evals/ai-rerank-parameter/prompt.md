---
max_turns: 25
allowed_tools: [Read, Glob, Grep, Skill]
tags: [ai]
---

Our Python app reranks search results in SereneDB:

```python
cur.execute("""
    SELECT id, ai_rerank(%s, body, secret_name := 'llm') AS score
    FROM (SELECT id, body FROM docs_idx WHERE body @@ plainto_tsquery(%s)
          ORDER BY BM25(docs_idx.tableoid) DESC LIMIT 20) t
    ORDER BY score DESC
""", (question, question))
```

With psycopg 3 it fails with `ai_rerank: "query" parameter must be a constant
value`. How do I pass the user's question?
