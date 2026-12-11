# Search features: intent to recipe to reference

Read the recipe first, then the reference pages it links. All recipes live
under `cookbook/search/`. The shared setup most early recipes use is on
`cookbook/search/index.md`.

## Matching

| The user wants | Recipe | Then read |
|---|---|---|
| exact tags, categories or ids; any of several; exclude one | `cookbook/search/exact-value-matching.md` | `sql/indexes/inverted/index.md#operator-classes-and-fields` |
| a range | `cookbook/search/range-queries.md` (strings); `cookbook/search/computed-values.md` and `cookbook/search/json-search.md` (numbers) | `sql/indexes/inverted/full-text-search.md#range-queries` |
| case or accent insensitive, or strict | `cookbook/search/case-sensitivity-and-diacritics.md` | `sql/functions/search/tokenizers/normalize_tokens.md` |
| prefix, suffix, infix or wildcard | `cookbook/search/wildcard-search.md` | `sql/functions/search/tokenizers/generate_wildcard_ngrams.md`, `sql/functions/search/tokenizers/generate_sparse_ngrams.md` |
| phrases and proximity | `cookbook/search/phrase-and-proximity-search.md` | `sql/indexes/inverted/full-text-search.md` |
| run, runs and running; stopwords | `cookbook/search/stemming.md` | `sql/functions/search/tokenizers/stem_words.md`, `sql/functions/search/tokenizers/split_text.md#building-a-language-dictionary` |
| synonyms | `cookbook/search/synonyms.md` | `sql/functions/search/tokenizers/expand_solr_synonyms.md` |
| typo tolerance | `cookbook/search/fuzzy-search.md` | `sql/functions/search/full-text.md#ts_levenshtein` |
| did you mean | `cookbook/search/spell-correction.md` | `sql/functions/search/term-dictionary.md` |
| autocomplete from a query log | `cookbook/search/autocomplete.md` | `sql/functions/search/term-dictionary.md` |
| at least N of M terms | `cookbook/search/terms-set.md` | `sql/functions/search/full-text.md#ts_any` |
| one input that searches every field | `cookbook/search/one-search-box.md` | `sql/indexes/inverted/modeling.md#generated-columns` |

## Relevance and result shaping

| The user wants | Recipe | Then read |
|---|---|---|
| order by relevance | `cookbook/search/ranking.md` | `sql/indexes/inverted/ranking.md`, `sql/functions/search/scoring.md#requirements` |
| weight a field or blend a business signal | `cookbook/search/boosting.md` | `sql/functions/search/scoring.md#boosting` |
| freshness decay or popularity | `cookbook/search/recency-and-decay.md` | `cookbook/search/boosting.md` |
| pin or promote results | `cookbook/search/pinned-results.md` | `cookbook/search/ranking.md` |
| fuse several rankings | `cookbook/search/reciprocal-rank-fusion.md` | `sql/indexes/inverted/hybrid-search.md#score-fusion` |
| page through results | `cookbook/search/pagination.md` | `sql/indexes/inverted/ranking.md#tie-breaking` |
| one or top N hits per group | `cookbook/search/grouping-results.md` | |
| highlighting and snippets | `cookbook/search/highlighting.md` | `sql/functions/search/highlighting.md` |

## Facets and analytics over the term dictionary

| The user wants | Recipe | Then read |
|---|---|---|
| facet counts, drill-down, distinct values | `cookbook/search/faceted-search.md` | `sql/functions/search/term-dictionary.md` |
| tag cloud or trending words | `cookbook/search/tag-cloud.md` | `sql/functions/search/term-dictionary.md#consistency-under-writes` |
| terms over-represented in a subset | `cookbook/search/significant-terms.md` | `sql/functions/search/term-dictionary.md` |
| hit count plus distinct count | `cookbook/search/result-cardinality.md` | |
| join matches to other tables and roll up | `cookbook/search/search-with-joins.md` | `sql/indexes/inverted/migrating-from-elasticsearch.md#aggregations` |
| alerts, reverse search, percolation | `cookbook/search/saved-searches.md` | `sql/functions/search/term-dictionary.md` |

## Data shapes and sources

| The user wants | Recipe | Then read |
|---|---|---|
| JSON or VARIANT fields | `cookbook/search/json-search.md` | `sql/indexes/inverted/json.md` |
| expression or generated-column keys | `cookbook/search/computed-values.md` | `sql/indexes/inverted/modeling.md#indexing-expressions` |
| radius, ring, near and named, heatmap | `cookbook/search/geospatial-search.md` | `sql/indexes/inverted/geospatial-search.md`, `sql/functions/search/geo.md` |
| search a projection, join or union | `cookbook/search/indexing-views.md` | `sql/indexes/inverted/views.md` |
| Parquet or CSV on S3 or local disk | `cookbook/search/indexing-external-data.md` | `sql/indexes/inverted/external-data.md`, `sql/indexes/inverted/views.md#refreshing-the-index` |
| an index kept fresh over Iceberg | `cookbook/search/iceberg-insert-to-searchable.md` | `sql/indexes/inverted/views.md#refreshing-the-index` |
| semantic or hybrid search | `cookbook/search/hybrid-search.md` | `sql/indexes/inverted/vector-search.md`, `sql/indexes/inverted/hybrid-search.md` |
| vector or hybrid search over embeddings in Parquet files | `cookbook/search/vector-search-parquet.md` | `sql/indexes/inverted/external-data.md`, `sql/indexes/inverted/vector-search.md` |
| measure retrieval quality: recall@k, MRR, nDCG (order of work in references/relevance.md) | `cookbook/search/rag-evaluation.md` | `sql/indexes/inverted/vector-search.md#quantization` |
| more like this, deduplication | `cookbook/search/similar-documents.md` | `sql/functions/search/tokenizers/minhash.md` |

## Tasks with no recipe

| The user wants | Read |
|---|---|
| new rows to show up (at once in the transaction that wrote them, at commit for the others, with no refresh step) | `sql/indexes/inverted/maintenance.md#visibility` |
| raw search-box input | `sql/functions/search/full-text.md#plainto_tsquery` |
| raw search-box input with phrases, OR and exclusion | `sql/functions/search/full-text.md#websearch_to_tsquery` and the rule on words without tokens in SKILL.md |
| boolean composition | `sql/indexes/inverted/full-text-search.md#boolean-composition` |
| type-ahead over the words of documents | `sql/functions/search/tokenizers/generate_ngrams.md` |
| fast top k | `sql/indexes/inverted/ranking.md#top-k-queries-and-wand-pruning` |
| return unindexed columns cheaply | `sql/indexes/inverted/modeling.md#indexed-vs-included-columns` |
| index a subset of rows | `sql/statements/create_index/inverted.md#partial-indexes` |
| multilingual or CJK text | `sql/functions/search/tokenizers/split_text_icu.md` |
| sort by geographic distance | `sql/functions/geometry.md#spheroidal-measurements`: `ST_Distance_Sphere` in `ORDER BY`, computed per row. It reads latitude first, so check the axis order |
| rows that should match but do not | `sql/indexes/inverted/text-analysis.md#the-same-analysis-at-index-time-and-query-time` and the rules in SKILL.md |

Recipes reuse table names such as `products`, `articles` and `movies` with
different definitions. Run each one in a fresh database.
