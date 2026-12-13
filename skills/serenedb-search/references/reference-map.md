# Reading order per task

Pages in the order to read them. Section anchors work with `read_doc`.

| Task | Pages |
|---|---|
| Create a full-text index | `search/index.md#creating-an-inverted-index`, `search/index.md#operator-classes-and-fields`, `reference/sql/statements/create-index.md`, `search/text-analysis.md`, `reference/sql/statements/create-text-search-dictionary/index.md#the-analyzer-expression` |
| Write term, phrase, prefix, fuzzy, boolean or range queries | `search/full-text-search.md`, then `reference/sql/functions/search/full-text.md` by section, then `reference/sql/types/tsquery.md` |
| Parse user input | `reference/sql/functions/search/full-text.md#postgresql-compatible-parsers`, `search/full-text-search.md#postgresql-compatible-query-parsers` |
| One query over several fields | `reference/sql/functions/search/full-text.md#to_tsquery` (a `tableoid @@ to_tsquery('title:a OR body:b')` query) |
| Rank results | `search/relevance.md`, `reference/sql/functions/search/scoring.md#requirements`, `reference/sql/functions/search/scoring.md#choosing-a-scorer` |
| Fast top k | `search/relevance.md#top-k-queries-and-wand-pruning`, `reference/sql/functions/search/scoring.md#top-k-and-wand-pruning`, `reference/sql/statements/create-table.md#table-options`, `reference/sql/statements/create-index.md#index-options` |
| Boost and per-clause scoring | `reference/sql/functions/search/scoring.md#boosting`, `reference/sql/functions/search/scoring.md#per-node-score-control` |
| Design or debug analysis | `search/text-analysis.md`, `reference/sql/statements/create-text-search-dictionary/index.md`, then the template page |
| Visibility and index maintenance | `search/visibility-and-maintenance.md#visibility`, `reference/sql/statements/vacuum.md#table-and-index-maintenance`, `search/visibility-and-maintenance.md#background-intervals` |
| Decide what to index | `search/what-to-index.md`, `reference/sql/statements/create-index.md#include-columns` |
| Index JSON or VARIANT | `search/json.md` |
| Search files, lakes or other databases | `search/files-and-data-lakes.md`, `search/views.md` |
| Facets and term statistics | `reference/sql/functions/search/term-dictionary.md` |
| Highlighting | `reference/sql/functions/search/highlighting.md` |
| Vector search | `reference/sql/functions/vector.md#choosing-a-metric`, `search/vector-search.md` |
| Hybrid search | `search/hybrid-search.md`, `search/recipes/ranking/reciprocal-rank-fusion.md` |
| Embeddings from SQL | `reference/sql/functions/ai.md` |
| Geospatial search | `search/geospatial-search.md`, `reference/sql/functions/search/geo.md`, `reference/sql/functions/search/tokenizers/encode-geojson.md`, `reference/sql/functions/search/tokenizers/encode-geopoint.md` |
| Inspect a plan and index statistics | `search/full-text-search.md#inspecting-the-query-plan`, `search/visibility-and-maintenance.md#introspection` |
| Change the schema of an indexed table | `search/visibility-and-maintenance.md#schema-changes-on-an-indexed-table` |
| Primary keys and UNIQUE | `search/inverted-index.md` |
| Migrate from Elasticsearch | `get-started/migration/elasticsearch.md`, then the "Coming from Elasticsearch" section of each function page |
