# Search errors and where they are explained

Messages as the server prints them. Most are not quoted on any page, so a
search for the message may miss. Go to the page listed here.

| Message contains | Cause | Read |
|---|---|---|
| ``TSQUERY expression evaluated outside an `@@` match against an inverted-indexed column`` | `@@` the index scan could not take: in a select list, in a CASE or ORed with a condition the index cannot serve | `search/index.md#querying-an-inverted-index` |
| `@@ requires an inverted-indexed column on one side` | the column or expression has no inverted index, or the query names a view instead of its index | `search/index.md#querying-an-inverted-index` |
| `requires an inverted index scan in the same sub-query` | a scorer, `ts_highlight` or `ts_offsets` whose subquery has no index scan; over a table it needs a search predicate there | `reference/sql/functions/search/scoring.md#requirements` |
| `Only one scorer function is allowed per inverted index` | two scorers on one scan | `reference/sql/functions/search/scoring.md#requirements` |
| `ts_phrase on a column without positions needs the column's text in the index` | a multi-token phrase on a view index whose dictionary lacks `position` and that does not keep the text | `search/full-text-search.md#phrases-without-positions` |
| `Unsupported index features are specified` | a flag the template does not support | `reference/sql/statements/create-text-search-dictionary/index.md#feature-flags` |
| `missing feature 'frequency' required` | `position` or `norm` without `frequency`; `offset` needs `position` the same way | `reference/sql/statements/create-text-search-dictionary/index.md#feature-flags` |
| `optimize_top_k is a table option` | the option is on an index over a table | `search/relevance.md#top-k-queries-and-wand-pruning` |
| `Inverted index function called outside inverted index context` | a geo predicate or a `*_matches` call outside WHERE, such as `ORDER BY ST_Distance_Centroid(...)` | `reference/sql/functions/search/geo.md#geospatial-functions` |
| `Unknown opclass 'ivf'` with `no text dictionary by that name` | `emb ivf` without options | `search/vector-search.md#creating-a-vector-index` |
| `field prefixes need a whole-index operand` | `title:x` in `to_tsquery` with a column on the left | `reference/sql/functions/search/full-text.md#to_tsquery` |
| `split_text(): unknown option` | `locale`, `stemming`, `stopwords` and others are separate stages | `reference/sql/functions/search/tokenizers/split-text.md#coming-from-the-former-split_text-template` |
| `unrecognized parameter "pk"` | there is no `pk` option; row identity comes from the source | `search/views.md#row-identity` |
| `materialising real columns from this view-backed inverted index is not yet supported` | selecting a column the index of a generic view does not store | `search/views.md#generic-views` |
| `has unsupported type VARIANT and can not be indexed` | a bare VARIANT column | `search/json.md#indexing-a-variant-sub-field` |
| `unrecognized configuration parameter "sdb_nprobe"` | the setting is `sdb_ivf_search_nprobe`; ignore the server's `Did you mean` | `search/visibility-and-maintenance.md#session-settings` |
| `syntax error at or near "("` in CREATE TEXT SEARCH DICTIONARY | the PostgreSQL option list `(TEMPLATE = ...)` | `reference/sql/statements/create-text-search-dictionary/index.md#the-analyzer-expression` |
| `access method "gin" does not exist` | a PostgreSQL GIN habit | references/postgres-fts.md |
