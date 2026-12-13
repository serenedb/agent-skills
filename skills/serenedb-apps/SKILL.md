---
name: serenedb-apps
description: >-
  Writes and debugs application code against SereneDB. Covers PostgreSQL
  drivers such as psycopg, node-postgres and JDBC, and ORMs such as
  SQLAlchemy. Also covers bulk loads through COPY from code, typed query
  parameters and search from code, with the langchain-serenedb vector store
  for RAG. Use it when connecting an application or framework to SereneDB,
  when a driver or ORM call fails on savepoints, cursors or parameters or
  when building search or RAG features in code. Not for ad hoc SQL
  (serenedb-query) or SQL semantics (serenedb-sql).
license: Apache-2.0
compatibility: Checked with psycopg 3.3, psycopg2 2.9, asyncpg 0.32, node-postgres 8 and SQLAlchemy 2.1. Needs a reachable serened server to verify.
---

# Application code on SereneDB

Applications reach SereneDB through the PostgreSQL wire protocol, so the usual
drivers connect unchanged. What breaks is the PostgreSQL feature surface that
drivers and ORMs use without saying so: savepoints, server-side cursors and
parameter types. Look pages up with the serenedb-docs skill; this one says
what to check in code.

## 1. Connect

- Port `7890`, user `postgres`, database `postgres`. Pass all three: drivers
  default to port 5432, the operating-system user and a database named after
  it. `integrations/index.md` lists the drivers and tested versions.
- A remote or containerised server needs a role password:
  `operate/security/client-authentication.md`. The serenedb-setup skill covers logins.

| Stack | Page |
|---|---|
| Python: psycopg 3, psycopg2 | `integrations/drivers/python.md`, down to its differences from PostgreSQL |
| Python: SQLAlchemy | `integrations/drivers/python.md`, its SQLAlchemy section |
| Java: JDBC | `integrations/drivers/java.md`, down to its differences from PostgreSQL |
| Node.js: node-postgres | `integrations/drivers/javascript.md` |
| Go: pgx, lib/pq | `integrations/drivers/go.md`, down to its differences from PostgreSQL |
| C++ | `integrations/drivers/cpp.md` |
| C# | `integrations/drivers/csharp.md` |
| Rust | `integrations/drivers/rust.md` |
| PHP | `integrations/drivers/php.md` |
| Ruby | `integrations/drivers/ruby.md` |
| R | `integrations/drivers/r.md` |
| LangChain | `integrations/langchain/index.md`, section 5 below |
| Elasticsearch client libraries | `integrations/elasticsearch-api.md#using-a-client-library`, and the Elasticsearch reference of the serenedb-search skill |
| Grafana | `integrations/grafana.md` |
| SQL IDEs | `integrations/sql-clients/dbeaver.md`, `integrations/sql-clients/datagrip.md` |

## 2. What the drivers rely on that SereneDB lacks

These fail loudly. Design around them. `reference/postgresql-compatibility/sql.md`
lists the missing statements.

- **No `SAVEPOINT`, and no setting adds it.** Nested transaction blocks fail.
  Keep one transaction per unit of work.
  `reference/sql/statements/transactions.md#rolling-back-a-transaction`
  - psycopg and asyncpg: a `transaction()` block inside another
  - SQLAlchemy: `session.begin_nested()`
  - JDBC: `setSavepoint()`
  - pgx: `tx.Begin` inside a transaction
- **No `DECLARE ... CURSOR`.** Named cursors fail: `cursor(name=...)` in
  psycopg and psycopg2, `stream_results` in SQLAlchemy. Read large results
  with keyset pages, or with the driver's own streaming:
  - psycopg 3: `cursor.stream()`
  - asyncpg: `conn.cursor()` inside a transaction
  - JDBC: `setFetchSize` inside a transaction
- **No `LISTEN` or `NOTIFY`.** Poll a table instead.
- **No `SELECT ... FOR UPDATE` and no identity columns.** Use `SERIAL` columns
  or sequences for keys.
- **`jsonb` columns are stored as `JSON`.** The `jsonb_*` functions and
  operators such as `@>` do not exist.
  `reference/postgresql-compatibility/sql.md#json`
- **One failed statement aborts the transaction**, and a later COMMIT rolls
  it back. Retry the whole unit.

## 3. Traps that look like driver bugs

Each has a workaround. references/drivers.md has the per-driver matrix and the
exact messages.

- **Give every parameter a type.** In psycopg 3, a VALUES column that mixes a
  NULL parameter with a number fails with `unexpected field count in "D" message`
  or comes back as text. Cast each parameter (`%s::int`).
- **Vectors.** psycopg sends a list of floats as `DOUBLE[]`, and a kNN against
  it skips the vector index and scans every row. Cast to the column type:
  `%s::FLOAT[768]`. `integrations/drivers/python.md`
- **Nested values.** A STRUCT arrives as a PostgreSQL record: strings in a
  tuple in psycopg, typed values in a record in asyncpg, one string in
  node-postgres. Select `to_json(col)` when the app wants a dict. Lists arrive
  as native arrays.
- **Nanosecond timestamps.** A `TIMESTAMP_NS` value with nanosecond digits
  makes psycopg and psycopg2 raise `microsecond must be in 0..999999`. Binary
  format drops the last three digits, and node-postgres keeps milliseconds.
  Select `epoch_ns(col)`, or cast to `TIMESTAMP` for microseconds.
  `data/opentelemetry.md#timestamps`
- **One paged read per connection.** Any other statement on the connection
  closes an open asyncpg cursor or `setFetchSize` result, and its next fetch
  fails with SQLSTATE `22023`. Read it to the end first, or use a second
  connection. See the connection parameters in `integrations/index.md`.

## 4. ORMs

- **SQLAlchemy.** Use the `postgresql+psycopg2` dialect. The `psycopg` (3)
  dialect needs `use_native_hstore=False` to connect at all. Batched inserts
  with a NULL column and `inspect().get_columns()` fail on it.
  - These work with psycopg2: models and relationships, `RETURNING` primary
    keys, batched inserts.
  - So do `on_conflict_do_update`, `create_all()` and reflection.
  - `JSONB` columns work, and `.contains()` on them fails.
  - For tests that roll back, begin one transaction on a connection and join
    it with `Session(bind=conn, join_transaction_mode="rollback_only")`. A
    `commit()` in the tested code then keeps nothing. `create_savepoint`
    fails, and `control_fully` commits for real.
- **Other ORMs** were not checked. Before adopting one, run section 6 through
  it and check its savepoint and cursor use against section 2.

## 5. Search and RAG from code

- Build the index and the query in SQL first with the serenedb-search skill,
  then parameterize the user input: `WHERE body @@ plainto_tsquery(%s)` takes
  any text. `websearch_to_tsquery(%s)` adds quotes, OR and minus, but finds
  nothing for a text with a lone `&`. The serenedb-search skill has the rule.
- A transaction finds the rows it wrote by search at once, so tests that roll
  back can search their own rows. Other sessions find them after the commit,
  with no refresh step. A `REPEATABLE READ` transaction, the default, doesn't
  see what others commit after its first statement.
  `search/visibility-and-maintenance.md#visibility`
- **RAG without a framework** can run in SQL from the split to the answer: the
  serenedb-ai skill.
- `langchain-serenedb` wraps the same features as a LangChain vector store.
  Use the release that matches the server's: an older server raises
  `UnsupportedServerVersionError`. See the version check in
  `integrations/langchain/engine.md` and the errata of the serenedb-docs skill.

| LangChain task | Page |
|---|---|
| connect, create the table | `integrations/langchain/engine.md` |
| add and search documents | `integrations/langchain/vector-store.md` |
| combine keywords and vectors | `integrations/langchain/hybrid-search.md` |
| filter by metadata | `integrations/langchain/filtering.md` |
| build and tune the index | `integrations/langchain/indexes.md` |
| async code | `integrations/langchain/async.md` |
| an error or a slow search | `integrations/langchain/faq.md` |

## 6. Verify in the app's own driver

Before handing code over, run a smoke test through the same driver and
settings the app uses:
1. connect and `SELECT version()`;
2. one parameterized insert per parameter type the app sends: NULLs first,
   then decimals and vectors;
3. one read of every nested type the app reads;
4. each search query, and its `EXPLAIN` through psql for the plan markers of
   the serenedb-search skill;
5. the transaction shape the app uses, with a forced error, to see the
   rollback.

## References

- references/drivers.md: checked behaviour per driver and ORM, with messages and workarounds
