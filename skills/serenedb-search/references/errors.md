# Search errors and where they are explained

Messages as the targeted serened build prints them. Most are not quoted on any
page, so a search for the message may miss; go to the page listed here.

| Message contains | Cause | Read |
|---|---|---|
| `TSQUERY expression evaluated outside an @@ match against an inverted-indexed column` | `@@` on a relation without an inverted index | `sql/indexes/inverted/index.md#querying-an-inverted-index` |
| `@@ requires an inverted-indexed column on one side` | the left side of `@@` is not an indexed column of the scanned relation | `sql/indexes/inverted/index.md#querying-an-inverted-index` |
| `bm25() requires an inverted index scan in the same sub-query` | the scorer's `tableoid` does not come from an index scan in that subquery | `sql/functions/search/scoring.md#requirements` |
| `Only one scorer function is allowed per inverted index` | two scorers on one scan | `sql/functions/search/scoring.md#requirements` |
| `ts_phrase field should have Positions and Frequency features enabled` | a multi-token phrase on a dictionary without `position` | `sql/statements/create_text_search_dictionary/index.md#feature-flags` |
| `Unsupported index features are specified` | a flag the template does not support | `sql/statements/create_text_search_dictionary/index.md#feature-flags` |
| `Inverted index function called outside inverted index context` | a search or geo predicate outside the WHERE of an index scan | `sql/functions/search/geo.md#geospatial-functions` |
| `'ivf' is a built-in opclass; use the options form 'ivf (...)'` | `emb ivf` without options | `sql/indexes/inverted/vector-search.md#creating-a-vector-index` |
| `field prefixes need a whole-index operand` | `title:x` in `to_tsquery` with a column on the left | `sql/functions/search/full-text.md#to_tsquerytext` |
| `split_text(): unknown option` | options of the former fused template | `sql/functions/search/tokenizers/split_text.md#coming-from-the-former-split_text-template` |
| `unrecognized parameter "pk"` | there is no `pk` option; row identity comes from the source | `sql/indexes/inverted/views.md#row-identity` |
| `materialising real columns from this view-backed inverted index is not yet supported` | a view with VALUES, UNION ALL or joins | `sql/indexes/inverted/views.md#generic-views` |
| `has unsupported type VARIANT and can not be indexed` | a bare VARIANT column | `sql/indexes/inverted/json.md#indexing-a-variant-sub-field` |
| `only inverted indexes are supported on a search-backed table` | an ART index on a search table | `data_import_and_export/opentelemetry.md#tables` |
| `unrecognized configuration parameter "sdb_nprobe"` | a setting name from 26.08 and older | `sql/indexes/inverted/maintenance.md#session-settings` (`sdb_ivf_search_nprobe`) |
| `Unknown index type: gin` | a PostgreSQL GIN habit | references/postgres-fts.md |
