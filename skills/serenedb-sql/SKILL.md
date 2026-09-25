---
name: serenedb-sql
description: >-
  Writes, ports and tunes SQL for a SereneDB server: which PostgreSQL and
  DuckDB functions, types and statements exist, where their meaning differs
  from PostgreSQL, how transactions and SET scopes behave, how to introspect
  sessions, settings and sizes and how to read a plan when a query is slow.
  Use it when porting PostgreSQL SQL, an ORM or migrations to SereneDB, when a
  function or statement is missing or behaves differently, or when a query is
  slow or runs out of memory. Not for search features (serenedb-search) or
  driver and ORM code (serenedb-apps).
license: Apache-2.0
compatibility: Checking SQL needs a serened server; lookups also work through serened shell.
---

# SQL on a SereneDB server

SereneDB accepts PostgreSQL syntax and most PostgreSQL clients, and its engine
also runs DuckDB-style SQL. Many PostgreSQL functions exist, some are missing
and a few behave differently without an error. Look things up with the
serenedb-docs skill; this one says what to look up and how to confirm it.

## 1. Resolve every PostgreSQL-flavoured name first

Run `describe_object(name)` for each function, type and statement you are not
sure about. There are three outcomes:
1. **A documented section:** read it.
2. **"The server has it, undocumented":** it exists; assume PostgreSQL
   semantics and probe (section 4).
3. **Nothing:** read the compatibility page, which says Yes, Partial or No per
   feature. It is long, so list its sections with
   `list_docs('compatibility/core-sql-compatibility.md')` and read the one you
   need.

Always look these up before using them: `format` and `printf`,
`regexp_matches` and `regexp_match`, `~` and `SIMILAR TO`, `encode` and
`decode`, `to_char`, `to_date` and `to_timestamp`, `generate_series` and
`range`, `clock_timestamp`, `array_lower` and `array_upper`, `json_*` and
`jsonb_*`.

## 2. Differences that fail quietly

`check_sql` cannot see these. Each names its page; references/semantics.md
has the rest.

- **Identifiers.** Unquoted names fold to lowercase. Quoted names are
  case-sensitive on server tables: after `CREATE TABLE MyTable`,
  `FROM "MyTable"` fails. `compatibility/keywords_and_identifiers.md`
- **Integer arithmetic.** `/` on integers truncates, and `1/0` and `1 % 0`
  return NULL instead of raising an error.
  `compatibility/core-sql-compatibility.md#integer-division-operator-`
- **NUMERIC and VARCHAR.** Bare `NUMERIC` is `DECIMAL(18,3)`, so declare
  precision and scale. Lengths in `VARCHAR(n)` are not enforced.
  `sql/data_types/numeric.md`, `sql/data_types/text.md`
- **NULL order.** `ORDER BY ... DESC` puts NULLs last, where PostgreSQL puts
  them first. Write `NULLS FIRST` or `NULLS LAST` in ported queries.
- **Comparisons coerce.** `1 = '1.1'` and `true = 1` are true. Cast literals
  to the column's type. `compatibility/sql_quirks.md`
- **Regex and format.** `regexp_matches` returns a boolean, and `format` takes
  PostgreSQL specifiers (`%s`, `%I`, `%L`). `sql/functions/text.md`
- **JSON.** `->` and `->>` take PostgreSQL keys and indexes, not JSONPath, and
  there is no `jsonb`. `data_import_and_export/json/json_functions.md`

## 3. What does not parse

SAVEPOINT, `DECLARE ... CURSOR` and `FETCH`, `SELECT ... FOR UPDATE`,
`FETCH FIRST n ROWS ONLY` (use `LIMIT`), `GENERATED ... AS IDENTITY` (use a
sequence default), CREATE DOMAIN, UNLOGGED tables, CREATE MATERIALIZED VIEW
(use `CREATE TABLE ... AS`), CREATE EXTENSION, `CREATE INDEX CONCURRENTLY`,
PL/pgSQL bodies and `EXPLAIN (ANALYZE, BUFFERS)`. SQL-language
`CREATE FUNCTION` works. `LISTEN` and `NOTIFY` parse and answer that they are
not supported. The list is on `compatibility/core-sql-compatibility.md`.

## 4. Transactions and settings

- The default isolation is repeatable read; SERIALIZABLE is refused.
  READ COMMITTED sees new commits per statement only until the transaction
  first writes, then keeps that snapshot. `sql/statements/transactions.md#isolation-level`
- One failed statement aborts the whole transaction, and without savepoints
  nothing inside it can be kept. A later COMMIT rolls back.
- A plain `SET` of an engine option (`default_null_order`,
  `preserve_insertion_order`) is GLOBAL and changes every session on the
  server; `sdb_` settings and `integer_division` stay in the session;
  `threads` and `memory_limit` are global only. Use `SET LOCAL` inside a
  transaction, or `SET SESSION`. `sql/statements/set/index.md#scopes`

## 5. Check before handing SQL over

1. `check_sql` on every statement: it catches parse errors and missing
   functions.
2. A literal-only probe on the server for each semantic you rely on:
   `SELECT 7/2, 1/0 IS NULL, format('%s', 1)`. `check_sql` also shows
   constants folded into the plan.
3. Never probe in `serened shell` or `serened psql`; their engine runs locally
   with DuckDB defaults.

## 6. Introspection

references/introspection.md lists what to query: sessions and cancellation,
settings, sizes, catalog objects and metrics. Remember:
- `sdb_*` functions exist only on the server; the shell has the `duckdb_*`
  names.
- Parentheses matter: `sdb_settings()` and the `sdb_settings` table differ.

## 7. Slow queries and memory

Triage in this order:
1. `cookbook/performance/my_workload_is_slow.md`.
2. The plan from `check_sql`.
3. `EXPLAIN ANALYZE` through psql, only when running the query is acceptable.

- **Search queries:** read the plan markers in the serenedb-search skill.
- **Operating-system limits for inverted indexes:** open files and
  `vm.max_map_count`, in `cookbook/performance/environment.md`.
- **`memory_limit`** takes absolute sizes.
- **Stale advice:** much of `cookbook/performance/` is generic DuckDB advice
  written for an embedded library. references/performance.md says which parts
  still apply.

## 8. DuckDB-style SQL

`GROUP BY ALL`, `SELECT * EXCLUDE`, `COLUMNS(*)`, `QUALIFY`, `PIVOT`, `ASOF`
joins and list comprehensions work on the server; the index is
`compatibility/sql_extensions.md`. Prefer standard SQL when PostgreSQL
clients, ORMs or migrations must keep working elsewhere.

## References

- references/semantics.md: differences from PostgreSQL, each with its page
- references/introspection.md: what to query to inspect a server
- references/performance.md: which performance pages apply to a server
