-- Server behaviour the SQL skills state. Each probe runs in a fresh database
-- through psql -At; NULL prints as <null>. When a probe fails, the behaviour
-- changed: update the files it backs, then the expectation.

-- probe: integer-division
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
SELECT 7/2, 7 // 2;
SELECT 1 % 0;
\echo :SQLSTATE
SELECT 1.0::DOUBLE / 0;
\echo :SQLSTATE
SELECT TRY(1/0) IS NULL;
-- expect:
-- 3|3
-- 22012
-- 22012
-- t

-- probe: float-overflow
-- backs: skills/serenedb-sql/references/semantics.md
SELECT 1e308::DOUBLE * 10;
-- expect:
-- Infinity

-- probe: bare-numeric
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md, skills/serenedb-review/SKILL.md
SELECT pg_typeof(1::NUMERIC), typeof(1::NUMERIC);
SELECT '9.123456789012'::NUMERIC;
-- expect:
-- numeric|DECIMAL(38,10)
-- 9.1234567890

-- probe: decimal-division
-- backs: skills/serenedb-sql/references/semantics.md
SELECT pg_typeof(7::DECIMAL(10,2) / 2);
-- expect:
-- double precision

-- probe: varchar-length-not-enforced
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md, skills/serenedb-review/SKILL.md
CREATE TABLE v (s VARCHAR(2), checked VARCHAR(2) CHECK (length(checked) <= 2));
INSERT INTO v (s) VALUES ('abcdef');
INSERT INTO v (checked) VALUES ('abcdef');
SELECT s FROM v;
-- expect:
-- abcdef

-- probe: char-not-padded
-- backs: skills/serenedb-sql/references/semantics.md
CREATE TABLE ch (c CHAR(5));
INSERT INTO ch VALUES ('ab');
SELECT octet_length(c) FROM ch;
-- expect:
-- 2

-- probe: nulls-last-in-desc
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
SELECT x FROM (VALUES (1), (NULL)) t(x) ORDER BY x DESC;
-- expect:
-- 1
-- <null>

-- probe: null-order-setting
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
SET SESSION default_null_order = 'nulls_last_on_asc_first_on_desc';
SELECT x FROM (VALUES (1), (NULL)) t(x) ORDER BY x DESC;
SELECT x FROM (VALUES (1), (NULL)) t(x) ORDER BY x;
-- expect:
-- <null>
-- 1
-- 1
-- <null>

-- probe: comparisons-coerce
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
SELECT 1 = '1.1', true = 1;
-- expect:
-- t|t

-- probe: in-list-and-null
-- backs: skills/serenedb-sql/references/semantics.md
SELECT 1 IN (0, NULL), 1 IN [0, NULL], 'b' IN 'abc';
-- expect:
-- <null>|f|t

-- probe: regex-and-format
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
SELECT regexp_matches('abc', 'b'), regexp_extract('abc', 'x') = '', format('%s %I %L', 1, 'A b', 'c'), printf('%03d', 7);
SELECT regexp_match('abc', '(b)(c)');
SELECT regexp_matches('abab', 'a', 'g');
\echo :SQLSTATE
SELECT 'abc' ~ 'b', 'abc' SIMILAR TO 'b', 'abc' SIMILAR TO '%b%';
-- expect:
-- t|t|1 "A b" 'c'|007
-- {b,c}
-- 22023
-- t|f|t

-- probe: date-formatting
-- backs: skills/serenedb-sql/references/semantics.md
SELECT to_char(DATE '2026-03-04', 'YYYY-MM'), to_date('2026-03-04', 'YYYY-MM-DD'), to_number('12.5', '99D9');
SELECT strftime(DATE '2026-03-04', '%Y-%m');
-- expect:
-- 2026-03|2026-03-04|12.5
-- 2026-03

-- probe: series-and-range
-- backs: skills/serenedb-sql/references/semantics.md
SELECT generate_series(1, 3);
SELECT range(1, 3);
-- expect:
-- 1
-- 2
-- 3
-- {1,2}

-- probe: arrays
-- backs: skills/serenedb-sql/references/semantics.md
SELECT cardinality(ARRAY[[1,2],[3,4]]), ([10,20])[1], '[10,20]'::json -> 1;
-- expect:
-- 2|10|20

-- probe: json-operators
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
SELECT '{"a":[10,20]}'::json -> 'a' ->> 1, '{"a":[10,20]}'::jsonb -> '$.a[1]';
SELECT '{"a":[10,20]}'::text -> '$.a[1]';
SELECT json_value('{"a":[10,20]}'::json, '$.a[1]');
-- expect:
-- 20|<null>
-- 20
-- 20

-- probe: jsonb-is-json
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
SELECT pg_typeof('{}'::jsonb), '{"b":1,"a":2}'::jsonb = '{"a":2,"b":1}'::jsonb;
SELECT count(*) FROM sdb_functions() WHERE function_name LIKE 'jsonb%';
SELECT '{"a":1}'::jsonb @> '{"a":1}'::jsonb;
\echo :SQLSTATE
SELECT '{"a":1}'::jsonb ? 'a';
\echo :SQLSTATE
-- expect:
-- json|f
-- 0
-- 42883
-- 42601

-- probe: group-by-functional-dependency
-- backs: skills/serenedb-sql/references/semantics.md
CREATE TABLE fd (id INT PRIMARY KEY, name TEXT);
INSERT INTO fd VALUES (1, 'a');
SELECT id, name, count(*) FROM fd GROUP BY id;
\echo :SQLSTATE
SELECT id, name, count(*) FROM fd GROUP BY ALL;
SELECT id, any_value(name) FROM fd GROUP BY id;
-- expect:
-- 42803
-- 1|a|1
-- 1|a

-- probe: tablesample
-- backs: skills/serenedb-sql/references/semantics.md
CREATE TABLE ts AS SELECT i FROM range(100000) t(i);
SELECT count(*) FROM ts TABLESAMPLE 10;
SELECT count(*) BETWEEN 9000 AND 11000 FROM ts TABLESAMPLE BERNOULLI (10);
SELECT max(n) < 10 FROM (SELECT (SELECT count(*) FROM ts TABLESAMPLE 10 WHERE i < 1000) AS n);
-- expect:
-- 10
-- t
-- t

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

-- probe: read-committed-until-first-ddl
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
CREATE TABLE rc (x INT);
BEGIN ISOLATION LEVEL READ COMMITTED;
SELECT count(*) FROM rc;
\! psql -X -q -c "INSERT INTO rc VALUES (1)" >/dev/null
SELECT count(*) FROM rc;
INSERT INTO rc VALUES (100);
\! psql -X -q -c "INSERT INTO rc VALUES (2)" >/dev/null
SELECT count(*) FROM rc;
CREATE TABLE rc_ddl (y INT);
\! psql -X -q -c "INSERT INTO rc VALUES (3)" >/dev/null
SELECT count(*) FROM rc;
COMMIT;
SELECT count(*) FROM rc;
-- expect:
-- 0
-- 1
-- 3
-- 3
-- 4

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
\echo savepoint :SQLSTATE
ROLLBACK;
DECLARE c CURSOR FOR SELECT 1;
\echo cursor :SQLSTATE
FETCH 1 FROM c;
\echo fetch :SQLSTATE
SELECT * FROM p FOR UPDATE;
\echo for-update :SQLSTATE
SELECT * FROM p FOR SHARE;
\echo for-share :SQLSTATE
SELECT * FROM p ORDER BY id FETCH FIRST 1 ROWS WITH TIES;
\echo with-ties :SQLSTATE
SELECT * FROM p ORDER BY id FETCH FIRST 1 ROWS ONLY;
\echo rows-only :SQLSTATE
CREATE TABLE ident (id INT GENERATED ALWAYS AS IDENTITY);
\echo identity :SQLSTATE
CREATE DOMAIN d AS INT;
\echo domain :SQLSTATE
CREATE UNLOGGED TABLE u (x INT);
\echo unlogged :SQLSTATE
CREATE MATERIALIZED VIEW mv AS SELECT 1;
\echo materialized :SQLSTATE
CREATE INDEX CONCURRENTLY p_id ON p (id);
\echo concurrently :SQLSTATE
CREATE EXTENSION pg_trgm;
\echo extension :SQLSTATE
INSTALL httpfs;
\echo install :SQLSTATE
LOAD httpfs;
\echo load :SQLSTATE
-- expect:
-- savepoint 42601
-- cursor 42601
-- fetch 42601
-- for-update 42601
-- for-share 42601
-- with-ties 42601
-- rows-only 00000
-- identity 42601
-- domain 42601
-- unlogged 42601
-- materialized 42601
-- concurrently 42601
-- extension 42601
-- install 42601
-- load 42601

-- probe: plpgsql-and-explain-options-refused
-- backs: skills/serenedb-sql/SKILL.md
CREATE FUNCTION f_pl() RETURNS INT AS 'BEGIN RETURN 1; END' LANGUAGE plpgsql;
\echo :SQLSTATE
EXPLAIN (ANALYZE, BUFFERS) SELECT 1;
\echo :SQLSTATE
EXPLAIN (VERBOSE) SELECT 1;
\echo :SQLSTATE
-- expect:
-- 0A000
-- 0A000
-- 0A000

-- probe: listen-notify-refused
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md, skills/serenedb-apps/SKILL.md
LISTEN x;
SELECT :'LAST_ERROR_MESSAGE';
NOTIFY x;
SELECT :'LAST_ERROR_MESSAGE';
UNLISTEN x;
SELECT :'LAST_ERROR_MESSAGE';
-- expect:
-- LISTEN is not supported by SereneDB yet
-- NOTIFY is not supported by SereneDB yet
-- UNLISTEN is not supported by SereneDB yet

-- probe: sql-functions-work
-- backs: skills/serenedb-sql/SKILL.md
CREATE FUNCTION add_one(x INTEGER) RETURNS INTEGER AS 'SELECT x + 1' LANGUAGE SQL;
SELECT add_one(41);
-- expect:
-- 42

-- probe: sql-beyond-postgresql
-- backs: skills/serenedb-sql/SKILL.md
CREATE TABLE s (g INT, v INT);
INSERT INTO s VALUES (1, 10), (2, 20);
SELECT * EXCLUDE (v) FROM s ORDER BY g;
SELECT max(COLUMNS(*)) FROM s;
SELECT g FROM s QUALIFY row_number() OVER (ORDER BY v DESC) = 1;
PIVOT (SELECT v, 'a' AS k FROM s WHERE g = 1) ON k USING sum(v);
SELECT a.g, b.v FROM (SELECT 3 AS g) a ASOF JOIN s b ON a.g >= b.g;
SELECT [x * 2 FOR x IN [1, 2]];
-- expect:
-- 1
-- 2
-- 2|20
-- 2
-- 10
-- 3|20
-- {2,4}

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

-- probe: set-scope-null-order-is-global
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-setup/SKILL.md, skills/serenedb-sql/references/semantics.md
SET default_null_order = 'nulls_first';
\c
SELECT current_setting('default_null_order');
RESET default_null_order;
\c
SELECT current_setting('default_null_order');
-- expect:
-- NULLS_FIRST
-- NULLS_LAST

-- probe: set-scope-session-settings
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-setup/SKILL.md, skills/serenedb-sql/references/semantics.md
SELECT current_setting('threads') AS threads \gset
SET sdb_levenshtein_max_terms = 7;
SET integer_division = false;
SET threads = 3;
SELECT current_setting('sdb_levenshtein_max_terms'), 7/2, current_setting('threads');
\c
SELECT current_setting('sdb_levenshtein_max_terms'), 7/2, current_setting('threads') = :'threads';
-- expect:
-- 7|3.5|3
-- 50|3|t

-- probe: set-scope-global-only
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-setup/SKILL.md, skills/serenedb-ops/SKILL.md, skills/serenedb-sql/references/performance.md
SET SESSION memory_limit = '1GB';
SELECT :'LAST_ERROR_MESSAGE' LIKE '%cannot be set locally%';
-- expect:
-- t

-- probe: set-scope-global-needs-superuser
-- backs: skills/serenedb-sql/SKILL.md, skills/serenedb-setup/SKILL.md, skills/serenedb-sql/references/semantics.md
DROP ROLE IF EXISTS probe_plain;
CREATE ROLE probe_plain LOGIN PASSWORD 'probe-pw';
GRANT CONNECT ON DATABASE :"probe_db" TO probe_plain;
\! PGUSER=probe_plain PGPASSWORD=probe-pw psql -X -At -q -c "SET default_null_order = 'nulls_first'" 2>&1 | grep -c 'permission denied to set parameter'
\! PGUSER=probe_plain PGPASSWORD=probe-pw psql -X -At -q -c "SET hba = ''" 2>&1 | grep -c 'permission denied to set parameter'
\! PGUSER=probe_plain PGPASSWORD=probe-pw psql -X -At -q -c "SET SESSION default_null_order = 'nulls_first'" -c "SHOW default_null_order"
REVOKE CONNECT ON DATABASE :"probe_db" FROM probe_plain;
DROP ROLE probe_plain;
-- expect:
-- 1
-- 1
-- NULLS_FIRST

-- probe: hba-outside-a-transaction
-- backs: skills/serenedb-setup/SKILL.md
BEGIN;
SET hba = '';
ROLLBACK;
SELECT :'LAST_ERROR_MESSAGE';
-- expect:
-- parameter "hba" is global and cannot be set inside a transaction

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

-- probe: timeouts
-- backs: skills/serenedb-setup/SKILL.md, skills/serenedb-ops/SKILL.md, skills/serenedb-sql/references/semantics.md
SET statement_timeout = 100;
SELECT count(*) FROM range(100000000000) t(i) WHERE i % 7 = 3;
RESET statement_timeout;
SELECT :'LAST_ERROR_SQLSTATE';
\! psql -X -q -c "SET lock_timeout = 1000" -c "SET idle_in_transaction_session_timeout = 1000" 2>&1 | grep -c 'is not enforced'
-- expect:
-- 57014
-- 2

-- probe: unknown-postgres-settings
-- backs: skills/serenedb-setup/SKILL.md, skills/serenedb-sql/references/semantics.md
SHOW work_mem;
SELECT :'LAST_ERROR_MESSAGE' LIKE 'unrecognized configuration parameter%';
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
-- canceling statement due to statement timeout

-- probe: read-only-transaction-refuses-writes
-- backs: skills/serenedb-query/SKILL.md
CREATE TABLE ro (x INT);
BEGIN READ ONLY;
INSERT INTO ro VALUES (1);
ROLLBACK;
SELECT :'LAST_ERROR_MESSAGE' LIKE '%transaction is launched in read-only mode%';
-- expect:
-- t

-- probe: filter-with-a-search-predicate-fails
-- backs: skills/serenedb-query/SKILL.md
CREATE TABLE fp (id INT PRIMARY KEY, tag TEXT);
INSERT INTO fp VALUES (1, 'a'), (2, 'b');
CREATE INDEX fp_idx ON fp USING inverted (tag);
EXPLAIN (FORMAT JSON) SELECT id FROM fp WHERE CASE WHEN id > 1 THEN tag @@ 'b' ELSE false END \g /dev/null
\echo :SQLSTATE
SELECT id FROM fp WHERE CASE WHEN id > 1 THEN tag @@ 'b' ELSE false END;
\echo :SQLSTATE
-- expect:
-- 00000
-- 0A000

-- probe: query-skill-names
-- backs: skills/serenedb-query/SKILL.md
SELECT getenv('HOME');
\echo :SQLSTATE
SELECT * FROM no_such_table;
SELECT split_part(:'LAST_ERROR_MESSAGE', chr(10), 1);
CREATE TABLE q (id INT);
SELECT table_schema, table_name FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog', 'information_schema');
DESCRIBE q;
-- expect:
-- 42883
-- Table with name no_such_table does not exist!
-- public|q
-- id|INTEGER|YES|<null>|<null>|<null>

-- probe: role-without-password-refused
-- backs: skills/serenedb-setup/SKILL.md, skills/serenedb-query/SKILL.md
DROP ROLE IF EXISTS probe_nopw;
CREATE ROLE probe_nopw LOGIN;
GRANT CONNECT ON DATABASE :"probe_db" TO probe_nopw;
\! PGUSER=probe_nopw psql -X -At -q -w -c "SELECT 'connected'" 2>&1 | grep -c 'no password supplied'
\! PGUSER=probe_nopw PGPASSWORD=wrong psql -X -At -q -w -c "SELECT 'connected'" 2>&1 | grep -c 'password authentication failed'
REVOKE CONNECT ON DATABASE :"probe_db" FROM probe_nopw;
DROP ROLE probe_nopw;
-- expect:
-- 1
-- 1

-- probe: introspection-names
-- backs: skills/serenedb-sql/references/introspection.md, skills/serenedb-sql/SKILL.md, skills/serenedb-setup/SKILL.md
CREATE TABLE intro (id INT PRIMARY KEY, body TEXT);
INSERT INTO intro VALUES (1, 'x');
CREATE INDEX intro_idx ON intro USING inverted (body);
SELECT count(*) > 0 FROM sdb_tables();
SELECT count(*) > 0 FROM sdb_columns();
SELECT count(*) > 0 FROM sdb_views();
SELECT count(*) > 0 FROM sdb_schemas();
SELECT count(*) > 0 FROM sdb_databases();
SELECT count(*) > 0 FROM sdb_indexes();
SELECT count(*) > 0 FROM sdb_constraints();
SELECT count(*) >= 0 FROM sdb_sequences();
SELECT count(*) > 0 FROM sdb_types();
SELECT count(*) > 0 FROM sdb_functions();
SELECT count(*) > 0 FROM sdb_settings();
SELECT count(*) > 0 FROM sdb_flags;
SELECT count(*) > 0 FROM sdb_memory();
SELECT count(*) > 0 FROM sdb_metrics;
SELECT count(*) > 0 FROM sdb_connection_count();
SELECT count(*) > 0 FROM pg_stat_activity WHERE pid = pg_backend_pid();
SELECT pg_indexes_size('intro'), pg_relation_size('intro_idx'), pg_total_relation_size('intro') >= pg_relation_size('intro');
PRAGMA database_size \g /dev/null
\echo :SQLSTATE
-- expect:
-- t
-- t
-- t
-- t
-- t
-- t
-- t
-- t
-- t
-- t
-- t
-- t
-- t
-- t
-- t
-- t
-- 0|0|t
-- 00000

-- probe: logs-need-memory-storage
-- backs: skills/serenedb-sql/references/introspection.md
SELECT current_setting('logging_storage'), count(*) FROM sdb_logs();
-- expect:
-- stdout|0

-- probe: xact-ids-not-supported
-- backs: skills/serenedb-sql/references/introspection.md
SELECT pg_current_xact_id();
SELECT :'LAST_ERROR_MESSAGE' LIKE '%not supported%';
SELECT pg_xact_status('1');
SELECT :'LAST_ERROR_MESSAGE' LIKE '%not supported%';
-- expect:
-- t
-- t
