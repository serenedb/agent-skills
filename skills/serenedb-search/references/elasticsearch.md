# Elasticsearch vocabulary and where it lands

Start with `get-started/migration/elasticsearch.md`.

| Elasticsearch | Read |
|---|---|
| mappings, analyzers, `keyword` fields | `get-started/migration/elasticsearch.md#text-analysis`, `search/text-analysis.md` |
| `match`, `match_phrase`, `multi_match` | `reference/sql/functions/search/full-text.md#coming-from-elasticsearch`, `search/recipes/matching/one-search-box.md` |
| `bool` queries | `reference/sql/functions/search/full-text.md#ts_compound` |
| `terms_set`, minimum_should_match | `search/recipes/matching/several-terms.md` |
| `fuzzy`, suggesters | `search/recipes/matching/fuzzy-search.md`, `search/recipes/matching/spell-correction.md`, `get-started/migration/elasticsearch.md#suggesters` |
| `function_score`, boosting | `search/recipes/ranking/relevance-tuning.md`, `search/recipes/ranking/recency-and-decay.md`, `reference/sql/functions/search/scoring.md#cross-engine-notes` |
| pinned query | `search/recipes/ranking/pinned-results.md` |
| `collapse`, `top_hits` | `search/recipes/results/grouping.md` |
| `terms` aggregation, facets | `search/facets.md` |
| `cardinality` aggregation | `search/recipes/results/counting.md` |
| `significant_terms` | `search/recipes/analytics/significant-terms.md` |
| percolator | `search/recipes/results/saved-searches.md` |
| highlight | `reference/sql/functions/search/highlighting.md#coming-from-elasticsearch` |
| `geo_distance`, `geo_shape`, `geohash_grid` | `reference/sql/functions/search/geo.md#coming-from-elasticsearch`, `search/geospatial-search.md` |
| `knn`, `dense_vector` | `reference/sql/functions/vector.md#coming-from-elasticsearch`, `search/vector-search.md` |
| hybrid retrievers, RRF | `search/recipes/ranking/reciprocal-rank-fusion.md` |
| reindex, refresh, aliases | `get-started/migration/elasticsearch.md#index-management-and-operations`; a table needs no refresh, and an index over a view or external data follows `search/views.md#refreshing-the-index` |

## Keeping Elasticsearch clients

An `?api=es` listener serves a subset of the Elasticsearch REST API to
existing clients: `integrations/elasticsearch-api.md`. Before pointing code at it,
check the code against that page, because the differences fail per request:

- writes are create-only: an existing ID answers 409, and no request updates or
  deletes a document;
- a bulk request with one existing ID or an `update` or `delete` action fails
  whole, and none of its documents is written;
- a write to a missing index answers 404, so create the index first;
- mappings are flat and fixed at creation, with eight field types;
- every `text` field uses one analyzer with no stemming;
- `should` clauses are ignored next to `must` or `filter` unless
  `minimum_should_match` is 1, the highest value it takes.

A document is searchable as soon as its write returns, and `refresh` requests
change nothing.

Anything outside the subset is SQL over the same tables:
`integrations/elasticsearch-api.md#indices-in-sql`. SQL writes must keep `_source`
in step with the columns, because the API returns `_source` as the document.
