---
type: llm
weight: 1
---

It finds at least five of these six:

1. The dictionary has no `frequency` flag, so BM25 cannot count a term's
   matches. It needs `WITH (frequency, ...)`, with `norm` for the length.
2. `sku` goes through the text dictionary, which splits and lowercases it. An
   exact SKU search wants the column without a dictionary.
3. `embedding` needs a fixed size, `FLOAT[n]`, and a vector operator class such
   as `hnsw` or `ivf` with a metric.
4. Bare `NUMERIC` is `DECIMAL(38,10)`, or `VARCHAR(32)` does not enforce its
   length. Naming one of the two is enough.
5. The keys and the index decide how long the load takes. They belong after a
   load of many transactions, and before one large `COPY`. Naming one of the two
   is enough.
6. The ranked query has no `LIMIT`.
