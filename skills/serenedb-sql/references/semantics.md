# Differences from PostgreSQL on a server

Each row was checked on a server. Where a page is wrong, the serenedb-docs
errata has the row.

| Area | On SereneDB | Read |
|---|---|---|
| identifiers | unquoted names fold to lowercase; quoted names are case-sensitive on server tables | `reference/sql/identifiers-and-keywords.md#table-and-column-names` |
| integer division | `/` truncates; `//` also divides integers | `reference/postgresql-compatibility/sql.md#integer-division-operator-` |
| division by zero | raises 22012 as in PostgreSQL, on integers and floats; `TRY(1/0)` is NULL | `reference/postgresql-compatibility/sql.md#floating-point-arithmetic`, `reference/sql/expressions/conditional.md` |
| float overflow | `1e308 * 10` is `Infinity`, where PostgreSQL raises an error | `reference/postgresql-compatibility/sql.md#floating-point-arithmetic` |
| NUMERIC | bare `NUMERIC` is `DECIMAL(38,10)`; division involving DECIMAL returns DOUBLE | `reference/sql/types/numeric.md` |
| VARCHAR(n), CHAR(n) | lengths are not enforced and CHAR is not padded; use a CHECK constraint | `reference/sql/types/text.md` |
| NULL order | `DESC` puts NULLs last; `SET SESSION default_null_order = 'nulls_last_on_asc_first_on_desc'` gives PostgreSQL's order | `reference/sql/select/index.md` |
| comparisons | string literals cast to the other side: `1 = '1.1'` is true | `reference/postgresql-compatibility/behavior-differences.md` |
| `IN` | `1 IN (0, NULL)` is NULL, `1 IN [0, NULL]` is false; `IN` on a string tests for a substring | `reference/sql/expressions/operators.md#in` |
| `regexp_matches` | returns a boolean and refuses the `g` option; `regexp_match` returns the captures | `reference/sql/functions/pattern-matching.md`, `reference/postgresql-compatibility/sql.md#pattern-matching` |
| `regexp_extract` | returns an empty string when nothing matches | `reference/sql/functions/pattern-matching.md` |
| `~`, `SIMILAR TO` | `~` matches partially as in PostgreSQL; `SIMILAR TO` must match the whole string | `reference/sql/functions/pattern-matching.md` |
| `format` | PostgreSQL specifiers `%s`, `%I`, `%L`; `printf` is C-style | `reference/sql/functions/text.md#formatters` |
| date formatting | `to_char`, `to_date` and `to_number` take PostgreSQL patterns; `strftime` and `strptime` take `%` specifiers | `reference/sql/functions/date-formatting.md` |
| `generate_series` | returns rows and includes the stop value; `range` returns a list and excludes it | `reference/sql/functions/lists-and-arrays.md` |
| arrays | LIST is the PostgreSQL-style array; `cardinality` of a nested array counts the outer elements only | `reference/sql/types/arrays-and-lists.md` |
| JSON operators | `->` and `->>` on JSON values take keys and indexes; on text values they also read JSONPath. JSON indexes from 0, lists from 1 | `reference/sql/functions/json.md` |
| `jsonb` | the same type as `json`: it keeps its text, so key order, duplicate keys and whitespace count in comparisons; no `jsonb_*` functions and no `@>` or `?` | `reference/postgresql-compatibility/data-types.md` |
| GROUP BY | no functional dependencies: select only grouped columns, or use `GROUP BY ALL` or `any_value` | `reference/postgresql-compatibility/sql.md#exploiting-functional-dependencies-for-group-by` |
| TABLESAMPLE | `TABLESAMPLE 10` takes 10 rows, and `10%`, `SYSTEM (10)` and `BERNOULLI (10)` a percentage; sampling happens before WHERE | `reference/sql/select/sampling.md` |
| `clock_timestamp()` | equals `now()`, the transaction time | not documented |
| type names | `pg_typeof` returns PostgreSQL names such as `text`, `typeof` returns SereneDB's own such as `VARCHAR` | `reference/sql/functions/utility.md` |
| isolation | repeatable read by default; READ COMMITTED refreshes per statement until the first DDL; SERIALIZABLE is refused | `reference/sql/statements/transactions.md#isolation-level` |
| savepoints and cursors | no `SAVEPOINT`, `DECLARE ... CURSOR` or `FETCH` | `reference/postgresql-compatibility/sql.md` |
| `SET` | plain `SET` of `default_null_order` or `preserve_insertion_order` is GLOBAL and needs a superuser; `sdb_` search settings, `integer_division` and `threads` stay in the session; `memory_limit` is global only | `reference/sql/statements/set.md#scopes` |
| LISTEN and NOTIFY | refused with "not supported" | `reference/postgresql-compatibility/sql.md` |
| timeouts | `statement_timeout` and `max_execution_time` cancel; `lock_timeout` and `idle_in_transaction_session_timeout` are accepted with a warning and ignored | `reference/settings.md` |
| PostgreSQL settings | those missing from the settings page, such as `work_mem`, fail with `unrecognized configuration parameter` | `reference/settings.md` |
