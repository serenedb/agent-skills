# Reading order per task

Pages in the order to read them. Section anchors work with `read_doc`.

| Task | Pages |
|---|---|
| Create a full-text index | `sql/indexes/inverted/index.md#creating-an-inverted-index`, `sql/indexes/inverted/index.md#operator-classes-and-fields`, `sql/statements/create_index/inverted.md`, `sql/indexes/inverted/text-analysis.md`, `sql/statements/create_text_search_dictionary/index.md#the-analyzer-expression` |
| Write term, phrase, prefix, fuzzy, boolean or range queries | `sql/indexes/inverted/full-text-search.md`, then `sql/functions/search/full-text.md` by section, then `sql/data_types/tsquery.md` |
| Parse user input | `sql/functions/search/full-text.md#postgresql-compatible-parsers`, `sql/indexes/inverted/full-text-search.md#postgresql-compatible-query-parsers` |
| One query over several fields | `sql/functions/search/full-text.md#to_tsquerytext` (a `tableoid @@ to_tsquery('title:a OR body:b')` query) |
| Rank results | `sql/indexes/inverted/ranking.md`, `sql/functions/search/scoring.md#requirements`, `sql/functions/search/scoring.md#choosing-a-scorer` |
| Fast top k | `sql/indexes/inverted/ranking.md#top-k-queries-and-wand-pruning`, `sql/functions/search/scoring.md#top-k-and-wand-pruning`, `sql/statements/create_index/inverted.md#index-options` |
| Boost and per-clause scoring | `sql/functions/search/scoring.md#boosting`, `sql/functions/search/scoring.md#per-node-score-control` |
| Design or debug analysis | `sql/indexes/inverted/text-analysis.md`, `sql/statements/create_text_search_dictionary/index.md`, then the template page |
| Make writes visible and maintain the index | `sql/indexes/inverted/maintenance.md#visibility-and-the-refresh-model`, `sql/statements/vacuum/index.md#inverted-index-maintenance`, `sql/indexes/inverted/maintenance.md#background-intervals` |
| Decide what to index | `sql/indexes/inverted/modeling.md`, `sql/statements/create_index/inverted.md#include-columns` |
| Index JSON or VARIANT | `sql/indexes/inverted/json.md` |
| Search files, lakes or other databases | `sql/indexes/inverted/external-data.md`, `sql/indexes/inverted/views.md` |
| Facets and term statistics | `sql/functions/search/term-dictionary.md` |
| Highlighting | `sql/functions/search/highlighting.md` |
| Vector search | `sql/functions/vector.md#operators-metrics-and-the-ivf-index`, `sql/indexes/inverted/vector-search.md` |
| Hybrid search | `sql/indexes/inverted/hybrid-search.md`, `cookbook/search/reciprocal-rank-fusion.md` |
| Embeddings from SQL | `sql/functions/ai.md` |
| Geospatial search | `sql/indexes/inverted/geospatial-search.md`, `sql/functions/search/geo.md`, `sql/functions/search/tokenizers/encode_geojson.md`, `sql/functions/search/tokenizers/encode_geopoint.md` |
| Inspect a plan and index statistics | `sql/indexes/inverted/full-text-search.md#inspecting-the-query-plan`, `sql/indexes/inverted/maintenance.md#introspection` |
| Change the schema of an indexed table | `sql/indexes/inverted/maintenance.md#schema-changes-on-an-indexed-table` |
| Search tables (`WITH (storage = 'search')`) | `data_import_and_export/opentelemetry.md#tables`, the only page about them |
| ART indexes, primary keys and UNIQUE | `sql/indexes/index.md`, `sql/indexes/art.md` |
| Migrate from Elasticsearch | `sql/indexes/inverted/migrating-from-elasticsearch.md`, then the "Coming from Elasticsearch" section of each function page |
