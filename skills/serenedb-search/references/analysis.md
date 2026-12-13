# Choosing an analyzer: which page to read

Every template has a page under `sql/functions/search/tokenizers/`, and
`reference/sql/statements/create-text-search-dictionary/index.md#feature-flags` shows
which feature flags each template supports. Preview any choice with
`ts_lexize` and the template's function form before creating the index.

## By data

| Data | Start with |
|---|---|
| prose in a Western language, with ranking and phrases | `reference/sql/functions/search/tokenizers/split-text.md#building-a-language-dictionary` |
| Turkish, Azerbaijani, Lithuanian or Greek casing | `reference/sql/functions/search/tokenizers/normalize-tokens.md` |
| Chinese, Japanese, Thai and other scripts without spaces | `reference/sql/functions/search/tokenizers/split-text-icu.md` |
| logs, identifiers, versions, URLs | `reference/sql/functions/search/tokenizers/split-by-non-alpha.md` |
| one known separator | `reference/sql/functions/search/tokenizers/split-text-csv.md` |
| several separators | `reference/sql/functions/search/tokenizers/split-by-delimiters.md` |
| complex separators or extraction | `reference/sql/functions/search/tokenizers/split-by-pattern.md` |
| exact codes, tags or categories | no dictionary; see `reference/sql/statements/create-text-search-dictionary/keyword.md` |
| paths and domain names | `reference/sql/functions/search/tokenizers/expand-path.md` |
| locale-aware ordering | `reference/sql/functions/search/tokenizers/collate-tokens.md` |
| labels or semantic expansion from a model | `reference/sql/functions/search/tokenizers/classify-text.md`, `reference/sql/functions/search/tokenizers/find-nearest-words.md` |
| near duplicates | `reference/sql/functions/search/tokenizers/minhash.md` |
| geo shapes or points | `reference/sql/functions/search/tokenizers/encode-geojson.md`, `reference/sql/functions/search/tokenizers/encode-geopoint.md` |
| several analyses of one column | `reference/sql/statements/create-text-search-dictionary/union.md` |
| an analysis written as a SQL expression | `reference/sql/statements/create-text-search-dictionary/sql.md` |

## By query

| Query | Needs | Read |
|---|---|---|
| scoring | `frequency`, plus `norm` to weigh document length | `reference/sql/functions/search/scoring.md#requirements` |
| phrases and `##` | `position`; without it they run slower, from the stored text | `search/text-analysis.md#token-positions-and-feature-flags` |
| stored highlight offsets | `offset` | `reference/sql/functions/search/highlighting.md` |
| prefix and type-ahead | edge n-grams, or `ts_starts_with` | `reference/sql/functions/search/tokenizers/generate-ngrams.md` |
| infix and `LIKE '%x%'` | a wildcard n-gram dictionary | `reference/sql/functions/search/tokenizers/generate-wildcard-ngrams.md` |
| substrings in code or logs | sparse n-grams | `reference/sql/functions/search/tokenizers/generate-sparse-ngrams.md#substring-search` |
| typos | `ts_levenshtein`, or `ts_ngram` over n-grams | `search/recipes/matching/fuzzy-search.md` |
| synonyms | a synonym stage after lowercasing | `reference/sql/functions/search/tokenizers/expand-solr-synonyms.md` |
| fast multi-word matching | shingles | `reference/sql/functions/search/tokenizers/generate-shingles.md` |
| stopword removal and stemming | the stage pages | `reference/sql/functions/search/tokenizers/remove-stopwords.md`, `reference/sql/functions/search/tokenizers/stem-words.md` |

Stage order matters: fold case and accents first, then filter stopwords, then
stem, and build n-grams last.
`reference/sql/functions/search/tokenizers/split-text.md#building-a-language-dictionary`
walks through it. A synonym stage looks tokens up byte for byte, so put it
before stemming or spell its map in stems.
