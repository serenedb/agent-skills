# Checked driver behaviour

Each row was run against the serened build the skills target. "works" means
the call returned the right result.

## psycopg 3

| Call | Result |
|---|---|
| parameters, `executemany`, `RETURNING`, `ON CONFLICT`, `conn.pipeline()`, auto-prepared statements | works |
| `cursor.copy("COPY t FROM STDIN")` in text or binary, `COPY ... TO STDOUT` | works |
| `cursor.stream(query)` | works |
| `Decimal` parameter | fails: `TransactionContext::ActiveTransaction called without active transaction` (autocommit) or `cache lookup failed for type 1700` |
| bare `%s` holding NULL before a binary parameter | fails: `Could not convert string '\0' to INT32`; in a transaction the error surfaces as `current transaction is aborted` |
| `Jsonb(...)` parameter | fails; wrap documents in `Json(...)` |
| list of floats compared with a `FLOAT[N]` column | fails: `No function matches ... '<->(FLOAT[3], DOUBLE[])'`; cast `%s::FLOAT[N]` |
| nested `conn.transaction()` | fails: `SAVEPOINT` syntax error, reported as `OutOfOrderTransactionNesting` |
| `conn.cursor(name=...)` | fails: syntax error at the cursor name |
| `LISTEN` | fails: `LISTEN is not supported by SereneDB yet` |

Decimal workaround:

```python
from decimal import Decimal
from psycopg.adapt import Dumper

class DecimalAsText(Dumper):
    def dump(self, obj):
        return str(obj).encode()

conn.adapters.register_dumper(Decimal, DecimalAsText)
```

## psycopg2

Parameters are interpolated on the client, so `Decimal`, NULLs and binary
formats all work. Named cursors fail like psycopg 3's.

## asyncpg

| Call | Result |
|---|---|
| `fetch`, `executemany`, `copy_records_to_table`, `Decimal` parameters | works |
| `conn.cursor()` inside a transaction | works |
| `$1::FLOAT[3]` or `$1::INT[2]` parameter | fails: `incorrect binary data format in bind parameter 1`; write `$1::FLOAT[]::FLOAT[3]` |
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
| `setBigDecimal` | fails like psycopg 3's `Decimal`; use `setString(i, v.toPlainString())` or `setObject(i, v, Types.OTHER)` |
| `setSavepoint()` | fails: `SAVEPOINT` syntax error |
| `DatabaseMetaData.getPrimaryKeys` | fails: `Unsupported catalog type when binding function` |
| pgjdbc 42.5 batches | fail: `Can't change resolved type for param`; use 42.7 |

## SQLAlchemy 2.1

| Call | psycopg2 dialect | psycopg dialect |
|---|---|---|
| connect | works | needs `use_native_hstore=False` |
| `create_all()` | needs `checkfirst=False` | needs `checkfirst=False` |
| ORM add, commit, relationships, `RETURNING` keys | works | single rows work; batched inserts with a NULL column fail |
| `Numeric` column with `Decimal` | works | fails |
| `insert().on_conflict_do_update()` | works | works |
| `inspect()`, reflection, Alembic autogenerate | fails: `has_table` with `More than one row returned by a subquery used as an expression`, `get_columns` with `Scalar Function with name json_build_object does not exist!` | same |
| `begin_nested()`, `with_for_update()`, `Identity()`, `JSONB`, `stream_results` | fail | fail |
