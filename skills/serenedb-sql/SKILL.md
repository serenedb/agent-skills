---
name: serenedb-sql
description: >-
  Writes, ports and tunes SQL for a SereneDB server: which functions, types
  and statements exist, where their meaning differs from PostgreSQL, how
  transactions and SET scopes behave, how to introspect sessions, settings and
  sizes and how to read a plan when a query is slow.
  Use it when porting PostgreSQL SQL, an ORM or migrations to SereneDB, when a
  function or statement is missing or behaves differently, or when a query is
  slow or runs out of memory. Not for search features (serenedb-search) or
  driver and ORM code (serenedb-apps).
license: Apache-2.0
compatibility: Checking SQL needs a SereneDB server for check_sql, roles and server settings. Lookups and EXPLAIN also work in serenedb shell.
---

# SQL on a SereneDB server

SereneDB accepts PostgreSQL syntax and most PostgreSQL clients, and adds
statements and clauses for analytics (section 8). Many PostgreSQL functions
exist, some are missing and a few behave differently without an error. Look
things up with the serenedb-docs skill; this one says what to look up and how
to confirm it.

## 1. Resolve every PostgreSQL-flavoured name first

Run `describe_object(name)` for each function, type and statement you are not
sure about. There are three outcomes:
1. **A documented section:** read it.
2. **"The server has it, undocumented":** it exists; assume PostgreSQL
   semantics and probe (section 5).
3. **Nothing:** read the compatibility page, which says Yes, Partial or No per
   feature. It is long, so list its sections with
   `list_docs('compatibility/core-sql-compatibility.md')` and read the one you
   need.

Always look these up before using them:
- **Text:** `format`, `printf`, `encode` and `decode`;
- **Patterns:** `regexp_matches`, `regexp_match`, `~` and `SIMILAR TO`;
- **Dates:** `to_char`, `to_date`, `to_timestamp` and `clock_timestamp`;
- **Series and arrays:** `generate_series`, `range`, `array_lower` and
  `array_upper`;
- **JSON:** every `json_*` and `jsonb_*` function.

## 2. Differences that fail quietly

`check_sql` cannot see these. Each names its page; references/semantics.md
has the rest.

- **Identifiers.** Unquoted names fold to lowercase. Quoted names are
  case-sensitive on server tables: after `CREATE TABLE MyTable`,
  `FROM "MyTable"` fails.
  `reference/sql/identifiers-and-keywords.md#table-and-column-names`
- **NUMERIC and VARCHAR.** Bare `NUMERIC` is `DECIMAL(38,10)`, so declare
  precision and scale. Lengths in `VARCHAR(n)` are not enforced.
  `reference/sql/types/numeric.md`, `reference/sql/types/text.md`
- **NULL order.** `ORDER BY ... DESC` puts NULLs last, where PostgreSQL puts
  them first. Write `NULLS FIRST` or `NULLS LAST` in ported queries, or set
  `default_null_order` with `SET SESSION`. `reference/sql/select/index.md`
- **Comparisons coerce.** `1 = '1.1'` and `true = 1` are true. Cast literals
  to the column's type. `reference/postgresql-compatibility/behavior-differences.md`
- **Regex and format.** `regexp_matches` returns a boolean, and `format` takes
  PostgreSQL specifiers (`%s`, `%I`, `%L`).
  `reference/sql/functions/pattern-matching.md`, `reference/sql/functions/text.md#format-syntax`
- **JSON.** On JSON values, `->` and `->>` take PostgreSQL keys and indexes;
  `json_value` takes a JSONPath.
  `reference/sql/functions/json.md`
- **jsonb.** `jsonb` is `json` and keeps its text as written, so key order
  changes a comparison. The `jsonb_*` functions and the `jsonb` operators such
  as `@>` do not exist. `reference/postgresql-compatibility/data-types.md`

## 3. What the server refuses

These fail to parse:
- `SAVEPOINT`;
- `DECLARE ... CURSOR` and `FETCH`;
- `SELECT ... FOR UPDATE` and `FOR SHARE`;
- `FETCH FIRST ... WITH TIES` (the `ONLY` form works);
- `GENERATED ... AS IDENTITY`: use a sequence default;
- `CREATE DOMAIN`;
- `CREATE UNLOGGED TABLE`;
- `CREATE MATERIALIZED VIEW`: use `CREATE TABLE ... AS`;
- `CREATE INDEX CONCURRENTLY`;
- `CREATE EXTENSION`, `INSTALL` and `LOAD`: extensions are built in.

These parse and answer that they are not supported:
- PL/pgSQL bodies; SQL-language `CREATE FUNCTION` works;
- `EXPLAIN` options such as `BUFFERS` and `VERBOSE`; `ANALYZE` and `FORMAT`
  work;
- `LISTEN`, `NOTIFY` and `UNLISTEN`.

The first section of `reference/postgresql-compatibility/sql.md` has the list.

## 4. Transactions and settings

- The default isolation is repeatable read; SERIALIZABLE is refused.
  READ COMMITTED sees new commits per statement only until the transaction
  first runs DDL, then keeps that snapshot. `reference/sql/statements/transactions.md#isolation-level`
- One failed statement aborts the whole transaction, and without savepoints
  nothing inside it can be kept. A later COMMIT rolls back.
- The scope of a plain `SET` depends on the setting
  (`reference/sql/statements/set.md#scopes`):
  - Engine options such as `default_null_order` and `preserve_insertion_order`
    are GLOBAL: the change reaches every session and needs a superuser.
  - `sdb_` search settings, `integer_division` and `threads` stay in the
    session.
  - `memory_limit` is global only.

  Use `SET LOCAL` inside a transaction, or `SET SESSION`.

## 5. Check before handing SQL over

1. `check_sql` on every statement: it catches parse errors and missing
   functions.
2. A literal-only probe on the server for each semantic you rely on:
   `SELECT 7/2, 1 = '1.1', format('%s', 1)`. `check_sql` also shows
   constants folded into the plan.
3. Probe on the server through `psql` or a driver: `serenedb shell` and
   `serenedb psql` run their own local engine.

## 6. Introspection

references/introspection.md lists what to query about sessions, settings,
sizes, catalog objects and metrics. `sdb_settings()` lists the settings in
effect, and the `sdb_flags` table holds the process flags.

## 7. Slow queries and memory

Triage in this order:
1. `analytics/performance/index.md`.
2. The plan from `check_sql`.
3. `EXPLAIN ANALYZE` through psql, only when running the query is acceptable.

- **Search queries:** read the plan markers in the serenedb-search skill.
- **Operating-system limits for inverted indexes:** open files and
  `vm.max_map_count`, in `analytics/performance/memory.md`.
- **Advice for another setup:** parts of `cookbook/performance/` were written
  for an embedded library. references/performance.md says which parts apply to a
  server.

## 8. SQL beyond PostgreSQL

These work on the server:
- `GROUP BY ALL`, `SELECT * EXCLUDE` and `COLUMNS(*)`;
- `PIVOT` and `ASOF` joins;
- list comprehensions;
- `QUALIFY` (`reference/sql/select/window-and-qualify.md`).

`reference/postgresql-compatibility/serenedb-extensions.md` is the index. Prefer standard SQL when
PostgreSQL clients, ORMs or migrations must keep working elsewhere.

## References

- references/semantics.md: differences from PostgreSQL, each with its page
- references/introspection.md: what to query to inspect a server
- references/performance.md: which performance pages apply to a server
