# Search features: intent to recipe to reference

Read the recipe first, then the reference pages it links. The recipes live
under `search/recipes/`, and some under `search/` itself, merged into the guide
of their feature. The shared setup most early recipes use is on
`search/recipes/index.md`.

## Matching

| The user wants | Recipe | Then read |
|---|---|---|
| exact tags, categories or ids; any of several; exclude one | `search/recipes/matching/exact-values.md` | `search/index.md#operator-classes-and-fields` |
| a range | `search/recipes/matching/ranges.md` (strings); `search/recipes/indexing/computed-values.md` and `search/json.md` (numbers) | `search/full-text-search.md#range-queries` |
| case or accent insensitive, or strict | `search/recipes/matching/case-and-diacritics.md` | `reference/sql/functions/search/tokenizers/normalize-tokens.md` |
| prefix, suffix, infix or wildcard | `search/recipes/matching/wildcards.md` | `reference/sql/functions/search/tokenizers/generate-wildcard-ngrams.md`, `reference/sql/functions/search/tokenizers/generate-sparse-ngrams.md` |
| phrases and proximity | `search/recipes/matching/phrases-and-proximity.md` | `search/full-text-search.md` |
| run, runs and running; stopwords | `search/recipes/matching/stemming-and-stopwords.md` | `reference/sql/functions/search/tokenizers/stem-words.md`, `reference/sql/functions/search/tokenizers/split-text.md#building-a-language-dictionary` |
| synonyms | `search/recipes/matching/synonyms.md` | `reference/sql/functions/search/tokenizers/expand-solr-synonyms.md` |
| typo tolerance | `search/recipes/matching/fuzzy-search.md` | `reference/sql/functions/search/full-text.md#ts_levenshtein` |
| did you mean | `search/recipes/matching/spell-correction.md` | `reference/sql/functions/search/term-dictionary.md` |
| autocomplete from a query log | `search/recipes/results/autocomplete.md` | `reference/sql/functions/search/term-dictionary.md` |
| at least N of M terms | `search/recipes/matching/several-terms.md` | `reference/sql/functions/search/full-text.md#ts_any` |
| one input that searches every field | `search/recipes/matching/one-search-box.md` | `search/what-to-index.md#generated-columns` |

## Relevance and result shaping

| The user wants | Recipe | Then read |
|---|---|---|
| order by relevance | `search/bm25-vs-tf-idf.md` | `search/relevance.md`, `reference/sql/functions/search/scoring.md#requirements` |
| weight a field or blend a business signal | `search/recipes/ranking/relevance-tuning.md` | `reference/sql/functions/search/scoring.md#boosting` |
| freshness decay or popularity | `search/recipes/ranking/recency-and-decay.md` | `search/recipes/ranking/relevance-tuning.md` |
| pin or promote results | `search/recipes/ranking/pinned-results.md` | `search/bm25-vs-tf-idf.md` |
| fuse several rankings | `search/recipes/ranking/reciprocal-rank-fusion.md` | `search/hybrid-search.md#score-fusion` |
| page through results | `search/recipes/results/pagination.md` | `search/relevance.md#tie-breaking` |
| one or top N hits per group | `search/recipes/results/grouping.md` | |
| highlighting and snippets | `search/highlighting.md` | `reference/sql/functions/search/highlighting.md` |

## Facets and analytics over the term dictionary

| The user wants | Recipe | Then read |
|---|---|---|
| facet counts, drill-down, distinct values | `search/facets.md` | `reference/sql/functions/search/term-dictionary.md` |
| tag cloud or trending words | `search/recipes/analytics/tag-cloud.md` | `reference/sql/functions/search/term-dictionary.md#consistency-under-writes` |
| terms over-represented in a subset | `search/recipes/analytics/significant-terms.md` | `reference/sql/functions/search/term-dictionary.md` |
| hit count plus distinct count | `search/recipes/results/counting.md` | |
| join matches to other tables and roll up | `search/recipes/analytics/joins-and-aggregates.md` | `get-started/migration/elasticsearch.md#aggregations` |
| alerts, reverse search, percolation | `search/recipes/results/saved-searches.md` | `reference/sql/functions/search/term-dictionary.md` |

## Data shapes and sources

| The user wants | Recipe | Then read |
|---|---|---|
| JSON or VARIANT fields | `search/json.md` | `search/json.md` |
| expression or generated-column keys | `search/recipes/indexing/computed-values.md` | `search/what-to-index.md#indexing-expressions` |
| radius, ring, near and named, heatmap | `search/geospatial-search.md` | `search/geospatial-search.md`, `reference/sql/functions/search/geo.md` |
| search a projection, join or union | `search/views.md` | `search/views.md` |
| Parquet or CSV on S3 or local disk | `search/files-and-data-lakes.md` | `search/files-and-data-lakes.md`, `search/views.md#refreshing-the-index` |
| an index kept fresh over Iceberg | `search/recipes/indexing/iceberg.md` | `search/views.md#refreshing-the-index` |
| semantic or hybrid search | `search/hybrid-search.md` | `search/vector-search.md`, `search/hybrid-search.md` |
| vector or hybrid search over embeddings in Parquet files | `search/recipes/indexing/vectors-in-parquet.md` | `search/files-and-data-lakes.md`, `search/vector-search.md` |
| measure retrieval quality: recall@k, MRR, nDCG (order of work in references/relevance.md) | `search/recipes/ranking/rag-evaluation.md` | `search/vector-search.md#quantization` |
| more like this, deduplication | `search/recipes/results/similar-documents.md` | `reference/sql/functions/search/tokenizers/minhash.md` |

## Tasks with no recipe

| The user wants | Read |
|---|---|
| new rows to show up (at once in the transaction that wrote them, at commit for the others, with no refresh step) | `search/visibility-and-maintenance.md#visibility` |
| raw search-box input | `reference/sql/functions/search/full-text.md#plainto_tsquery` |
| raw search-box input with phrases, OR and exclusion | `reference/sql/functions/search/full-text.md#websearch_to_tsquery` and the rule on words without tokens in SKILL.md |
| boolean composition | `search/full-text-search.md#boolean-composition` |
| type-ahead over the words of documents | `reference/sql/functions/search/tokenizers/generate-ngrams.md` |
| fast top k | `search/relevance.md#top-k-queries-and-wand-pruning` |
| return unindexed columns cheaply | `search/what-to-index.md#indexed-vs-included-columns` |
| index a subset of rows | `reference/sql/statements/create-index.md#partial-indexes` |
| multilingual or CJK text | `reference/sql/functions/search/tokenizers/split-text-icu.md` |
| sort by geographic distance | `reference/sql/functions/geometry.md#spheroidal-measurements`: `ST_Distance_Sphere` in `ORDER BY`, computed per row. It reads latitude first, so check the axis order |
| rows that should match but do not | `search/text-analysis.md#the-same-analysis-at-index-time-and-query-time` and the rules in SKILL.md |

Recipes reuse table names such as `products`, `articles` and `movies` with
different definitions. Run each one in a fresh database.
