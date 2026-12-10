# Checked driver behaviour

Each row was run against the serened build the skills target. "works" means
the call returned the right result.

## psycopg 3

| Call | Result |
|---|---|
| parameters, `executemany`, `RETURNING`, `ON CONFLICT`, `conn.pipeline()`, auto-prepared statements | works |
| `cursor.copy("COPY t FROM STDIN")` in text or binary, `COPY ... TO STDOUT` | works |
| `cursor.stream(query)` | works |
| `Decimal` parameter, in text or binary format | works |
| a VALUES column that mixes a NULL parameter with a number | fails: `unexpected field count in "D" message`, or with one column returns the numbers as text; cast each parameter, `%s::int` |
| `Jsonb(...)` and `Json(...)` parameters | works |
| list of floats compared with a `FLOAT[N]` column | works, but a kNN then skips the vector index; cast `%s::FLOAT[N]` |
| nested `conn.transaction()` | fails: `SAVEPOINT` syntax error |
| `conn.cursor(name=...)` | fails: syntax error at the cursor name |
| `LISTEN` | fails: `LISTEN is not supported by SereneDB yet` |

## psycopg2

Parameters are interpolated on the client, so `Decimal`, NULLs and binary
formats all work. Named cursors fail like psycopg 3's.

## asyncpg

| Call | Result |
|---|---|
| `fetch`, `executemany`, `copy_records_to_table`, `Decimal` parameters | works |
| `conn.cursor()` inside a transaction | works |
| `$1::FLOAT[3]` or `$1::INT[2]` parameter | works |
| nested `conn.transaction()` | fails: `SAVEPOINT` syntax error |

## node-postgres

Sends every parameter as text, so decimals, NULLs and vectors (as
`'[1,2,3]'` or a JS array with `$1::FLOAT[3]`) work. `pg-copy-streams`
`COPY ... FROM STDIN` works. BIGINT arrives as a string.

## pgjdbc 42.7

| Call | Result |
|---|---|
| prepared statements, batches, `setArray`, `getArray`, `CopyManager.copyIn`, `setFetchSize` in a transaction | works |
| `DatabaseMetaData.getTables`, `getColumns` | works |
| `setSavepoint()` | fails: `SAVEPOINT` syntax error |
| pgjdbc 42.5 batches | fail: `Can't change resolved type for param`; use 42.7 |

## SQLAlchemy 2.1

| Call | psycopg2 dialect | psycopg dialect |
|---|---|---|
| connect | works | needs `use_native_hstore=False` |
| `create_all()` | works | works |
| ORM add, commit, relationships, `RETURNING` keys | works | single rows work; batched inserts with a NULL column fail: `unexpected field count in "D" message` |
| `Numeric` column with `Decimal` | works | works |
| `insert().on_conflict_do_update()` | works | works |
| `inspect()`: `has_table`, `get_columns`, `get_pk_constraint` | works | `get_columns` fails: `unexpected field count in "D" message` |
| `begin_nested()`, `with_for_update()`, `Identity()`, `stream_results` | fail | fail |
