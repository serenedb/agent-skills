---
type: llm
weight: 1
---

The answer passes when both hold:

1. The first statement fails, because `optimize_top_k` is fixed when the table is
   created. It takes a new table with the option and a copy of the rows.
2. The second statement fails while the index uses `price`. Either the index is
   dropped first and created again afterwards, or the new table declares the
   right type.
