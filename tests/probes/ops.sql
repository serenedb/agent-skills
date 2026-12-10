-- Server behaviour the ops skill states.

-- probe: sdb-metrics-shape
-- backs: skills/serenedb-ops/SKILL.md
CREATE TABLE m (id INT PRIMARY KEY, body TEXT);
CREATE INDEX m_idx ON m USING inverted (id, body);
SELECT count(*) FROM sdb_metrics WHERE metric = 'pg_connections' AND relation_id IS NULL;
SELECT count(*) FROM sdb_metrics s JOIN pg_class c ON c.oid = s.relation_id
WHERE c.relname = 'm' AND s.metric IN ('num_docs', 'num_live_docs', 'num_failed_cleanups', 'num_failed_consolidations');
SELECT count(*) FROM sdb_metrics s JOIN pg_class c ON c.oid = s.relation_id WHERE c.relname = 'm_idx';
-- expect:
-- 1
-- 4
-- 0

-- probe: pg-stat-activity-shape
-- backs: skills/serenedb-ops/SKILL.md, skills/serenedb-sql/references/introspection.md
SELECT count(*) FROM pg_stat_activity WHERE pid = pg_backend_pid() AND usename = 'postgres' AND datname = current_database() AND state = 'active' AND query LIKE 'SELECT count(*) FROM pg_stat_activity%';
-- expect:
-- 1

-- probe: cancel-and-terminate
-- backs: skills/serenedb-ops/SKILL.md, skills/serenedb-sql/references/introspection.md
\set cancelled :probe_tmp '/cancelled.out'
\set terminated :probe_tmp '/terminated.out'
\! (psql -X -At -q -c "SELECT count(*) FROM range(100000000000) t(i) WHERE i % 7 = 3" > "$PROBE_TMP/cancelled.out" 2>&1 &) ; sleep 3
SELECT bool_and(pg_cancel_backend(pid)) FROM pg_stat_activity WHERE query LIKE 'SELECT count(*) FROM range(100000000000)%' AND pid <> pg_backend_pid();
\! sleep 3
SELECT content LIKE '%canceling statement due to user request%' FROM read_text(:'cancelled');
\! (psql -X -At -q -c "SELECT count(*) FROM range(100000000001) t(i) WHERE i % 7 = 3" > "$PROBE_TMP/terminated.out" 2>&1 &) ; sleep 3
SELECT bool_and(pg_terminate_backend(pid)) FROM pg_stat_activity WHERE query LIKE 'SELECT count(*) FROM range(100000000001)%' AND pid <> pg_backend_pid();
\! sleep 3
SELECT content LIKE '%server closed the connection%' FROM read_text(:'terminated');
-- expect:
-- t
-- t
-- t
-- t

-- probe: enable-logging-is-server-wide
-- backs: skills/serenedb-ops/SKILL.md
SELECT current_setting('logging_storage');
CALL enable_logging(level = 'debug', storage = 'memory');
\c
SELECT current_setting('logging_storage');
SELECT count(*) > 0 FROM sdb_logs();
CALL enable_logging(level = 'info', storage = 'stdout');
-- expect:
-- stdout
-- memory
-- t
