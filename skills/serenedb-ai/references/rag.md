# From articles to a measured answer

Replace the names in angle brackets. `<n>` is the number of dimensions of the
embedding model. SKILL.md has the rules for the secret and for long runs.

## Split, embed, index

```sql
CREATE TABLE chunks AS
SELECT a.<id> AS article_id, c.part, c.body
FROM <articles> a
CROSS JOIN unnest(split_text(a.<body>, break := 'paragraph')) WITH ORDINALITY AS c(body, part);

ALTER TABLE chunks ADD COLUMN embedding FLOAT[<n>];
UPDATE chunks
SET embedding = ai_embed(body, '<embedding model>', secret_name := '<secret>')::FLOAT[<n>]
WHERE embedding IS NULL;

CREATE TEXT SEARCH DICTIONARY chunk_words AS split_text(case := 'lower') WITH (frequency, position, norm);
CREATE INDEX chunks_idx ON chunks
  USING inverted (article_id, part, body chunk_words, embedding hnsw (metric = 'cosine'));
```

- **Units.** `break` also takes `'sentence'` and `'line'`.
  `reference/sql/functions/search/tokenizers/split-text.md#options`
- **Regular expressions have no lookahead or lookbehind**, so a split pattern
  from another database fails.
- **Size.** An embedding model reads a limited number of tokens. Check its
  limit and look at the longest chunks before you embed them.
- **Context.** A chunk such as "It takes five days" says little alone. Put the
  article's title in front of it and embed both.
- **Headings.** In Markdown a heading becomes a chunk of its own. Leave those
  rows out, and put the last heading in front of the chunks below it:
  `last_value(CASE WHEN body LIKE '#%' THEN ltrim(body, '# ') END IGNORE NULLS)`
  over the article in the order of `part`.
- **Language.** Add a stemmer for the language of the articles to the
  dictionary. `search/recipes/matching/stemming-and-stopwords.md`

## Retrieve and answer

`$1` is the question. Both branches read the index by its name, and fusion
needs the rank of each row only.

```sql
WITH by_words AS (
  SELECT article_id, part, ROW_NUMBER() OVER (ORDER BY score DESC) AS rank
  FROM (SELECT article_id, part, BM25(chunks_idx.tableoid) AS score
        FROM chunks_idx WHERE body @@ ts_tokenize($1)
        ORDER BY score DESC LIMIT 50) w
), by_vector AS (
  SELECT article_id, part, ROW_NUMBER() OVER (ORDER BY distance) AS rank
  FROM (SELECT article_id, part,
               embedding <=> ai_embed($1, '<embedding model>', secret_name := '<secret>')::FLOAT[<n>] AS distance
        FROM chunks_idx ORDER BY distance LIMIT 50) v
), best AS (
  SELECT article_id, part, SUM(1.0 / (60 + rank)) AS score
  FROM (SELECT * FROM by_words UNION ALL SELECT * FROM by_vector) r
  GROUP BY article_id, part ORDER BY score DESC, article_id, part LIMIT 5
)
SELECT ai_generate(
  'Question: ' || $1 || E'\n\nArticles:\n'
    || string_agg('[' || article_id || '] ' || body, E'\n\n' ORDER BY score DESC),
  system_prompt := 'Answer from the articles only and cite their numbers. Say so when they do not hold the answer.',
  secret_name := '<secret>')
FROM best JOIN chunks USING (article_id, part);
```

- **A question needs `ts_tokenize`.** It matches any word of the question and
  takes every text as plain words. `plainto_tsquery` wants all words in one
  chunk, so a whole question finds nothing.
  `reference/sql/functions/search/full-text.md#ts_tokenize`
- **Keep the shape of the vector branch.** The index serves
  `ORDER BY <distance> LIMIT k` over one table, with `ai_embed` written in
  place. A join with the articles, a second sort key or a question vector from
  a CTE makes it read every chunk. Join after the `LIMIT`.
  `reference/sql/functions/vector.md`
- **Filters** such as a tenant or a language belong in the `WHERE` of both
  branches. `search/hybrid-search.md#filtered-ann`
- **Other fusions:** `search/recipes/ranking/reciprocal-rank-fusion.md`.
- **Reranking** comes last and only over the few rows that are left, since each
  row is a request: `ai_rerank` in an outer query. `reference/sql/functions/ai.md#ai_rerank`

## Measure

`search/recipes/ranking/rag-evaluation.md` has the SQL for recall@k, MRR and nDCG over
three tables:

- `queries(qid, text)`: real questions from logs or support, with the hard ones
  that name a product or an error code.
- `qrels(qid, article_id, part, rel)`: the chunks that answer each question,
  labelled by a person. Judge the top results of every variant you compare.
- `runs(system, qid, article_id, part, rank)`: what each variant returned.

Run the statement of the application once per question. `@@` takes its text from
a constant or a parameter, so a join with `queries` fails. In psql,
`SELECT format('EXECUTE <run>(%s, %L)', qid, text) FROM queries \gexec` does it.

1. Score words alone, vectors alone and both fused.
2. Change one thing, such as the unit of the split or the model, and store the
   result under a new `system` name.
3. Keep the change when recall@k rises on the same questions.
4. Judge the answers only after that. A chunk that retrieval misses can't
   reach the prompt.
