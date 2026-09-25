---
name: serenedb-apps
description: >-
  Writes and debugs application code against SereneDB: PostgreSQL drivers
  (psycopg, asyncpg, node-postgres, JDBC and others), ORMs such as
  SQLAlchemy, bulk loads through COPY from code, query parameters for
  decimals and vectors, search from code and the langchain-serenedb vector
  store for RAG. Use it when connecting an application or framework to
  SereneDB, when a driver or ORM call fails on savepoints, cursors or
  parameters or when building search or RAG features in code. Not for ad hoc
  SQL (serenedb-query) or SQL semantics (serenedb-sql).
license: Apache-2.0
compatibility: Checked against the serened build the skills target with psycopg 3.3, psycopg2 2.9, asyncpg 0.31, node-postgres 8, pgjdbc 42.7 and SQLAlchemy 2.1; needs a reachable serened server to verify.
---

# Application code on SereneDB

Applications reach SereneDB through the PostgreSQL wire protocol, so the usual
drivers connect unchanged. What breaks is the PostgreSQL feature surface that
drivers and ORMs lean on without saying so: savepoints, server-side cursors,
catalog queries and parameter types. Look pages up with the serenedb-docs
skill; this one says what to check in code.

## 1. Connect

- Port `7890`, user `postgres`, database `postgres`. Pass all three: drivers
  default to port 5432, the operating-system user and a database named after
  it. `clients/index.md` lists the checked drivers and versions.
- A remote or containerised server needs a role password; the serenedb-setup
  skill covers logins.

| Stack | Page |
|---|---|
| Python, psycopg 3 or psycopg2 | `clients/python.md`, down to its differences from PostgreSQL |
| Java, JDBC | `clients/java.md`, down to its differences from PostgreSQL |
| Node.js, node-postgres | `clients/javascript.md` |
| C++, C#, Rust, R | `clients/cpp.md`, `clients/csharp.md`, `clients/rust.md`, `clients/r.md` |
| LangChain | `clients/langchain-serenedb/index.md`, section 5 below |
| Elasticsearch client libraries | `clients/elasticsearch-api.md`, and the Elasticsearch reference of the serenedb-search skill |
| Grafana and SQL IDEs | `clients/grafana.md`, `clients/dbeaver.md`, `clients/datagrip.md` |

## 2. What the drivers rely on that SereneDB lacks

These fail loudly, so design around them rather than catching the error.

- **No `SAVEPOINT`.** Nested transaction blocks fail: a psycopg
  `conn.transaction()` inside another, asyncpg nested `transaction()`,
  SQLAlchemy `session.begin_nested()`, JDBC `setSavepoint()`. Keep one
  transaction per unit of work. `sql/statements/transactions.md`
- **No `DECLARE ... CURSOR`.** Named cursors fail: psycopg and psycopg2
  `cursor(name=...)`, SQLAlchemy `stream_results`. Use psycopg 3
  `cursor.stream()`, asyncpg `conn.cursor()` inside a transaction, JDBC
  `setFetchSize` or keyset pages. `compatibility/core-sql-compatibility.md`
- **No `LISTEN`, `NOTIFY`, `SELECT ... FOR UPDATE`, identity columns or
  `jsonb`.** Use sequences for keys and `JSON` for documents.
- **One failed statement aborts the transaction**, and a later COMMIT rolls
  it back. Retry the whole unit.

## 3. Traps that look like driver bugs

Checked on the targeted build; each has a workaround. references/drivers.md
has the per-driver matrix and the exact messages.

- **Decimal parameters fail.** A `Decimal` or `BigDecimal` sent with the
  `numeric` type answers `TransactionContext::ActiveTransaction called without active transaction`
  or `cache lookup failed for type 1700`. Send the value as text: in psycopg 3
  register a dumper that returns `str(value)`, in JDBC use
  `setString(i, value.toPlainString())`. psycopg2, asyncpg and node-postgres
  work unchanged.
- **Give every parameter a type.** In psycopg 3, a parameter the server cannot
  type (a bare `%s` holding NULL in a select list or VALUES row) makes it
  misread the binary parameters after it:
  `Could not convert string '\0' to INT32`. Cast it (`%s::text`) or use it
  where a column fixes its type.
- **Vectors.** Drivers send a list of floats as `DOUBLE[]`. Cast to the column
  type: `%s::FLOAT[768]`. asyncpg cannot send a fixed-size array, so write
  `$1::FLOAT[]::FLOAT[768]`.
- **Nested values.** A STRUCT arrives as a PostgreSQL record: a tuple of
  strings in psycopg, a string in node-postgres. Select `to_json(col)` when
  the app wants a dict. Lists arrive as native arrays.
- **Nanosecond timestamps** lose their last digits in binary format.
  `data_import_and_export/opentelemetry.md#timestamps`

## 4. ORMs

- **SQLAlchemy.** Use the `postgresql+psycopg2` dialect. The `psycopg` (3)
  dialect needs `use_native_hstore=False` to connect at all and then hits the
  decimal and untyped parameter traps.
  - `metadata.create_all()` needs `checkfirst=False`: its table lookup fails
    with `More than one row returned by a subquery`. Reflection
    (`inspect()`, `autoload_with`) fails too, on the same lookup or on the
    missing `json_build_object`, so Alembic autogenerate cannot work: write
    migrations by hand.
  - Plain models, relationships, `RETURNING` primary keys, batched inserts and
    `on_conflict_do_update` work.
- **Other ORMs** were not checked. Before adopting one, run section 6 through
  it and check its savepoint and cursor use against section 2.

## 5. Search and RAG from code

- Build the index and the query in SQL first with the serenedb-search skill,
  then parameterize the user input: `WHERE body @@ plainto_tsquery(%s)` or
  `websearch_to_tsquery(%s)` for search boxes.
- Rows written by the app are searchable after the next refresh. Tests and
  read-after-write paths call `VACUUM (REFRESH_TABLE) <table>`.
  `sql/indexes/inverted/maintenance.md#visibility-and-the-refresh-model`
- `langchain-serenedb` wraps the same features as a LangChain vector store:
  `clients/langchain-serenedb/engine.md`,
  `clients/langchain-serenedb/vector-store.md`,
  `clients/langchain-serenedb/hybrid-search.md`,
  `clients/langchain-serenedb/filtering.md`,
  `clients/langchain-serenedb/faq.md`. Releases up to 26.9.3 break against
  current servers; see the errata of the serenedb-docs skill.

## 6. Verify in the app's own driver

Before handing code over, run a smoke test through the same driver and
settings the app uses:
1. connect and `SELECT version()`;
2. one parameterized insert per parameter type the app sends, NULLs first,
   decimals and vectors included;
3. one read of every nested type the app reads;
4. each search query, and its `EXPLAIN` through psql for the plan markers of
   the serenedb-search skill;
5. the transaction shape the app uses, with a forced error, to see the
   rollback.

## References

- references/drivers.md: checked behaviour per driver and ORM, with messages and workarounds
