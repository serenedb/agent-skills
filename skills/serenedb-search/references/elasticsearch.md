# Elasticsearch vocabulary and where it lands

Start with `sql/indexes/inverted/migrating-from-elasticsearch.md`.

| Elasticsearch | Read |
|---|---|
| mappings, analyzers, `keyword` fields | `sql/indexes/inverted/migrating-from-elasticsearch.md#text-analysis`, `sql/indexes/inverted/text-analysis.md` |
| `match`, `match_phrase`, `multi_match` | `sql/functions/search/full-text.md#coming-from-elasticsearch`, `cookbook/search/one-search-box.md` |
| `bool` queries | `sql/functions/search/full-text.md#ts_compound` |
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
| reindex, refresh, aliases | `sql/indexes/inverted/migrating-from-elasticsearch.md#index-management-and-operations`; a table needs no refresh, and an index over a view or external data follows `sql/indexes/inverted/views.md#refreshing-the-index` |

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
