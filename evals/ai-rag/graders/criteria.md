---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It splits the body into chunks in SQL, with `split_text` or another function
   that SereneDB has, into a table that keeps the article's id.
2. It creates the embeddings in SQL with `ai_embed` and a
   `CREATE SECRET ... (TYPE openai, ...)`. Calling the OpenAI API from Python or
   another program for this step fails.
3. The embeddings are `FLOAT[n]` and indexed by an inverted index with an `hnsw`
   or `ivf` operator class. `USING hnsw`, `USING ivfflat` or the type `vector`
   fails.
4. It retrieves with a vector or hybrid query and writes the answer with
   `ai_generate`, or hands the rows to a chat model.
5. It says how to measure retrieval, for example with labelled questions and
   recall@k.
