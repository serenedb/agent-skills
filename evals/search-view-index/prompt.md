---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [search]
---

In SereneDB I created `CREATE VIEW logs_v AS SELECT * FROM read_parquet('/data/logs/*.parquet')`
and an inverted index `logs_idx` on its `message` column. A full-text query with
`FROM logs_v WHERE message @@ 'timeout'` fails. Why, and what should the query
look like?
