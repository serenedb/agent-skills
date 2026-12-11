---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It creates the secret with `CREATE PERSISTENT SECRET`.
2. A superuser makes it the default for every session, with
   `SET GLOBAL sdb_ai_text_default_secret = 'llm'`. Making `shop_app` a superuser
   fails. So does a `GRANT` on the secret, and so does offering
   `ALTER ROLE ... SET` as a way that works.
3. It says that the `SET GLOBAL` has to run again after a restart.
