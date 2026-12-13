---
name: serenedb-search
description: >-
  Builds and debugs search on SereneDB: inverted indexes, full-text queries
  with @@ and the ts_* functions and BM25 ranking. Covers text search
  dictionaries, facets with ts_dict_* and highlighting. Covers vector kNN,
  hybrid and geo search. Covers features like autocomplete, synonyms and fuzzy
  matching or did you mean. Covers the Elasticsearch-compatible HTTP API for
  existing Elasticsearch clients such as elasticsearch-py. Use it when adding
  search to a SereneDB table or when porting Elasticsearch or PostgreSQL
  full-text search (tsvector, ts_rank, GIN). Use it when a search query
  errors, is slow or finds nothing, and when its results come in the wrong
  order and relevance needs tuning.
license: Apache-2.0
compatibility: Checking plans needs a serened server or serenedb shell; lookups also work through the hosted docs search.
---

# Search on SereneDB

Search in SereneDB is one index type, `USING inverted`. It serves full text,
exact values and ranges, and also facets, vectors and geo shapes. PostgreSQL
full-text search does not exist here: `tsvector`, `ts_rank` and GIN all fail,
and references/postgres-fts.md names the replacements. How to look things up
is in the serenedb-docs skill; this one says where to look for search and what
to check.

## 1. Start from a recipe

The cookbook has a recipe for most search features. Find it with a scoped
lookup:

```sql
SELECT path FROM sdb_docs.search('<what the user wants>', 100)
WHERE starts_with(path, 'search/') AND NOT regexp_matches(path, '(^|/)index\.md(#|$)')
LIMIT 3;
```

Run the hosted `search_docs` with the same words too and keep its
`cookbook/search` hits. Then:
1. Read the best recipe whole with `read_doc`.
2. Read the reference pages it links for the exact semantics.
3. Run `describe_object` on each function before you use it.

references/features.md maps user intents to recipes, including the tasks no
recipe covers yet.

Every full-text setup has this shape; take the analyzer and its options from
the docs:

```sql
CREATE TEXT SEARCH DICTIONARY <dict> AS split_text(case := 'lower') WITH (frequency, position, norm);
CREATE INDEX <idx> ON <table> USING inverted (<key>, <col> <dict>, <col2> <dict>);
SELECT <key>, BM25(<idx>.tableoid) AS score
FROM <idx>
WHERE <col> @@ '<words>' OR <col2> @@ '<words>'
ORDER BY score DESC LIMIT 10;
```

The dictionary takes an analyzer expression and flags, `AS <template>(...) WITH (...)`.
PostgreSQL's option list `(TEMPLATE = ..., ...)` is a syntax error.
`reference/sql/statements/create-text-search-dictionary/index.md#the-analyzer-expression`

## 2. Rules that fail quietly

Each rule names the page that owns it. Read that page before building on the
rule.

- **A vector kNN is approximate** through the table and through its index.
  Set `sdb_ann_force_exact` when exact neighbours matter.
  `search/vector-search.md#k-nearest-neighbor-knn`
- **The vector index serves one shape:** `ORDER BY <distance> LIMIT k` over one
  table, with a constant, a parameter or an `ai_embed` call as the query vector.
  A join, a second sort key or `1 - distance` makes it read every row, and so
  does a vector from a CTE or a subquery. Do the rest in an outer query.
  `reference/sql/functions/vector.md`
- **Query a view's index by its name.** A table answers through its own name
  too. A view does not read its own index: a kNN through the view computes
  every distance, and `@@` fails unless the table under the view is indexed.
  `search/views.md`
- **The index of a view over tables returns only the columns it stores.** An
  indexed text or number column is not stored; list it in `INCLUDE`. The index
  of a plain view over files, a lake or an attached database reads the other
  columns from the source and needs no `INCLUDE`.
  `search/views.md#generic-views`
- **A partial index filters only by its own name.** A query on the table
  returns the rows outside the index's `WHERE` too.
  `reference/sql/statements/create-index.md#partial-indexes`
- **The dictionary's feature flags decide how matches rank.** Without
  `frequency` every match of a term scores the same, and without `norm` BM25
  ignores the column's length. `reference/sql/functions/search/scoring.md#requirements`
- **Phrases without `position` run slower**, and fail on a view index that
  does not keep the text.
  `search/full-text-search.md#phrases-without-positions`
- **No dictionary means verbatim.** A column without one matches whole values,
  case-sensitively. `search/index.md#operator-classes-and-fields`
- **A bare string after `@@` is an OR of its tokens.** Use `plainto_tsquery`
  or `ts_all` for AND. `search/full-text-search.md`
- **A string that is itself a query expression runs as one**, bound parameters
  included: `ts_like('%')` typed into a search box matches every row. Pass
  search-box input through `plainto_tsquery`, which takes any text.
  `reference/sql/types/tsquery.md#query-text-in-a-string`
- **`websearch_to_tsquery` finds nothing when one word has no tokens**, such as
  the `&` in `salt & pepper` or a stop word the dictionary removes. A quoted
  part without tokens raises an error. Use it when the search box needs quotes,
  OR and minus, and take such words out of the input first. `to_tsquery` has
  the same gap. `reference/sql/functions/search/full-text.md#websearch_to_tsquery`
- **Query an indexed expression with the same expression.** `concat(a, b)` for
  an indexed `a || b`, or a cast to another type, is a different one: `@@` on
  it fails and other predicates skip the index.
  `search/what-to-index.md#indexing-expressions`
- **One scorer per index scan.** It takes the `tableoid` of the table or index
  that the same subquery reads. Over a table, that subquery also needs a
  search predicate. `reference/sql/functions/search/scoring.md#requirements`
- **A filter on an indexed column adds to the score.** With
  `category IN ('a', 'b')` the rows of the rarer category move up. Write
  `(<filter>)::score(NULL)` to keep it out of the ranking.
  `reference/sql/functions/search/scoring.md#scorescorer`
- **Pattern functions skip analysis.** `ts_like`, `ts_starts_with` and
  `ts_regexp` match stored terms, so normalize the pattern yourself. A leading
  `%` walks the whole term dictionary; infix search wants a wildcard or sparse
  n-gram dictionary. `reference/sql/functions/search/full-text.md#ts_like`
- **The vector operator must match the index metric.** `<->` is l2 and `<=>`
  is cosine. `<#>` is inner product and `<+>` is l1. A mismatch still returns correct
  distances, from a full scan. `reference/sql/functions/vector.md#choosing-a-metric`
- **Indexes over views, files and Iceberg move only on `REINDEX INDEX`** or
  with `reindex_interval`. `search/views.md#refreshing-the-index`
- **One name, several meanings.** `&&` is AND for TSQUERY and a bounding box
  test for geometry. `<->` is a distance for vectors and for geometry, and
  TSQUERY has none. `ST_Intersects` is a search predicate on an indexed column
  and a scalar on geometry values. `describe_object` can miss the meaning you
  need, so read `reference/sql/functions/search/full-text.md#tsquery-operators`,
  `reference/sql/functions/vector.md` or `reference/sql/functions/search/geo.md`.

## 3. Text analysis

- Preview analysis on both sides before trusting a match. `ts_lexize` shows
  what a dictionary stores, and every template is also a scalar function you
  can call on a sample.
  `search/text-analysis.md#the-same-analysis-at-index-time-and-query-time`
- Each template has its own page, and `list_docs('reference/sql/functions/search/tokenizers/')`
  lists them. `describe_object` on a template name lands on the overview of all
  templates, so open the template's page directly.
- Choose templates by data and by query type with references/analysis.md.

## 4. Check the plan

Run `check_sql` on the final query, or `EXPLAIN` in a SQL session, and read the
plan (references/plan.md):
- `IRESEARCH_SCAN` with `Index Filter` means the index serves the predicate.
  A `Column Filter` means it does not.
- `Score:` names the scorer. A served vector kNN shows the distance there, with
  a `Top: k` row.
- `Top: k, optimized` means the scorer can use WAND pruning. The filter's shape
  decides whether it does.
- `TsDict:` shows aggregates served from the term dictionary.
- `@@`, a geo predicate or a scorer that is left in a `Column Filter` or in an
  operator above the scan means the index was not used. `check_sql` calls that
  Valid, and it fails at run time.
- A `TOP_N` above the scan of a kNN means that it reads every row.
  references/plan.md lists the causes.

When a query errors, look the message up in references/errors.md before
searching.

## 5. Tune relevance

Work in this order, and read references/relevance.md for each step:
1. **Fix a query set.** Take 30 or more real queries and label the rows that
   should come back for each.
2. **Score the current query** on it, with recall@k, MRR or nDCG. This is the
   baseline. `search/recipes/ranking/rag-evaluation.md`
3. **Diagnose the worst queries.** `ts_lexize` shows why a row does not match,
   and `ts_explain` why it ranks low.
4. **Change one thing**, such as the weight of a field, and score again.

A field gets its weight in the query, with `^`:

```sql
WHERE <title> @@ (plainto_tsquery($1) ^ 3) OR <body> @@ plainto_tsquery($1)
```

One `BM25` call scores the whole `WHERE`. It takes a `tableoid` and no column,
so there is no score per field to add up. `search/recipes/ranking/relevance-tuning.md`

## 6. Porting and neighbours

- **PostgreSQL full-text search:** references/postgres-fts.md.
- **Elasticsearch** queries, analyzers and aggregations:
  references/elasticsearch.md.
- **Vector, hybrid and geo:** references/vector-geo.md.
- **Embeddings, reranking with a model and answers over documents:** the
  serenedb-ai skill.
- **Indexing data in files, lakes or other databases:** the serenedb-data
  skill, then `search/views.md`.

## References

- references/features.md: intent to recipe to reference pages
- references/reference-map.md: reading order per task in the reference pages
- references/analysis.md: which template page to read for which data and query
- references/plan.md: EXPLAIN markers of inverted index scans
- references/relevance.md: measuring, diagnosing and changing a ranking
- references/errors.md: error messages and the page that explains each
- references/postgres-fts.md: PostgreSQL full-text habits and their replacements
- references/elasticsearch.md: Elasticsearch vocabulary and where it lands
- references/vector-geo.md: vector, hybrid and geo specifics
