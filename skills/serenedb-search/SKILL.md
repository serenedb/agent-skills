---
name: serenedb-search
description: >-
  Builds and debugs search on SereneDB: inverted indexes, full-text queries
  with @@ and the ts_* functions, BM25 ranking, text search dictionaries,
  facets with ts_dict_*, highlighting, vector kNN, hybrid and geo search,
  features like autocomplete, synonyms, fuzzy matching or did you mean, and
  the Elasticsearch-compatible HTTP API for existing Elasticsearch clients.
  Use it when adding search to a SereneDB table, porting Elasticsearch or
  PostgreSQL full-text search (tsvector, ts_rank, GIN), pointing
  elasticsearch-py or other Elasticsearch clients at SereneDB or when a search
  query errors, is slow or finds nothing.
license: Apache-2.0
compatibility: Checking plans needs a serened server; lookups also work through serened shell or the hosted docs search.
---

# Search on SereneDB

Search in SereneDB is one index type, `USING inverted`, that serves full text,
exact values, ranges, facets, vectors and geo shapes. It is not PostgreSQL
full-text search: there is no `tsvector`, `to_tsvector`, `ts_rank`,
`ts_headline` or GIN. How to look things up is in the serenedb-docs skill;
this one says where to look for search and what to check.

## 1. Start from a recipe

The cookbook has a recipe for most search features. Find it with a scoped
lookup:

```sql
SELECT path FROM sdb_docs.search('<what the user wants>', 100)
WHERE starts_with(path, 'cookbook/search/') AND path <> 'cookbook/search/index.md'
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
VACUUM (REFRESH_TABLE) <table>;
SELECT <key>, BM25(<idx>.tableoid) AS score
FROM <idx>
WHERE <col> @@ '<words>' OR <col2> @@ '<words>'
ORDER BY score DESC LIMIT 10;
```

The dictionary takes an analyzer expression and flags, `AS <template>(...) WITH (...)`.
The option list `(TEMPLATE = ..., ...)` of older releases fails since 26.09.2.
`sql/statements/create_text_search_dictionary/index.md#the-analyzer-expression`

## 2. Rules that fail quietly or that the docs contradict

Each rule names the page that owns it. Read that page before building on the
rule.

- **Query the index, not the table.** Write `FROM <index name>`. `@@`,
  scorers, highlighting and `ts_dict_*` fail without it, and a vector kNN
  against the base table answers from a full scan. Search tables are the
  exception: they are their own index.
  `sql/indexes/inverted/index.md#querying-an-inverted-index`
- **New rows are invisible until the next refresh.** Deletes drop out of row
  results at once, but `count(*)` over the index counts them until the
  refresh. Run `VACUUM (REFRESH_TABLE) <table>` before judging results.
  `sql/indexes/inverted/maintenance.md#visibility-and-the-refresh-model`
- **The dictionary's feature flags decide what works.** `frequency` for
  scoring, `position` for phrases, `offset` for stored highlight offsets,
  `norm` for `lm_*` and `dfi`, which score 0 without it.
  `sql/statements/create_text_search_dictionary/index.md#feature-flags` and
  `sql/functions/search/scoring.md#requirements`
- **No dictionary means verbatim.** A column without one matches whole values,
  case-sensitively. `sql/indexes/inverted/index.md#operator-classes-and-fields`
- **A bare string after `@@` is an OR of its tokens.** Use `plainto_tsquery`
  or `ts_all` for AND, and `websearch_to_tsquery` for search-box input.
  `sql/indexes/inverted/full-text-search.md#term-and-phrase-search`
- **Repeat an indexed expression exactly**, casts and parentheses included.
  `sql/indexes/inverted/modeling.md#indexing-expressions`
- **One scorer per index scan.** Each scorer takes `<index>.tableoid` from the
  same subquery. `sql/functions/search/scoring.md#requirements`
- **Pattern functions skip analysis.** `ts_like`, `ts_starts_with` and
  `ts_regexp` match stored terms, so normalize the pattern yourself. A leading
  `%` walks the whole term dictionary; infix search wants a wildcard or sparse
  n-gram dictionary. `sql/functions/search/full-text.md#ts_likepattern`
- **The vector operator must match the index metric:** `<->` l2, `<=>`
  cosine, `<#>` inner product, `<+>` l1. A mismatch still returns correct
  distances, from a full scan of the index relation.
  `sql/functions/vector.md#operators-metrics-and-the-ivf-index`
- **Indexes over views, files and Iceberg move only on `REINDEX INDEX`** or
  with `reindex_interval`. `sql/indexes/inverted/views.md#refreshing-the-index`
- **One name, two meanings.** `<->`, `&&` and `ST_Intersects` mean different
  things for vectors, TSQUERY and geometry. Pick the `describe_object` entry
  by its path.

## 3. Text analysis

- Preview analysis on both sides before trusting a match. `ts_lexize` shows
  what a dictionary stores, and every template is also a scalar function you
  can call on a sample.
  `sql/indexes/inverted/text-analysis.md#the-same-analysis-at-index-time-and-query-time`
- Each template has its own page, and `list_docs('sql/functions/search/tokenizers/')`
  lists them. `describe_object` on a template name lands on the overview table,
  so open the template's page directly.
- Choose templates by data and by query type with references/analysis.md.

## 4. Check the plan

Run `check_sql` on the final query and read the plan (references/plan.md):
- `IRESEARCH_SCAN` with `Index Filter` means the index serves the predicate.
  A `Column Filter` means it does not.
- `Score:` names the scorer, `Top: k, optimized` confirms WAND pruning and
  `TsDict:` shows aggregates served from the term dictionary. A served vector
  kNN shows the distance as `Score:` with a `Top: k` row.
- A FILTER or PROJECTION that still holds `@@`, a `*_matches(` call,
  `ST_Distance_*` or a scorer means the index was not used. `check_sql` calls
  that Valid, and it fails at run time.
- A `TOP_N` over a PROJECTION that computes a distance means the kNN reads
  every row: the query names the base table or the operator does not match
  the metric.

When a query errors, look the message up in references/errors.md before
searching.

## 5. Porting and neighbours

- **PostgreSQL full-text search:** references/postgres-fts.md.
- **Elasticsearch** queries, analyzers and aggregations:
  references/elasticsearch.md.
- **Vector, hybrid and geo:** references/vector-geo.md.
- **Indexing data in files, lakes or other databases:** the serenedb-data
  skill, then `sql/indexes/inverted/views.md`.

## References

- references/features.md: intent to recipe to reference pages
- references/reference-map.md: reading order per task in the reference pages
- references/analysis.md: which template page to read for which data and query
- references/plan.md: EXPLAIN markers of inverted index scans
- references/errors.md: error messages and the page that explains each
- references/postgres-fts.md: PostgreSQL full-text habits and their replacements
- references/elasticsearch.md: Elasticsearch vocabulary and where it lands
- references/vector-geo.md: vector, hybrid and geo specifics
