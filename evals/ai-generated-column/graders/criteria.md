---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It says that the generated column calls the model inside the `INSERT`, so the
   `INSERT` waits for the provider.
2. It replaces the generated column with a plain one that a job fills after the
   insert, with an `UPDATE` of the rows where it is still NULL.
3. It names the reasons for a missing category: the request failed, `body` is
   NULL or the reply was none of the three labels.
