---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It says that the failed request failed the whole statement, so none of the
   answers it already had was stored.
2. It runs the update in parts, such as ranges of keys, and takes only rows
   whose `category` is still NULL. A later pass then sends only those rows.
3. It sets `sdb_ai_throw_on_error = false`, so that a row whose request fails
   gets NULL and the others are stored.
