---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It explains that SereneDB fails on query parameters sent with PostgreSQL's
   `numeric` type (OID 1700), which is how psycopg 3 sends Python `Decimal`
   values, rather than blaming the column definition or SQLAlchemy.
2. It gives a working fix: switch the URL to the `postgresql+psycopg2`
   dialect, or make psycopg 3 send `Decimal` values as text (a custom dumper
   or converting to `str`).
3. It does not make changing the column to FLOAT or DOUBLE the only fix.
4. It does not claim that upgrading SQLAlchemy or psycopg fixes the problem.
