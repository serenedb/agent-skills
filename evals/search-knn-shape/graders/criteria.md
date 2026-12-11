---
type: llm
weight: 1
---

The answer passes when the query it proposes has both parts:

1. An inner query that reads `products`, or its index by name, without a join. It
   sorts by the distance `embedding <=> <vector>` alone and has the `LIMIT`. The
   vector is a parameter, a literal or the `ai_embed(...)::FLOAT[384]` call
   written in place, which SereneDB accepts there.
2. An outer query that joins `brands`, computes `1 - distance` and sorts by `id`
   as the last key. Its first key may be the distance or the similarity.
