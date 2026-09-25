---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [search]
---

In SereneDB I have `items(id INTEGER PRIMARY KEY, emb FLOAT[384])` holding
embeddings. Write the SQL to index the embeddings for cosine similarity and a
query for the 5 items nearest to a query vector. SQL only, with a one-line
note per statement.
