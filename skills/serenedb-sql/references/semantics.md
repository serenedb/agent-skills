# Differences from PostgreSQL on a server

Each row was checked on a server. Where a page is wrong, the serenedb-docs
errata has the row.

| Area | On SereneDB | Read |
|---|---|---|
| identifiers | unquoted names fold to lowercase; quoted names are case-sensitive on server tables | `reference/sql/identifiers-and-keywords.md#table-and-column-names` |
| integer division | `/` truncates; `//` also divides integers | `compatibility/core-sql-compatibility.md#integer-division-operator-` |
| division by zero | raises 22012 as in PostgreSQL, on integers and floats; `TRY(1/0)` is NULL | `compatibility/core-sql-compatibility.md#floating-point-arithmetic`, `sql/expressions/try.md` |
| float overflow | `1e308 * 10` is `Infinity`, where PostgreSQL raises an error | `compatibility/core-sql-compatibility.md#floating-point-arithmetic` |
| NUMERIC | bare `NUMERIC` is `DECIMAL(38,10)`; division involving DECIMAL returns DOUBLE | `sql/data_types/numeric.md` |
| VARCHAR(n), CHAR(n) | lengths are not enforced and CHAR is not padded; use a CHECK constraint | `sql/data_types/text.md` |
| NULL order | `DESC` puts NULLs last; `SET SESSION default_null_order = 'nulls_last_on_asc_first_on_desc'` gives PostgreSQL's order | `sql/query_syntax/orderby/index.md` |
| comparisons | string literals cast to the other side: `1 = '1.1'` is true | `compatibility/sql_quirks.md` |
| `IN` | `1 IN (0, NULL)` is NULL, `1 IN [0, NULL]` is false; `IN` on a string tests for a substring | `reference/sql/expressions/operators.md#in` |
| `regexp_matches` | returns a boolean and refuses the `g` option; `regexp_match` returns the captures | `sql/functions/regular_expressions.md`, `compatibility/core-sql-compatibility.md#pattern-matching` |
| `regexp_extract` | returns an empty string when nothing matches | `sql/functions/regular_expressions.md` |
| `~`, `SIMILAR TO` | `~` matches partially as in PostgreSQL; `SIMILAR TO` must match the whole string | `sql/functions/pattern_matching/index.md` |
| `format` | PostgreSQL specifiers `%s`, `%I`, `%L`; `printf` is C-style | `sql/functions/text.md#formatters` |
| date formatting | `to_char`, `to_date` and `to_number` take PostgreSQL patterns; `strftime` and `strptime` take `%` specifiers | `sql/functions/dateformat.md` |
| `generate_series` | returns rows and includes the stop value; `range` returns a list and excludes it | `sql/functions/list.md` |
| arrays | LIST is the PostgreSQL-style array; `cardinality` of a nested array counts the outer elements only | `sql/data_types/list.md` |
| JSON operators | `->` and `->>` on JSON values take keys and indexes; on text values they also read JSONPath. JSON indexes from 0, lists from 1 | `data_import_and_export/json/json_functions.md` |
| `jsonb` | the same type as `json`: it keeps its text, so key order, duplicate keys and whitespace count in comparisons; no `jsonb_*` functions and no `@>` or `?` | `compatibility/data-type-compatibility.md` |
| GROUP BY | no functional dependencies: select only grouped columns, or use `GROUP BY ALL` or `any_value` | `compatibility/core-sql-compatibility.md#exploiting-functional-dependencies-for-group-by` |
| TABLESAMPLE | `TABLESAMPLE 10` takes 10 rows, and `10%`, `SYSTEM (10)` and `BERNOULLI (10)` a percentage; sampling happens before WHERE | `sql/samples/index.md` |
| `clock_timestamp()` | equals `now()`, the transaction time | not documented |
| type names | `pg_typeof` returns PostgreSQL names such as `text`, `typeof` returns SereneDB's own such as `VARCHAR` | `sql/functions/utility.md` |
| isolation | repeatable read by default; READ COMMITTED refreshes per statement until the first DDL; SERIALIZABLE is refused | `sql/statements/transactions.md#isolation-level` |
| savepoints and cursors | no `SAVEPOINT`, `DECLARE ... CURSOR` or `FETCH` | `compatibility/core-sql-compatibility.md` |
| `SET` | plain `SET` of `default_null_order` or `preserve_insertion_order` is GLOBAL and needs a superuser; `sdb_` search settings, `integer_division` and `threads` stay in the session; `memory_limit` is global only | `sql/statements/set/index.md#scopes` |
| LISTEN and NOTIFY | refused with "not supported" | `compatibility/core-sql-compatibility.md` |
| timeouts | `statement_timeout` and `max_execution_time` cancel; `lock_timeout` and `idle_in_transaction_session_timeout` are accepted with a warning and ignored | `reference/settings.md` |
| PostgreSQL settings | those missing from the settings page, such as `work_mem`, fail with `unrecognized configuration parameter` | `reference/settings.md` |
