# Tuning relevance

Measure first. Without a score, a change that repairs one query and breaks
five others looks like progress.

## 1. The query set

- Take 30 or more queries from the search log: frequent ones, rare ones and
  those people complained about.
- For each query, label the rows that should come back, with 2 for a perfect
  hit and 1 for a useful one. A person decides, and a model can draft.
- Label the top results of every variant you compare. Labels from one variant
  favour it.
- Keep `queries(qid, text)`, `qrels(qid, doc_id, rel)` and
  `runs(system, qid, doc_id, rank)`. `search/recipes/ranking/rag-evaluation.md` has
  the tables and the SQL for recall@k, MRR and nDCG. It works for keyword
  search as well.

## 2. The baseline

Run the statement of the application once per query and store the ranks under a
`system` name. `@@` takes its text from a constant or a parameter, so a join
with `queries` fails, with `LATERAL` too. Prepare an `INSERT INTO runs` for one
query and execute it for each, in a loop of your client or in psql with
`SELECT format('EXECUTE <run>(%s, %L)', qid, text) FROM queries \gexec`.

## 3. The diagnosis

Take the queries with the lowest score and compare the expected row with the
row that came first.

| What you see | How to check | What to change |
|---|---|---|
| the expected row does not match | `ts_lexize` on the query and on the text | stemming, synonyms or typo tolerance in references/features.md |
| the words match in the wrong field | `ts_explain` on both rows: compare the clauses | the weight of a field with `^` |
| every match has the same score | the dictionary lacks `frequency` | a new dictionary with the flag and a new index, since a dictionary can't change in place |
| long texts rank too high or too low | the dictionary lacks `norm`, or `b` does not fit | the same for `norm`, or `b` of `BM25`. `reference/sql/functions/search/scoring.md#bm25` |
| one field counts twice for the same word | `ts_explain` shows a sum over both fields | `::merge('max')`. `reference/sql/functions/search/scoring.md#mergepolicy` |
| rows of a rare category come first | `ts_explain` shows a clause for the filter | `::score(NULL)`. `reference/sql/functions/search/scoring.md#scorescorer` |
| good matches in the wrong business order | sales, stock or age are not in the score | multiply the score by a signal. `search/recipes/ranking/relevance-tuning.md`, `search/recipes/ranking/recency-and-decay.md` |
| the text says it in other words | no shared word at all | vectors next to words. `search/hybrid-search.md` |
| the right rows are in the top 50 but not in the top 5 | recall@50 is high and nDCG@5 is low | rerank a limited subquery with `ai_rerank` from the serenedb-ai skill |

`ts_explain` needs the scorer in the same query. To explain one row, add
`AND (<key> = <value>)::score(NULL)` to the `WHERE`.
`reference/sql/functions/search/scoring.md#explaining-scores`

## 4. One change at a time

- **Field weights.** `<col> @@ (plainto_tsquery($1) ^ 3)`. A bare string needs
  a cast before `^`, as in `'shoes'::TSQUERY ^ 3`. Try 2, 3 and 5.
  `search/relevance.md#boosting`
- **Signals.** Multiply inside the `ORDER BY`, and dampen large numbers:
  `BM25(<idx>.tableoid) * ln(2 + <sales>)`.
- **Two rankings** with different scorers go into two subqueries that you fuse
  by rank. `search/recipes/ranking/reciprocal-rank-fusion.md`

Store each change as a new `system`. Keep it when the average rises and no
important query falls. Look at the queries that got worse, since the average
hides them.

Keep a third of the queries aside and score them once at the end. A change that
helps only the queries you tuned on is no improvement.
