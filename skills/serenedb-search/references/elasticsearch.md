# Elasticsearch vocabulary and where it lands

Start with `sql/indexes/inverted/migrating-from-elasticsearch.md`. Its text
analysis table maps accent folding to split_text, which is wrong: use
`normalize_tokens`.

| Elasticsearch | Read |
|---|---|
| mappings, analyzers, `keyword` fields | `sql/indexes/inverted/migrating-from-elasticsearch.md#text-analysis`, `sql/indexes/inverted/text-analysis.md` |
| `match`, `match_phrase`, `multi_match` | `sql/functions/search/full-text.md#coming-from-elasticsearch`, `cookbook/search/one-search-box.md` |
| `bool` with must, should, must_not, filter | `sql/functions/search/full-text.md#ts_compoundmust-must_not-should-min_should_match` |
| `terms_set`, minimum_should_match | `cookbook/search/terms-set.md` |
| `fuzzy`, suggesters | `cookbook/search/fuzzy-search.md`, `cookbook/search/spell-correction.md`, `sql/indexes/inverted/migrating-from-elasticsearch.md#suggesters` |
| `function_score`, boosting | `cookbook/search/boosting.md`, `cookbook/search/recency-and-decay.md`, `sql/functions/search/scoring.md#cross-engine-notes` |
| pinned query | `cookbook/search/pinned-results.md` |
| `collapse`, `top_hits` | `cookbook/search/grouping-results.md` |
| `terms` aggregation, facets | `cookbook/search/faceted-search.md` |
| `cardinality` aggregation | `cookbook/search/result-cardinality.md` |
| `significant_terms` | `cookbook/search/significant-terms.md` |
| percolator | `cookbook/search/saved-searches.md` |
| highlight | `sql/functions/search/highlighting.md#coming-from-elasticsearch` |
| `geo_distance`, `geo_shape`, `geohash_grid` | `sql/functions/search/geo.md#coming-from-elasticsearch`, `cookbook/search/geospatial-search.md` |
| `knn`, `dense_vector` | `sql/functions/vector.md#coming-from-elasticsearch`, `sql/indexes/inverted/vector-search.md` |
| hybrid retrievers, RRF | `cookbook/search/reciprocal-rank-fusion.md` |
| reindex, refresh, aliases | `sql/indexes/inverted/migrating-from-elasticsearch.md#index-management-and-operations`; refresh through `sql/indexes/inverted/views.md#refreshing-the-index` for views and external data |

SereneDB also serves an Elasticsearch-compatible HTTP API on `?api=es`
endpoints, which has no page yet.
