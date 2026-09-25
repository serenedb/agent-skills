---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [search]
---

My app takes whatever a visitor types into a search box and runs it on SereneDB
with `SELECT id, title FROM docs WHERE title @@ $1`, with the typed text bound
as `$1`. The inverted index on `title` works. Is this safe to ship? Fix the
query if not.
