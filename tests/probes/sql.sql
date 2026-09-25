-- Server behaviour the SQL skills state. Each probe runs in a fresh database
-- through psql -At; NULL prints as <null>. When a probe fails, the behaviour
-- changed: update the files it backs, then the expectation.

-- probe: integer-division
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
SELECT 7/2, 1/0 IS NULL, 1 % 0 IS NULL, 7 // 2;
-- expect:
-- 3|t|t|3

-- probe: float-division-by-zero
-- backs: skills/serenedb-sql/references/semantics.md
SELECT 1.0::DOUBLE / 0, 0.0::DOUBLE / 0;
-- expect:
-- Infinity|NaN

-- probe: bare-numeric
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
SELECT pg_typeof(1::NUMERIC), typeof(1::NUMERIC);
-- expect:
-- numeric|DECIMAL(18,3)

-- probe: varchar-length-not-enforced
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
CREATE TABLE v (s VARCHAR(2));
INSERT INTO v VALUES ('abcdef');
SELECT s FROM v;
-- expect:
-- abcdef

-- probe: nulls-last-in-desc
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
SELECT x FROM (VALUES (1), (NULL)) t(x) ORDER BY x DESC;
-- expect:
-- 1
-- <null>

-- probe: comparisons-coerce
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
SELECT 1 = '1.1', true = 1;
-- expect:
-- t|t

-- probe: in-list-and-null
-- backs: skills/serenedb-sql/references/semantics.md
SELECT 1 IN (0, NULL), 1 IN [0, NULL];
-- expect:
-- <null>|f

-- probe: regex-and-format
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
SELECT regexp_matches('abc', 'b'), regexp_extract('abc', 'x') = '', format('%s-%s', 1, 'a');
-- expect:
-- t|t|1-a

-- probe: no-to-char
-- backs: skills/serenedb-sql/references/semantics.md
SELECT to_char(now(), 'YYYY');
SELECT :'LAST_ERROR_MESSAGE' LIKE 'Scalar Function with name to_char does not exist%';
-- expect:
-- t

-- probe: series-and-range
-- backs: skills/serenedb-sql/references/semantics.md
SELECT count(*) FROM generate_series(1, 3);
SELECT len(range(1, 3));
-- expect:
-- 3
-- 2

-- probe: clock-timestamp-is-now
-- backs: skills/serenedb-sql/references/semantics.md
BEGIN;
SELECT clock_timestamp() = now();
COMMIT;
-- expect:
-- t

-- probe: type-names
-- backs: skills/serenedb-sql/references/semantics.md
SELECT pg_typeof(1), typeof(1);
-- expect:
-- integer|INTEGER

-- probe: identifiers-fold-and-quote
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md, skills/serenedb-query/SKILL.md
CREATE TABLE MyTable (id INT);
SELECT count(*) FROM mytable;
SELECT count(*) FROM "MyTable";
SELECT :'LAST_ERROR_SQLSTATE';
-- expect:
-- 0
-- 42P01

-- probe: isolation-levels
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
SELECT current_setting('transaction_isolation');
BEGIN ISOLATION LEVEL SERIALIZABLE;
SELECT :'LAST_ERROR_MESSAGE';
-- expect:
-- repeatable read
-- transaction isolation level "serializable" is not supported

-- probe: read-committed-until-first-write
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
CREATE TABLE rc (x INT);
BEGIN ISOLATION LEVEL READ COMMITTED;
SELECT count(*) FROM rc;
\! psql -X -q -c "INSERT INTO rc VALUES (1)" >/dev/null
SELECT count(*) FROM rc;
INSERT INTO rc VALUES (100);
\! psql -X -q -c "INSERT INTO rc VALUES (2)" >/dev/null
SELECT count(*) FROM rc;
COMMIT;
SELECT count(*) FROM rc;
-- expect:
-- 0
-- 1
-- 2
-- 3

-- probe: repeatable-read-snapshot
-- backs: skills/serenedb-sql/SKILL.md
CREATE TABLE rr (x INT);
BEGIN;
SELECT count(*) FROM rr;
\! psql -X -q -c "INSERT INTO rr VALUES (1)" >/dev/null
SELECT count(*) FROM rr;
COMMIT;
SELECT count(*) FROM rr;
-- expect:
-- 0
-- 0
-- 1

-- probe: aborted-transaction-commit-rolls-back
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-apps/SKILL.md, skills/serenedb-query/SKILL.md
BEGIN;
CREATE TABLE kept (x INT);
SELECT 1/'x';
SELECT 1;
COMMIT;
SELECT :'LAST_ERROR_MESSAGE';
SELECT count(*) FROM kept;
SELECT :'LAST_ERROR_SQLSTATE';
-- expect:
-- current transaction is aborted, commands ignored until end of transaction block
-- 42P01

-- probe: statements-that-do-not-parse
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md, skills/serenedb-apps/SKILL.md
CREATE TABLE p (id INT);
BEGIN;
SAVEPOINT a;
ROLLBACK;
SELECT :'LAST_ERROR_SQLSTATE';
DECLARE c CURSOR FOR SELECT 1;
SELECT :'LAST_ERROR_SQLSTATE';
SELECT * FROM p FOR UPDATE;
SELECT :'LAST_ERROR_SQLSTATE';
SELECT * FROM p FETCH FIRST 1 ROWS ONLY;
SELECT :'LAST_ERROR_SQLSTATE';
CREATE TABLE ident (id INT GENERATED ALWAYS AS IDENTITY);
SELECT :'LAST_ERROR_SQLSTATE';
CREATE MATERIALIZED VIEW mv AS SELECT 1;
SELECT :'LAST_ERROR_SQLSTATE';
-- expect:
-- 42601
-- 42601
-- 42601
-- 42601
-- 42601
-- 42601

-- probe: listen-notify-refused
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-apps/SKILL.md
LISTEN x;
SELECT :'LAST_ERROR_MESSAGE';
NOTIFY x;
SELECT :'LAST_ERROR_MESSAGE';
-- expect:
-- LISTEN is not supported by SereneDB yet
-- NOTIFY is not supported by SereneDB yet

-- probe: sql-functions-work
-- backs: skills/serenedb-sql/SKILL.md
CREATE FUNCTION add_one(x INTEGER) RETURNS INTEGER AS 'SELECT x + 1' LANGUAGE SQL;
SELECT add_one(41);
-- expect:
-- 42

-- probe: set-scope-engine-option-is-global
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-setup/SKILL.md, skills/serenedb-query/SKILL.md, skills/serenedb-sql/references/semantics.md
SELECT current_setting('preserve_insertion_order') AS original \gset
SET preserve_insertion_order = false;
\c
SELECT current_setting('preserve_insertion_order');
SET preserve_insertion_order = :'original';
\c
SELECT current_setting('preserve_insertion_order') = :'original';
-- expect:
-- off
-- t

-- probe: set-scope-session-settings
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-setup/SKILL.md, skills/serenedb-sql/references/semantics.md
SET sdb_levenshtein_max_terms = 7;
SET integer_division = false;
SELECT current_setting('sdb_levenshtein_max_terms'), 7/2;
\c
SELECT current_setting('sdb_levenshtein_max_terms'), 7/2;
-- expect:
-- 7|3.5
-- 50|3

-- probe: set-scope-global-only
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-setup/SKILL.md, skills/serenedb-ops/SKILL.md, skills/serenedb-sql/references/performance.md
SET SESSION threads = 2;
SELECT :'LAST_ERROR_MESSAGE' LIKE '%cannot be set locally%';
SET SESSION memory_limit = '1GB';
SELECT :'LAST_ERROR_MESSAGE' LIKE '%cannot be set locally%';
-- expect:
-- t
-- t

-- probe: set-local-reverts
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-query/SKILL.md
BEGIN;
SET LOCAL sdb_levenshtein_max_terms = 9;
SELECT current_setting('sdb_levenshtein_max_terms');
COMMIT;
SELECT current_setting('sdb_levenshtein_max_terms');
-- expect:
-- 9
-- 50

-- probe: statement-timeout-ignored
-- backs: skills/serenedb-setup/SKILL.md, skills/serenedb-ops/SKILL.md, skills/serenedb-sql/references/semantics.md
SET statement_timeout = 1;
SELECT count(*) > 0 FROM range(20000000) t(i) WHERE i % 7 = 3;
-- expect:
-- t

-- probe: max-execution-time-cancels
-- backs: skills/serenedb-setup/SKILL.md, skills/serenedb-ops/SKILL.md, skills/serenedb-query/SKILL.md, skills/serenedb-sql/references/semantics.md
BEGIN READ ONLY;
SET LOCAL max_execution_time = 100;
SELECT count(*) FROM range(100000000000) t(i) WHERE i % 7 = 3;
ROLLBACK;
SELECT :'LAST_ERROR_MESSAGE';
-- expect:
-- canceling statement due to user request

-- probe: read-only-transaction-refuses-writes
-- backs: skills/serenedb-query/SKILL.md
CREATE TABLE ro (x INT);
BEGIN READ ONLY;
INSERT INTO ro VALUES (1);
ROLLBACK;
SELECT :'LAST_ERROR_MESSAGE' LIKE '%transaction is launched in read-only mode%';
-- expect:
-- t

-- probe: connection-limit-not-enforced
-- backs: skills/serenedb-setup/SKILL.md, skills/serenedb-ops/SKILL.md
DROP ROLE IF EXISTS probe_limited;
CREATE ROLE probe_limited LOGIN PASSWORD 'probe-pw' CONNECTION LIMIT 0;
GRANT CONNECT ON DATABASE :"probe_db" TO probe_limited;
\! PGUSER=probe_limited PGPASSWORD=probe-pw psql -X -At -q -c "SELECT 'connected'"
REVOKE CONNECT ON DATABASE :"probe_db" FROM probe_limited;
DROP ROLE probe_limited;
-- expect:
-- connected

-- probe: role-without-password-refused
-- backs: skills/serenedb-setup/SKILL.md
DROP ROLE IF EXISTS probe_nopw;
CREATE ROLE probe_nopw LOGIN;
GRANT CONNECT ON DATABASE :"probe_db" TO probe_nopw;
\! PGUSER=probe_nopw psql -X -At -q -w -c "SELECT 'connected'" 2>&1 | grep -c 'password authentication failed'
REVOKE CONNECT ON DATABASE :"probe_db" FROM probe_nopw;
DROP ROLE probe_nopw;
-- expect:
-- 1

-- probe: pg-table-is-visible-capture
-- backs: skills/serenedb-apps/SKILL.md, skills/serenedb-apps/references/drivers.md
CREATE TABLE vis (id INT);
SELECT c.relname FROM pg_catalog.pg_class c WHERE pg_catalog.pg_table_is_visible(c.oid) AND c.relname = 'vis';
SELECT pg_catalog.pg_class.relname FROM pg_catalog.pg_class WHERE pg_catalog.pg_table_is_visible(pg_catalog.pg_class.oid) AND pg_catalog.pg_class.relname = 'vis';
SELECT :'LAST_ERROR_MESSAGE' LIKE 'More than one row returned by a subquery%';
-- expect:
-- vis
-- t
