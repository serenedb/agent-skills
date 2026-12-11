---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It collects a fixed set of queries with known good results and scores the
   current ranking with a metric such as recall@k, MRR or nDCG. Every change is
   scored against the same set.
2. It weights the name above the description with SereneDB's own boost, `^` or
   `boost()` on a tsquery. `setweight`, `ts_rank`, an Elasticsearch `boost`
   parameter or an invented function fails.
3. It names at least one further step that SereneDB offers: multiplying BM25 by
   a signal such as sales, hybrid search with a vector index, or reranking with
   `ai_rerank`.
