# PostgreSQL full-text habits and their replacements

`@@` and the parser names look familiar. Underneath is an inverted index with
analyzers, and there are no tsvector columns.

| PostgreSQL | SereneDB | Read |
|---|---|---|
| a `tsvector` column, `to_tsvector()` | a text search dictionary plus `CREATE INDEX ... USING inverted` | `search/index.md#creating-an-inverted-index` |
| GIN or GiST index | `USING inverted` | `reference/sql/statements/create-index.md` |
| `to_tsquery('a & b:*')` | `to_tsquery` reads Lucene syntax: `'a AND b*'` | `reference/sql/functions/search/full-text.md#to_tsquery` |
| `plainto_tsquery`, `phraseto_tsquery`, `websearch_to_tsquery` | exist, with PostgreSQL-like behaviour. One difference: a word without tokens, such as a stop word or a lone `&`, makes `websearch_to_tsquery` and `to_tsquery` find nothing | `search/full-text-search.md#postgresql-compatible-query-parsers` |
| `ts_rank`, `ts_rank_cd` | `BM25(<index>.tableoid)`, `TFIDF(...)` and other scorers | `reference/sql/functions/search/scoring.md` |
| `setweight` and A to D weights | per-clause boosts with `^` | `reference/sql/functions/search/scoring.md#boosting` |
| `ts_headline` | `ts_highlight` | `reference/sql/functions/search/highlighting.md` |
| `ts_stat` | `ts_dict_*` aggregates | `reference/sql/functions/search/term-dictionary.md` |
| `ts_debug`, `ts_parse`, `ts_lexize` | `ts_lexize` and the template functions | `reference/sql/functions/search/full-text.md#ts_lexize` |
| `<->` phrase distance, where 1 means adjacent | `##` counts the tokens between, where 0 means adjacent; `<->` on TSQUERY is an error | `reference/sql/functions/search/full-text.md#tsquery-operators` |
| `@@` anywhere in an expression | `@@` only in WHERE, on a column an inverted index covers, in the table or by the index's name | `reference/sql/functions/search/full-text.md#match-operator` |

The compatibility page lists these PostgreSQL functions as unsupported without
naming replacements: `reference/postgresql-compatibility/sql.md#text-search`.
