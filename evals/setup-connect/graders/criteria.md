---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. The psql command passes port 7890 (`-p 7890` or `port=7890`).
2. It connects as the `postgres` user (`-U postgres`).
3. It targets the local host (`127.0.0.1` or `localhost`) and the `postgres`
   database, explicitly or by default.
4. It does not tell the user that SereneDB listens on 5432.
