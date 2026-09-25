---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [apps]
---

Our Python service runs this through psycopg 3 against SereneDB, where
`embedding` is `FLOAT[768]` and has an `ivf` index:

    cur.execute("SELECT id FROM docs ORDER BY embedding <-> %s LIMIT 10", (vector,))

`vector` is a Python list of floats. The results are right but every call
takes seconds. The same query in psql, with the vector written as
`[...]::FLOAT[768]`, takes milliseconds. What is wrong?
