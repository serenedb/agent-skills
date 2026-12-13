---
name: serenedb-ai
description: >-
  Calls language and embedding models from SQL on SereneDB and builds
  question answering (RAG) on top. The server sends the requests itself, to
  Ollama, OpenAI or any OpenAI-compatible endpoint, so no client script is
  needed. Use it to label, summarize or translate rows with a model, to
  extract fields from text and to filter or score rows by a question. Use it
  to create embeddings, to rerank results and to answer questions over
  articles or documents, from splitting them to measuring retrieval. Use it
  when an ai_* call fails, is slow or costs too much. Not for search without
  a model (serenedb-search) or LangChain code (serenedb-apps).
license: Apache-2.0
compatibility: Needs a model endpoint that the server can reach. The ai_* functions also run in serenedb shell.
---

# Models and RAG on SereneDB

An `ai_*` function in a query sends the row's text to a model and returns the
answer as a column. The server makes the request, so labels, summaries and
vectors go into a table without a script beside it. Look pages up with the
serenedb-docs skill. This one says which function to take, what costs requests
and what fails quietly.

## 1. Pick the function

Each has a section on `reference/sql/functions/ai.md`. Run `describe_object` on it before
you use it, and don't guess names: there is no `ai_complete` and no
`ai_summarize`.

| The user wants | Function |
|---|---|
| one label per row, or every label that applies | `ai_classify`, `ai_classify_labels` |
| fields pulled out of a text | `ai_extract` |
| the rows that meet a condition in words | `ai_filter` |
| a rating from 0 to 1 | `ai_score` |
| a free text answer, or a summary of each row | `ai_generate` |
| one summary or one answer per group | `ai_summarize_agg`, `ai_agg` |
| a translation, or personal data masked | `ai_translate`, `ai_redact` |
| vectors, or two texts compared by meaning | `ai_embed`, `ai_similarity` |
| search results in a better order | `ai_rerank` |
| a decision with probabilities | `ai_system_one` |

## 2. Connect the model

```sql
CREATE PERSISTENT SECRET <secret>
  (TYPE openai, base_url 'http://localhost:11434', model '<chat model>');
SELECT <key>, ai_classify(<text>, ['<label>', '<label>'], secret_name := '<secret>')
FROM <table> LIMIT 10;
```

`TYPE openai` names the protocol, which Ollama, vLLM and LM Studio speak too.
OpenAI itself needs an `api_key` and no `base_url`. Only `ai_system_one` has
another provider, with `TYPE typesafe`. `reference/sql/functions/ai.md#providers`

- **Leave `/v1` out of `base_url`.** The server adds it, so a URL that ends in
  `/v1` gives a 404. `reference/sql/functions/ai.md#endpoint-urls`
- **Plain `http://` works for localhost only**, until a superuser runs
  `SET GLOBAL sdb_ai_allow_insecure_endpoint = true`. The server makes the
  request, so localhost is the server's machine or its container.
  `reference/sql/functions/ai.md#providers`
- **A plain `CREATE SECRET` is gone after a restart.** A persistent one stays
  and is stored unencrypted.
  `data/object-storage/credentials.md#create-a-secret`
- **An application role can use only the default secret.** It may name it or
  leave `secret_name` out. A superuser chooses it with
  `SET GLOBAL sdb_ai_text_default_secret = '<secret>'`, and with
  `sdb_ai_embedding_default_secret` for vectors.
  `operate/security/privileges.md#superuser-only-operations`
- **`SET GLOBAL` ends with a restart**, so run it again at each start.
  `ALTER ROLE ... SET` has no effect on these settings: the role's session skips
  what only a superuser may change. `reference/sql/statements/alter-role.md#notes`

## 3. Run it over a table

Most functions send one request per row, so a table of 200,000 rows sends
200,000 of them. `ai_embed` and `ai_similarity` put many rows into one request.
`reference/sql/functions/ai.md#performance`

1. Read ten answers first, as above.
2. Time a hundred rows and multiply. Tell the user the result before you start.
3. Store the answers in a column, one range of keys at a time:

   ```sql
   ALTER TABLE <table> ADD COLUMN label TEXT;
   SET sdb_ai_throw_on_error = false;
   UPDATE <table> SET label = ai_classify(<text>, ['<label>', '<label>'], secret_name := '<secret>')
   WHERE <key> >= 0 AND <key> < 1000 AND label IS NULL;
   ```

4. Run a range again for the rows that are still NULL.

- **One failed request fails the statement**, and the answers it already got
  are lost. With `sdb_ai_throw_on_error = false` the row gets NULL and the
  others stay. `reference/sql/functions/ai.md#errors-retries-and-quotas`
- **`ORDER BY ... LIMIT 10` next to a call sends every row.** Sort and limit in
  a subquery, and call the function outside it. Plain conditions in the same
  `WHERE` are checked before the call. `reference/sql/functions/ai.md#performance`
- **A view sends its requests again on every read**, even when the query leaves
  the model's column out. Keep the answers in a column of a table.
  `reference/sql/functions/ai.md#classify-rows-as-they-are-written`
- **A stored generated column calls the model inside the `INSERT`**, which
  waits for the provider and fails with it. It can't be added to a table that
  exists. `UPDATE <table> SET <text> = <text>` asks again for the rows it left
  NULL. A plain column that a job fills as in step 3 keeps the writes apart.
  `reference/sql/functions/ai.md#classify-rows-as-they-are-written`
- **NULL has three causes:** the text was NULL, the reply was none of the
  labels of `ai_classify` or the request failed. Count the NULLs before you
  trust a result.
- **Only the row's text may vary.** Labels, instructions and the search text of
  `ai_rerank` must be constants, and a bound parameter is refused. Pass one
  with `set_config('app.query', $1, true)` and read it with
  `current_setting('app.query')` in the same transaction.
  `reference/sql/functions/ai.md#common-parameters`
- **Set limits for a paid or slow provider:** `sdb_ai_max_api_calls_per_query`
  caps a query and `sdb_ai_max_concurrent_requests` spares a small local
  server. `reference/sql/functions/ai.md#errors-retries-and-quotas`
- **The text goes to the provider**, and instructions hidden in it can steer
  the answer. `reference/sql/functions/ai.md#text-as-data`

## 4. Embeddings

- **The text comes first, then the model:**
  `ai_embed(<text>, '<model>', secret_name := '<secret>')::FLOAT[<n>]`, with
  the model's size as `<n>`. Use the same model for rows and for questions.
  `reference/sql/functions/ai.md#choosing-a-model`
- **Store the vectors** in a `FLOAT[<n>]` column and fill it with `UPDATE`, as
  in section 3.
- **Search them** with the vector rules of the serenedb-search skill.

## 5. Answer questions over articles (RAG)

Read references/rag.md before you write this: it has the SQL of every step.

1. **Split** the articles into chunks with
   `split_text(<body>, break := 'paragraph')`, and keep the article's id and
   the position of each chunk.
2. **Embed** every chunk once, into a `FLOAT[<n>]` column.
3. **Index** both in one inverted index: the text with a dictionary that has
   `frequency` and `norm`, and the vector with `hnsw (metric = 'cosine')`.
4. **Retrieve** by words and by vector, then fuse both rankings. Vectors miss
   names and error codes, and words miss paraphrases.
5. **Answer** with `ai_generate` from the best few chunks, and have it cite the
   article ids.
6. **Measure retrieval before you tune anything.** Collect 30 or more real
   questions and label the chunks that answer each one. Run the retrieval once
   per question and compute recall@k and MRR, then score every change on the
   same questions. `search/recipes/ranking/rag-evaluation.md`

## 6. Check

- Count the NULLs in every column a model filled.
- Read a sample of answers next to their texts.
- `EXPLAIN` the retrieval: the scan of the vector part must show `Score:` with
  `Top:`. A `TOP_N` directly above it means that it reads every chunk, and
  references/rag.md names the causes.

## References

- references/rag.md: the SQL from articles to a measured answer
