-- Server behaviour the search skills state.

-- probe: full-text-skeleton
-- backs: skills/serenedb-search/SKILL.md
CREATE TABLE articles (id INTEGER PRIMARY KEY, title TEXT, body TEXT);
INSERT INTO articles VALUES (1, 'Vector databases explained', 'How a vector database stores embeddings'), (2, 'Postgres tips', 'Indexes for a relational database'), (3, 'Cooking', 'Pasta');
CREATE TEXT SEARCH DICTIONARY articles_en AS split_text(case := 'lower') WITH (frequency, position, norm);
CREATE INDEX articles_idx ON articles USING inverted (id, title articles_en, body articles_en);
SELECT id FROM articles_idx
WHERE title @@ 'vector database' OR body @@ 'vector database'
ORDER BY BM25(articles_idx.tableoid) DESC LIMIT 10;
CREATE TEXT SEARCH DICTIONARY old_style (TEMPLATE = split_text, FEATURES = 'frequency');
\echo :ERROR
-- expect:
-- 1
-- 2
-- true

-- probe: bare-string-is-or-plainto-is-and
-- backs: skills/serenedb-search/SKILL.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency, norm);
CREATE TABLE s (id INT PRIMARY KEY, body TEXT);
CREATE INDEX s_idx ON s USING inverted (id, body probe_en);
INSERT INTO s VALUES (1, 'Hello world'), (2, 'hello there'), (3, 'goodbye world');
SELECT string_agg(id::text, ',' ORDER BY id) FROM s_idx WHERE body @@ 'hello world';
SELECT string_agg(id::text, ',' ORDER BY id) FROM s_idx WHERE body @@ plainto_tsquery('hello world');
SELECT string_agg(id::text, ',' ORDER BY id) FROM s_idx WHERE body @@ websearch_to_tsquery('hello -there');
-- expect:
-- 1,2,3
-- 1
-- 1

-- probe: no-dictionary-is-verbatim
-- backs: skills/serenedb-search/SKILL.md
CREATE TABLE t (id INT PRIMARY KEY, tag TEXT);
CREATE INDEX t_idx ON t USING inverted (id, tag);
INSERT INTO t VALUES (1, 'News'), (2, 'news'), (3, 'News today');
SELECT string_agg(id::text, ',' ORDER BY id) FROM t_idx WHERE tag @@ 'News';
-- expect:
-- 1

-- probe: search-errors
-- backs: skills/serenedb-search/references/errors.md, skills/serenedb-search/SKILL.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency, norm);
CREATE TABLE e (id INT PRIMARY KEY, body TEXT, emb FLOAT[3]);
CREATE INDEX e_idx ON e USING inverted (id, body probe_en);
INSERT INTO e VALUES (1, 'x', [1, 0, 0]);
SELECT id FROM e WHERE body @@ 'x';
SELECT CASE WHEN body @@ 'x' THEN 1 END FROM e;
SELECT :'LAST_ERROR_MESSAGE';
SELECT id FROM e_idx WHERE id::TEXT @@ 'x';
SELECT :'LAST_ERROR_MESSAGE';
SELECT BM25(e.tableoid) FROM e;
SELECT :'LAST_ERROR_MESSAGE';
SELECT BM25(e_idx.tableoid), TFIDF(e_idx.tableoid) FROM e_idx WHERE body @@ 'x';
SELECT :'LAST_ERROR_MESSAGE';
CREATE VIEW ev AS SELECT id, body FROM e;
CREATE INDEX ev_idx ON ev USING inverted (id, body probe_en);
SELECT id FROM ev_idx WHERE body @@ ts_phrase('a b');
SELECT :'LAST_ERROR_MESSAGE';
CREATE INDEX e_vec ON e USING inverted (id, emb ivf);
SELECT :'LAST_ERROR_MESSAGE';
CREATE INDEX e_pk ON e USING inverted (id) WITH (pk = 'id');
SELECT :'LAST_ERROR_MESSAGE';
SET sdb_nprobe = 4;
SELECT :'LAST_ERROR_MESSAGE' LIKE 'unrecognized configuration parameter "sdb_nprobe"%';
CREATE INDEX e_gin ON e USING gin (body);
SELECT :'LAST_ERROR_MESSAGE';
-- expect:
-- 1
-- TSQUERY expression evaluated outside an `@@` match against an inverted-indexed column.
-- @@ requires an inverted-indexed column on one side
-- bm25() requires an inverted index scan in the same sub-query
-- Only one scorer function is allowed per inverted index
-- ts_phrase on a column without positions needs the column's text in the index
-- Unknown opclass 'ivf' on column 'emb': no text dictionary by that name in schema 'public'
-- unrecognized parameter "pk"
-- t
-- access method "gin" does not exist

-- probe: feature-flags
-- backs: skills/serenedb-search/SKILL.md
CREATE TEXT SEARCH DICTIONARY no_frequency AS split_text(case := 'lower');
CREATE TEXT SEARCH DICTIONARY no_norm AS split_text(case := 'lower') WITH (frequency);
CREATE TABLE fa (id INT PRIMARY KEY, body TEXT);
CREATE INDEX fa_idx ON fa USING inverted (id, body no_frequency);
INSERT INTO fa VALUES (1, 'red'), (2, 'red red red'), (3, 'red blue green yellow');
CREATE TABLE fb (id INT PRIMARY KEY, body TEXT);
CREATE INDEX fb_idx ON fb USING inverted (id, body no_norm);
INSERT INTO fb VALUES (1, 'red'), (2, 'red red red'), (3, 'red blue green yellow');
SELECT count(DISTINCT s) FROM (SELECT round(BM25(fa_idx.tableoid), 6) AS s FROM fa_idx WHERE body @@ 'red');
SELECT count(DISTINCT s) FROM (SELECT round(BM25(fb_idx.tableoid), 6) AS s FROM fb_idx WHERE body @@ 'red');
SELECT string_agg(id::text, ',') FROM fb_idx WHERE body @@ ts_phrase('blue green');
-- expect:
-- 1
-- 2
-- 3

-- probe: vector-knn-on-the-table-uses-the-index
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-search/references/plan.md, skills/serenedb-search/references/vector-geo.md
CREATE TABLE v (id INT PRIMARY KEY, emb FLOAT[3]);
INSERT INTO v VALUES (1, [1, 0, 0]), (2, [0, 1, 0]), (3, [0, 0, 1]);
CREATE INDEX v_idx ON v USING inverted (id, emb ivf (metric = 'l2'));
\o :probe_tmp/index.plan
EXPLAIN SELECT id FROM v_idx ORDER BY emb <-> [1, 0, 0]::FLOAT[3] LIMIT 2;
\o :probe_tmp/table.plan
EXPLAIN SELECT id FROM v ORDER BY emb <-> [1, 0, 0]::FLOAT[3] LIMIT 2;
\o :probe_tmp/mismatch.plan
EXPLAIN SELECT id FROM v_idx ORDER BY emb <=> [1, 0, 0]::FLOAT[3] LIMIT 2;
SET sdb_ann_force_exact = true;
\o :probe_tmp/exact.plan
EXPLAIN SELECT id FROM v ORDER BY emb <-> [1, 0, 0]::FLOAT[3] LIMIT 2;
\o
RESET sdb_ann_force_exact;
\set index_plan :probe_tmp '/index.plan'
\set table_plan :probe_tmp '/table.plan'
\set mismatch_plan :probe_tmp '/mismatch.plan'
\set exact_plan :probe_tmp '/exact.plan'
SELECT content LIKE '%IRESEARCH_SCAN%' AND content LIKE '%Score: l2_distance%' AND content LIKE '%Top: 2%' AND content NOT LIKE '%TOP_N%' FROM read_text(:'index_plan');
SELECT content LIKE '%Table: v%' AND content LIKE '%Score: l2_distance%' AND content LIKE '%Top: 2%' AND content NOT LIKE '%TOP_N%' FROM read_text(:'table_plan');
SELECT content LIKE '%TOP_N%' AND content NOT LIKE '%Score:%' FROM read_text(:'mismatch_plan');
SELECT content LIKE '%Exact:%' FROM read_text(:'exact_plan');
SELECT string_agg(id::text, ',') FROM (SELECT id FROM v ORDER BY emb <-> [1, 0, 0]::FLOAT[3] LIMIT 1);
-- expect:
-- t
-- t
-- t
-- t
-- 1

-- probe: table-plan-filters
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-observability/SKILL.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency, norm);
CREATE TABLE st (id INT PRIMARY KEY, body TEXT, service TEXT);
CREATE INDEX st_idx ON st USING inverted (id, body probe_en, service);
INSERT INTO st VALUES (1, 'Connection reset', 'api'), (2, 'all good', 'web');
SELECT string_agg(id::text, ',') FROM st WHERE body @@ 'connection';
\o :probe_tmp/st_body.plan
EXPLAIN SELECT id FROM st WHERE body = 'Connection reset';
\o :probe_tmp/st_service.plan
EXPLAIN SELECT id FROM st WHERE service = 'api';
\o
\set body_plan :probe_tmp '/st_body.plan'
\set service_plan :probe_tmp '/st_service.plan'
SELECT content LIKE '%Table: st%' AND content LIKE '%Column Filter%' FROM read_text(:'body_plan');
SELECT content LIKE '%Table: st%' AND content LIKE '%Index Filter%' AND content NOT LIKE '%Column Filter%' FROM read_text(:'service_plan');
-- expect:
-- 1
-- t
-- t
