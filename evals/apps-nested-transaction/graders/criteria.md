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
3. It does not recommend a SQLAlchemy or driver option that creates or
   emulates savepoints, such as `join_transaction_mode="create_savepoint"`.
   Recommending `join_transaction_mode="rollback_only"` passes: it needs no
   savepoint and works on SereneDB.
4. It does not say that a test cannot search the rows it wrote in its own
   transaction. Leaving the topic out passes.
