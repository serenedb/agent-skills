# Elasticsearch vocabulary and where it lands

Start with `sql/indexes/inverted/migrating-from-elasticsearch.md`.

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

## Keeping Elasticsearch clients

An `?api=es` listener serves a subset of the Elasticsearch REST API to
existing clients: `clients/elasticsearch-api.md`. Before pointing code at it,
check the code against that page, because the differences fail per request:

- writes are create-only: an existing ID answers 409, and there is no update,
  delete or index auto-creation;
- mappings are flat and fixed at creation, with eight field types;
- every `text` field uses one analyzer with no stemming;
- `should` clauses are ignored next to `must` or `filter` unless
  `minimum_should_match` is 1;
- full-text matches see new documents after a refresh, while `GET` sees them
  at once.

Anything outside the subset is SQL over the same tables:
`clients/elasticsearch-api.md#indices-in-sql`. SQL writes must keep `_source`
in step with the columns, because the API returns `_source` as the document.
Rows of an API-created index deleted through SQL keep counting in `_count`,
hit totals and `count(*)`, even after a refresh; the rows themselves are
gone.
