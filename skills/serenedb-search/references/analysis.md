# Choosing an analyzer: which page to read

Every template has a page under `sql/functions/search/tokenizers/`, and
`sql/statements/create_text_search_dictionary/index.md#feature-flags` shows
which feature flags each template supports. Preview any choice with
`ts_lexize` and the template's function form before creating the index.

## By data

| Data | Start with |
|---|---|
| prose in a Western language, with ranking and phrases | `sql/functions/search/tokenizers/split_text.md#building-a-language-dictionary` |
| Turkish, Azerbaijani, Lithuanian or Greek casing | `sql/functions/search/tokenizers/normalize_tokens.md` |
| Chinese, Japanese, Thai and other scripts without spaces | `sql/functions/search/tokenizers/split_text_icu.md` |
| logs, identifiers, versions, URLs | `sql/functions/search/tokenizers/split_by_non_alpha.md` |
| one known separator | `sql/functions/search/tokenizers/split_text_csv.md` |
| several separators | `sql/functions/search/tokenizers/split_by_delimiters.md` |
| complex separators or extraction | `sql/functions/search/tokenizers/split_by_pattern.md` |
| exact codes, tags or categories | no dictionary; see `sql/statements/create_text_search_dictionary/keyword.md` |
| paths and domain names | `sql/functions/search/tokenizers/expand_path.md` |
| locale-aware ordering | `sql/functions/search/tokenizers/collate_tokens.md` |
| labels or semantic expansion from a model | `sql/functions/search/tokenizers/classify_text.md`, `sql/functions/search/tokenizers/find_nearest_words.md` |
| near duplicates | `sql/functions/search/tokenizers/minhash.md` |
| geo shapes or points | `sql/functions/search/tokenizers/encode_geojson.md`, `sql/functions/search/tokenizers/encode_geopoint.md` |
| several analyses of one column | `sql/statements/create_text_search_dictionary/union.md` |
| an analysis written as a SQL expression | `sql/statements/create_text_search_dictionary/sql.md` |

## By query

| Query | Needs | Read |
|---|---|---|
| scoring | `frequency`, plus `norm` to weigh document length | `sql/functions/search/scoring.md#requirements` |
| phrases and `##` | `position`; without it they run slower, from the stored text | `sql/indexes/inverted/text-analysis.md#token-positions-and-feature-flags` |
| stored highlight offsets | `offset` | `sql/functions/search/highlighting.md` |
| prefix and type-ahead | edge n-grams, or `ts_starts_with` | `sql/functions/search/tokenizers/generate_ngrams.md` |
| infix and `LIKE '%x%'` | a wildcard n-gram dictionary | `sql/functions/search/tokenizers/generate_wildcard_ngrams.md` |
| substrings in code or logs | sparse n-grams | `sql/functions/search/tokenizers/generate_sparse_ngrams.md#substring-search` |
| typos | `ts_levenshtein`, or `ts_ngram` over n-grams | `cookbook/search/fuzzy-search.md` |
| synonyms | a synonym stage after lowercasing | `sql/functions/search/tokenizers/expand_solr_synonyms.md` |
| fast multi-word matching | shingles | `sql/functions/search/tokenizers/generate_shingles.md` |
| stopword removal and stemming | the stage pages | `sql/functions/search/tokenizers/remove_stopwords.md`, `sql/functions/search/tokenizers/stem_words.md` |

Stage order matters: fold case and accents first, then filter stopwords, then
stem, and build n-grams last.
`sql/functions/search/tokenizers/split_text.md#building-a-language-dictionary`
walks through it. A synonym stage looks tokens up byte for byte, so put it
before stemming or spell its map in stems.
