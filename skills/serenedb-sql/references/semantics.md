# Differences from PostgreSQL on a server

Checked on the serened build the skills target. Where a page is wrong, the
serenedb-docs errata has the row.

| Area | On SereneDB | Read |
|---|---|---|
| identifiers | unquoted names fold to lowercase; quoted names are case-sensitive on server tables | `compatibility/keywords_and_identifiers.md` |
| integer division | `/` truncates; `//` also divides integers | `compatibility/core-sql-compatibility.md#integer-division-operator-` |
| division by zero | integer `1/0` and `1 % 0` return NULL | not documented |
| float division | returns `inf` or `nan` instead of an error | `compatibility/core-sql-compatibility.md#floating-point-arithmetic` |
| NUMERIC | bare `NUMERIC` is `DECIMAL(18,3)`; division involving DECIMAL returns DOUBLE | `sql/data_types/numeric.md` |
| VARCHAR(n), CHAR(n) | lengths are not enforced and CHAR is not padded; use a CHECK constraint | `sql/data_types/text.md` |
| NULL order | `DESC` puts NULLs last | `sql/query_syntax/orderby/index.md` |
| comparisons | string literals cast to the other side: `1 = '1.1'` is true | `compatibility/sql_quirks.md` |
| `IN` | `1 IN (0, NULL)` is NULL, `1 IN [0, NULL]` is false; `IN` on a string tests for a substring | `compatibility/sql_quirks.md` |
| `regexp_matches` | returns a boolean; `regexp_match` returns the captures | `sql/functions/regular_expressions.md` |
| `regexp_extract` | returns an empty string, not NULL, when nothing matches | `sql/functions/regular_expressions.md` |
| `~`, `SIMILAR TO` | `~` matches partially as in PostgreSQL; SIMILAR TO follows the SQL standard | `sql/functions/pattern_matching/index.md` |
| `format` | PostgreSQL specifiers `%s`, `%I`, `%L`; `printf` is C-style | `sql/functions/text.md` |
| date formatting | no `to_char`, `to_date` or `to_number`; use `strftime` and `strptime` | `sql/functions/dateformat.md` |
| `generate_series` | returns rows and includes the stop value; `range` returns a list and excludes it | `sql/functions/list.md` |
| arrays | LIST is the PostgreSQL-style array; `array_lower` and `array_upper` ignore the dimension argument | `sql/data_types/list.md` |
| JSON | no `jsonb`; `->` takes keys and indexes; JSON indexes from 0, lists from 1 | `data_import_and_export/json/json_functions.md` |
| GROUP BY | no functional dependencies: select only grouped columns, or use `GROUP BY ALL` or `any_value` | `compatibility/core-sql-compatibility.md#exploiting-functional-dependencies-for-group-by` |
| TABLESAMPLE | a bare number means rows unless followed by `%`; sampling happens before WHERE | `sql/samples/index.md` |
| `clock_timestamp()` | equals `now()`, the transaction time | not documented |
| type names | `pg_typeof` returns PostgreSQL names, `typeof` DuckDB names | `sql/functions/utility.md` |
| isolation | repeatable read by default; READ COMMITTED refreshes per statement until the first write; SERIALIZABLE is refused | `sql/statements/transactions.md#isolation-level` |
| savepoints and cursors | no `SAVEPOINT`, `DECLARE ... CURSOR` or `FETCH`; `LISTEN` and `NOTIFY` are refused | `compatibility/core-sql-compatibility.md` |
| `SET` | plain `SET` of an engine option is GLOBAL; `sdb_` settings and `integer_division` stay in the session; `threads` and `memory_limit` are global only | `sql/statements/set/index.md#scopes` |
| timeouts | `statement_timeout` is accepted and ignored; `max_execution_time` (milliseconds) cancels | `configuration/overview.md` |