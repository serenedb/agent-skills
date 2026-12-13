---
name: serenedb-query
description: >-
  Runs SQL against a SereneDB server for the user: connects with the right
  defaults, checks the statement first, runs it read-only unless asked to
  write, bounds the output and looks up errors in the SereneDB docs. Use it
  when the user asks to query, inspect or change data in SereneDB or to answer
  a question from data stored there. Not for SQL over local files; see
  serenedb-files.
license: Apache-2.0
compatibility: Needs psql or a PostgreSQL driver, and a reachable SereneDB server.
---

# Querying a SereneDB server

Follow the steps in order.

## 1. Find the server

- Use connection details from the user or the environment (`PGHOST`,
  `PGPORT`, `PGUSER`, `PGDATABASE`). Otherwise try the defaults: host
  `127.0.0.1`, port `7890`, user `postgres`, database `postgres`.
- Never put a password on the command line. Use `PGPASSWORD` from the user's
  environment or a `.pgpass` file.
- Keep keys out of statements too. A server has no `getenv()`, so read a key
  for `CREATE SECRET` with psql's `\getenv key_id AWS_ACCESS_KEY_ID` and write
  `:'key_id'` in the statement.
  `data/object-storage/credentials.md#keeping-keys-out-of-scripts`
- Use real `psql` or a driver the project already has. Do not use
  `serenedb psql`: it runs statements in a client-side engine with different
  semantics.

```bash
psql -X -h 127.0.0.1 -p 7890 -U postgres -d postgres -Atc 'select version()'
```

- **"Connection refused"**: check the port, which is 7890 by default.
- **"password authentication failed" or "no password supplied"**: check the
  user (`-U postgres`), then ask whether `postgres` has a password.

The serenedb-setup skill covers both.

## 2. Write the SQL

- **For a question in words,** look at the schema first:
  `SELECT table_schema, table_name FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog', 'information_schema')`,
  then `DESCRIBE <table>` for the tables involved.
- **Look up every function and operator** you are not sure of with the
  serenedb-docs skill. For search, see serenedb-search; for PostgreSQL habits,
  see serenedb-sql.
- **Quote identifiers exactly as they were created.** Unquoted names fold to
  lowercase.

## 3. Check it

- Run MCP `check_sql` if the server has an MCP endpoint, or `EXPLAIN` through
  psql.
- Fix what it reports before running anything.
- A Valid plan can still fail at run time: a FILTER that holds a search
  predicate such as `@@` does. The serenedb-search skill reads such plans.

## 4. Bound the result

- If the query can return many rows, add a `LIMIT` or an aggregation. Ask
  before running an unbounded query over a large table.
- Estimate size first when unsure:
  `SELECT count(*) FROM (<query>) q` with the same filters.

## 5. Run it

Read-only by default, with a time limit:

```bash
psql -X -q -h 127.0.0.1 -p 7890 -U postgres -d postgres -v ON_ERROR_STOP=1 --csv <<'SQL'
BEGIN READ ONLY;
SET LOCAL max_execution_time = 60000;
<QUERY>;
COMMIT;
SQL
```

- **Writes.** Only when the user asked for them. Show the statements first and
  drop `READ ONLY`.
- **Settings.** Keep any the query needs as `SET LOCAL` inside the
  transaction. A plain `SET` of some engine options is GLOBAL and changes
  every session. `reference/sql/statements/set.md#scopes`

## 6. Handle errors

- **Paste the whole error into the docs search** (serenedb-docs), and check
  the error table in serenedb-search for search errors.
- **"Table ... does not exist"**: list tables, and check how the name was
  quoted when it was created.
- **"current transaction is aborted"**: an earlier statement failed, and
  SereneDB has no savepoints. Start the transaction again.
- **"canceling statement due to statement timeout"**: the query hit
  `max_execution_time`. Narrow it or ask before raising the limit.
- **"transaction is launched in read-only mode"**: the statement writes;
  confirm with the user before rerunning without `READ ONLY`.

## 7. Present the result

Show at most 100 rows and say when you cut the output. For a question in
words, answer it in one or two sentences under the table.
