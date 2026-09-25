# PostgreSQL full-text habits and their replacements

`@@` and the parser names look familiar. Underneath is an inverted index with
analyzers, and there are no tsvector columns.

| PostgreSQL | SereneDB | Read |
|---|---|---|
| a `tsvector` column, `to_tsvector()` | a text search dictionary plus `CREATE INDEX ... USING inverted` | `sql/indexes/inverted/index.md#creating-an-inverted-index` |
| GIN or GiST index | `USING inverted` | `sql/statements/create_index/inverted.md` |
| `to_tsquery('a & b:*')` | `to_tsquery` reads Lucene syntax: `'a AND b*'` | `sql/functions/search/full-text.md#to_tsquery` |
| `plainto_tsquery`, `phraseto_tsquery`, `websearch_to_tsquery` | exist, with PostgreSQL-like behaviour. One difference: a word without tokens, such as a stop word or a lone `&`, makes `websearch_to_tsquery` and `to_tsquery` find nothing | `sql/indexes/inverted/full-text-search.md#postgresql-compatible-query-parsers` |
| `ts_rank`, `ts_rank_cd` | `BM25(<index>.tableoid)`, `TFIDF(...)` and other scorers | `sql/functions/search/scoring.md` |
| `setweight` and A to D weights | per-clause boosts with `^` | `sql/functions/search/scoring.md#boosting` |
| `ts_headline` | `ts_highlight` | `sql/functions/search/highlighting.md` |
| `ts_stat` | `ts_dict_*` aggregates | `sql/functions/search/term-dictionary.md` |
| `ts_debug`, `ts_parse`, `ts_lexize` | `ts_lexize` and the template functions | `sql/functions/search/full-text.md#ts_lexize` |
| `<->` phrase distance, where 1 means adjacent | `##` counts the tokens between, where 0 means adjacent; `<->` on TSQUERY is an error | `sql/functions/search/full-text.md#tsquery-operators` |
| `@@` anywhere in an expression | `@@` only in WHERE, on a column an inverted index covers, in the table or by the index's name | `sql/functions/search/full-text.md#match-operator` |

The compatibility page lists these PostgreSQL functions as unsupported without
naming replacements: `compatibility/core-sql-compatibility.md#text-search`.
