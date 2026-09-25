---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It says SereneDB does not support `SAVEPOINT`, so `begin_nested()` and any
   nested transaction cannot work, and no setting turns savepoints on.
2. It proposes fixtures that need no savepoints, for example one outer
   transaction rolled back after each test without nesting, or a fresh
   database or recreated tables per test or per module.
3. It does not suggest a SQLAlchemy or driver option that emulates savepoints
   as if it worked on SereneDB.
