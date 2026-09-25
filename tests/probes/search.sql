-- Server behaviour the search skills state. Indexes are created with
-- refresh_interval = 0 so that visibility only moves on an explicit refresh.

-- probe: full-text-skeleton
-- backs: skills/serenedb-search/SKILL.md
CREATE TABLE articles (id INTEGER PRIMARY KEY, title TEXT, body TEXT);
INSERT INTO articles VALUES (1, 'Vector databases explained', 'How a vector database stores embeddings'), (2, 'Postgres tips', 'Indexes for a relational database'), (3, 'Cooking', 'Pasta');
CREATE TEXT SEARCH DICTIONARY articles_en AS split_text(case := 'lower') WITH (frequency, position, norm);
CREATE INDEX articles_idx ON articles USING inverted (id, title articles_en, body articles_en);
VACUUM (REFRESH_TABLE) articles;
SELECT id FROM articles_idx
WHERE title @@ 'vector database' OR body @@ 'vector database'
ORDER BY BM25(articles_idx.tableoid) DESC LIMIT 10;
CREATE TEXT SEARCH DICTIONARY old_style (TEMPLATE = split_text, FEATURES = 'frequency');
\echo :ERROR
-- expect:
-- 1
-- 2
-- true

-- probe: rows-invisible-until-refresh
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-query/SKILL.md, skills/serenedb-apps/SKILL.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency, norm);
CREATE TABLE docs (id INT PRIMARY KEY, body TEXT);
CREATE INDEX docs_idx ON docs USING inverted (id, body probe_en) WITH (refresh_interval = 0);
INSERT INTO docs VALUES (1, 'hello world');
SELECT count(*) FROM docs_idx WHERE body @@ 'hello';
VACUUM (REFRESH_TABLE) docs;
SELECT count(*) FROM docs_idx WHERE body @@ 'hello';
-- expect:
-- 0
-- 1

-- probe: count-star-counts-deleted-rows-until-refresh
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-query/SKILL.md, skills/serenedb-observability/SKILL.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency, norm);
CREATE TABLE d (id INT PRIMARY KEY, body TEXT);
CREATE INDEX d_idx ON d USING inverted (id, body probe_en) WITH (refresh_interval = 0);
INSERT INTO d VALUES (1, 'alpha'), (2, 'alpha'), (3, 'beta');
VACUUM (REFRESH_TABLE) d;
DELETE FROM d WHERE id = 1;
SELECT count(*) FROM d_idx WHERE body @@ 'alpha';
SELECT string_agg(id::text, ',') FROM d_idx WHERE body @@ 'alpha';
VACUUM (REFRESH_TABLE) d;
SELECT count(*) FROM d_idx WHERE body @@ 'alpha';
-- expect:
-- 2
-- 2
-- 1

-- probe: bare-string-is-or-plainto-is-and
-- backs: skills/serenedb-search/SKILL.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency, norm);
CREATE TABLE s (id INT PRIMARY KEY, body TEXT);
CREATE INDEX s_idx ON s USING inverted (id, body probe_en);
INSERT INTO s VALUES (1, 'Hello world'), (2, 'hello there'), (3, 'goodbye world');
VACUUM (REFRESH_TABLE) s;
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
VACUUM (REFRESH_TABLE) t;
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
SELECT :'LAST_ERROR_MESSAGE';
SELECT id FROM e_idx WHERE id::TEXT @@ 'x';
SELECT :'LAST_ERROR_MESSAGE';
SELECT BM25(e.tableoid) FROM e;
SELECT :'LAST_ERROR_MESSAGE';
SELECT BM25(e_idx.tableoid), TFIDF(e_idx.tableoid) FROM e_idx WHERE body @@ 'x';
SELECT :'LAST_ERROR_MESSAGE';
SELECT id FROM e_idx WHERE body @@ ts_phrase('a b');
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
-- TSQUERY expression evaluated outside an `@@` match against an inverted-indexed column.
-- @@ requires an inverted-indexed column on one side
-- bm25() requires an inverted index scan in the same sub-query
-- Only one scorer function is allowed per inverted index
-- ts_phrase field should have Positions and Frequency features enabled for multi-term phrases
-- Unknown opclass 'ivf' on column 'emb': no text dictionary by that name in schema 'public'
-- unrecognized parameter "pk"
-- t
-- Unknown index type: gin

-- probe: vector-knn-reads-the-index-relation
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-search/references/plan.md, skills/serenedb-search/references/vector-geo.md
CREATE TABLE v (id INT PRIMARY KEY, emb FLOAT[3]);
INSERT INTO v VALUES (1, [1, 0, 0]), (2, [0, 1, 0]), (3, [0, 0, 1]);
CREATE INDEX v_idx ON v USING inverted (id, emb ivf (metric = 'l2'));
VACUUM (REFRESH_TABLE) v;
\o :probe_tmp/index.plan
EXPLAIN SELECT id FROM v_idx ORDER BY emb <-> [1, 0, 0]::FLOAT[3] LIMIT 2;
\o :probe_tmp/table.plan
EXPLAIN SELECT id FROM v ORDER BY emb <-> [1, 0, 0]::FLOAT[3] LIMIT 2;
\o :probe_tmp/mismatch.plan
EXPLAIN SELECT id FROM v_idx ORDER BY emb <=> [1, 0, 0]::FLOAT[3] LIMIT 2;
\o
\set index_plan :probe_tmp '/index.plan'
\set table_plan :probe_tmp '/table.plan'
\set mismatch_plan :probe_tmp '/mismatch.plan'
SELECT content LIKE '%IRESEARCH_SCAN%' AND content LIKE '%Score: l2_distance%' AND content LIKE '%Top: 2%' AND content NOT LIKE '%TOP_N%' FROM read_text(:'index_plan');
SELECT content LIKE '%TOP_N%' AND content LIKE '%SEQ_SCAN%' AND content NOT LIKE '%IRESEARCH_SCAN%' FROM read_text(:'table_plan');
SELECT content LIKE '%TOP_N%' AND content NOT LIKE '%Score:%' FROM read_text(:'mismatch_plan');
SELECT string_agg(id::text, ',') FROM (SELECT id FROM v_idx ORDER BY emb <-> [1, 0, 0]::FLOAT[3] LIMIT 1);
-- expect:
-- t
-- t
-- t
-- 1

-- probe: hnsw-ef-search-caps-unquantized-rows
-- backs: skills/serenedb-search/references/vector-geo.md
CREATE TABLE h (id INT PRIMARY KEY, emb FLOAT[3]);
INSERT INTO h SELECT i, [i, i % 7, i % 3]::FLOAT[3] FROM range(1, 201) t(i);
CREATE INDEX h_plain ON h USING inverted (id, emb hnsw (metric = 'l2', quant = 'none'));
VACUUM (REFRESH_TABLE) h;
SET sdb_hnsw_ef_search = 4;
SELECT count(*) FROM (SELECT id FROM h_plain ORDER BY emb <-> [0, 0, 0]::FLOAT[3] LIMIT 10);
SET sdb_hnsw_ef_search = 64;
SELECT count(*) FROM (SELECT id FROM h_plain ORDER BY emb <-> [0, 0, 0]::FLOAT[3] LIMIT 100);
DROP INDEX h_plain;
CREATE INDEX h_sq8 ON h USING inverted (id, emb hnsw (metric = 'l2'));
VACUUM (REFRESH_TABLE) h;
SET sdb_hnsw_ef_search = 4;
SELECT count(*) FROM (SELECT id FROM h_sq8 ORDER BY emb <-> [0, 0, 0]::FLOAT[3] LIMIT 10);
-- expect:
-- 4
-- 64
-- 10

-- probe: sdb-indexes-sql-drops-vector-options
-- backs: skills/serenedb-ops/SKILL.md
CREATE TABLE w (id INT PRIMARY KEY, emb FLOAT[3]);
CREATE INDEX w_idx ON w USING inverted (id, emb hnsw (metric = 'cosine'));
SELECT sql LIKE '%emb hnsw)%' AND sql NOT LIKE '%cosine%' FROM sdb_indexes() WHERE index_name = 'w_idx';
-- expect:
-- t

-- probe: search-table-is-its-own-index
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-observability/SKILL.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency, norm);
CREATE TABLE st (id INT PRIMARY KEY, body TEXT, service TEXT) WITH (storage = 'search');
CREATE INDEX st_idx ON st USING inverted (id, body probe_en, service);
INSERT INTO st VALUES (1, 'Connection reset', 'api'), (2, 'all good', 'web');
VACUUM (REFRESH_TABLE) st;
SELECT string_agg(id::text, ',') FROM st WHERE body @@ 'connection';
\o :probe_tmp/st_body.plan
EXPLAIN SELECT id FROM st WHERE body = 'Connection reset';
\o :probe_tmp/st_service.plan
EXPLAIN SELECT id FROM st WHERE service = 'api';
\o
\set body_plan :probe_tmp '/st_body.plan'
\set service_plan :probe_tmp '/st_service.plan'
SELECT content LIKE '%Lookup: search%' AND content LIKE '%Column Filter%' FROM read_text(:'body_plan');
SELECT content LIKE '%Lookup: search%' AND content LIKE '%Index Filter%' AND content NOT LIKE '%Column Filter%' FROM read_text(:'service_plan');
-- expect:
-- 1
-- t
-- t
