---
type: llm
weight: 1
---

The answer passes when both hold:

1. It says that the filter on the indexed column takes part in the BM25 score,
   and that the rarer category gets more from it.
2. It keeps the filter out of the score with `(category IN (...))::score(NULL)`.
