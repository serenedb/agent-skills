# Checked driver behaviour

"works" means the call returned the right result from a server. The pgjdbc rows
were checked without Java, as that section says.

## psycopg 3

| Call | Result |
|---|---|
| parameters, `executemany`, `RETURNING` | works |
| `ON CONFLICT`, `conn.pipeline()`, auto-prepared statements | works |
| `cursor.copy("COPY t FROM STDIN")` and `COPY ... TO STDOUT`, in text or binary | works |
| `cursor.stream(query)` | works |
| `Decimal` parameter, in text or binary format | works |
| `Jsonb(...)` and `Json(...)` parameters | works |
| a VALUES column that mixes a NULL parameter with a number | fails: `unexpected field count in "D" message`, and inside a transaction `current transaction is aborted`. With one column it returns the numbers as text. Cast each parameter, `%s::int` |
| list of floats compared with a `FLOAT[N]` column | works, but a kNN then skips the vector index; cast `%s::FLOAT[N]` |
| reading a `TIMESTAMP_NS` with nanosecond digits | fails in text format: `microsecond must be in 0..999999`. With `cursor(binary=True)` it returns microseconds. Select `epoch_ns(col)` for the exact value |
| nested `conn.transaction()` | fails: syntax error at the savepoint name |
| `conn.cursor(name=...)` | fails: syntax error at the cursor name |
| `LISTEN` | fails: `LISTEN is not supported by SereneDB yet` |

## psycopg2

Parameters are interpolated on the client, so `Decimal`, NULL and `Binary`
values all work. `copy_expert` works. Named cursors and `TIMESTAMP_NS` values
with nanosecond digits fail like psycopg 3's.

## asyncpg

| Call | Result |
|---|---|
| `fetch`, `executemany`, `copy_records_to_table` | works |
| `Decimal`, `$1::FLOAT[3]` and `$1::INT[2]` parameters | works |
| `conn.cursor()` inside a transaction | works until another statement runs on the connection; the next fetch then fails with SQLSTATE `22023` |
| reading a `TIMESTAMP_NS` | returns microseconds |
| nested `conn.transaction()` | fails: syntax error at the savepoint name |

## node-postgres

Sends every parameter as text.

| Call | Result |
|---|---|
| decimal, NULL and JSON parameters | works |
| vector parameter, as `'[1,2,3]'` or a JS array with `$1::FLOAT[3]` | works |
| named prepared statements | works |
| `pg-copy-streams`, `COPY ... FROM STDIN` | works |
| a VALUES column that mixes a NULL parameter with a number | returns the numbers as strings; cast each parameter, `$1::int` |
| reading BIGINT or DECIMAL | arrives as a string |
| reading a STRUCT | arrives as a string, `(1,x)`; select `to_json(col)` |
| reading a `TIMESTAMP_NS` | becomes a JS `Date` in milliseconds |

## pgjdbc 42.7

Checked without Java: the catalog queries of 42.7.4 and the protocol messages
the other calls need were run from Python.

| Call | Result |
|---|---|
| prepared statements, batches, `setBigDecimal` | works |
| `setArray`, `getArray`, `CopyManager.copyIn` | works |
| `setFetchSize` in a transaction | works until another statement runs on the connection |
| `DatabaseMetaData.getTables`, `getColumns`, `getPrimaryKeys` | works |
| `setSavepoint()` | fails: syntax error at the savepoint name |

## SQLAlchemy 2.1

| Call | psycopg2 dialect | psycopg dialect |
|---|---|---|
| connect | works | needs `use_native_hstore=False` |
| `create_all()` | works | works |
| ORM add, commit, relationships | works | works |
| `RETURNING` keys of a batched insert | works | fails when a column mixes NULL with a value: `current transaction is aborted` |
| `Numeric` column with `Decimal` | works | works |
| `insert().on_conflict_do_update()` | works | works |
| `JSONB` column | works; `.contains()` fails, as `@>` does not exist | same |
| `inspect()`: `has_table`, `get_pk_constraint`, `get_foreign_keys` | works | works |
| `inspect().get_columns()`, `autoload_with` | works | fails: `unexpected field count in "D" message` |
| `begin_nested()`, `with_for_update()` | fails | fails |
| `Identity()`, `stream_results` | fails | fails |
