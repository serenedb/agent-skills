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
CREATE TEXT SEARCH DICTIONARY option_list (TEMPLATE = split_text, FEATURES = 'frequency');
SELECT :'LAST_ERROR_MESSAGE';
-- expect:
-- 1
-- 2
-- syntax error at or near "("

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

-- probe: a-word-without-tokens-empties-the-search
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-search/references/features.md, skills/serenedb-search/references/postgres-fts.md, skills/serenedb-apps/SKILL.md, skills/serenedb-docs/references/errata.md
CREATE TEXT SEARCH DICTIONARY probe_stop AS split_text(case := 'lower') | remove_stopwords(['the']) WITH (frequency, position);
CREATE TABLE w (id INT PRIMARY KEY, body TEXT);
CREATE INDEX w_idx ON w USING inverted (id, body probe_stop);
INSERT INTO w VALUES (1, 'salt & pepper'), (2, 'the salt');
SELECT count(*) FROM w WHERE body @@ websearch_to_tsquery('salt & pepper');
SELECT count(*) FROM w WHERE body @@ websearch_to_tsquery('the salt');
SELECT count(*) FROM w WHERE body @@ to_tsquery('the AND salt');
SELECT count(*) FROM w WHERE body @@ plainto_tsquery('salt & pepper');
SELECT count(*) FROM w WHERE body @@ plainto_tsquery('the salt');
SELECT count(*) FROM w WHERE body @@ plainto_tsquery('"salt" ((& *');
SELECT count(*) FROM w WHERE body @@ websearch_to_tsquery('salt "&"');
SELECT :'LAST_ERROR_MESSAGE';
-- expect:
-- 0
-- 0
-- 0
-- 1
-- 2
-- 2
-- ts_phrase('&') produced no tokens after analysis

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

-- probe: view-index-answers-by-its-name
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-search/references/vector-geo.md, skills/serenedb-search/references/plan.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency, norm);
CREATE TABLE src (id INT PRIMARY KEY, body TEXT, emb FLOAT[3]);
INSERT INTO src VALUES (1, 'red fox', [1, 0, 0]), (2, 'blue sky', [0, 1, 0]);
CREATE VIEW sv AS SELECT id, body, emb FROM src;
CREATE INDEX sv_idx ON sv USING inverted (id, body probe_en, emb ivf (metric = 'l2'));
SELECT count(*) FROM sv WHERE body @@ 'red';
SELECT :'LAST_ERROR_MESSAGE';
SELECT count(*) FROM sv_idx WHERE body @@ 'red';
SELECT id FROM sv_idx WHERE body @@ 'red';
SELECT :'LAST_ERROR_MESSAGE' LIKE 'materialising real columns from this view-backed inverted index is not yet supported%';
\o :probe_tmp/view.plan
EXPLAIN SELECT id FROM sv ORDER BY emb <-> [1, 0, 0]::FLOAT[3] LIMIT 1;
\o :probe_tmp/view_index.plan
EXPLAIN SELECT id FROM sv_idx ORDER BY emb <-> [1, 0, 0]::FLOAT[3] LIMIT 1;
\o
\set view_plan :probe_tmp '/view.plan'
\set view_index_plan :probe_tmp '/view_index.plan'
SELECT content LIKE '%TOP_N%' AND content NOT LIKE '%Score:%' FROM read_text(:'view_plan');
SELECT content LIKE '%Lookup: view%' AND content LIKE '%Score: l2_distance%' FROM read_text(:'view_index_plan');
INSERT INTO src VALUES (3, 'red car', [0, 0, 1]);
SELECT count(*) FROM sv_idx WHERE body @@ 'red';
REINDEX INDEX sv_idx;
SELECT count(*) FROM sv_idx WHERE body @@ 'red';
-- expect:
-- @@ requires an inverted-indexed column on one side
-- 1
-- t
-- t
-- t
-- 1
-- 2

-- probe: file-view-index-returns-every-column
-- backs: skills/serenedb-search/SKILL.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency);
\set file :probe_tmp '/logs.parquet'
COPY (SELECT * FROM (VALUES (1, 'error', 'read timeout'), (2, 'info', 'served')) t(id, level, message)) TO :'file' (FORMAT parquet);
CREATE VIEW fv AS SELECT * FROM read_parquet(:'file');
CREATE INDEX fv_idx ON fv USING inverted (message probe_en);
SELECT * FROM fv_idx WHERE message @@ 'timeout';
-- expect:
-- 1|error|read timeout

-- probe: a-transaction-finds-its-own-rows
-- backs: skills/serenedb-apps/SKILL.md, skills/serenedb-search/references/features.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency);
CREATE TABLE own (id INT PRIMARY KEY, body TEXT);
CREATE INDEX own_idx ON own USING inverted (id, body probe_en);
BEGIN;
INSERT INTO own VALUES (1, 'red fox');
SELECT count(*) FROM own WHERE body @@ 'fox';
SELECT count(*) FROM own_idx WHERE body @@ 'fox';
ROLLBACK;
SELECT count(*) FROM own_idx WHERE body @@ 'fox';
-- expect:
-- 1
-- 1
-- 0

-- probe: partial-index-filters-by-its-name
-- backs: skills/serenedb-search/SKILL.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency);
CREATE TABLE p (id INT PRIMARY KEY, body TEXT);
CREATE INDEX p_idx ON p USING inverted (id, body probe_en) WHERE id > 1;
INSERT INTO p VALUES (1, 'red'), (2, 'red');
SELECT count(*) FROM p WHERE body @@ 'red';
SELECT count(*) FROM p_idx WHERE body @@ 'red';
-- expect:
-- 2
-- 1

-- probe: query-text-and-expressions
-- backs: skills/serenedb-search/SKILL.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency);
CREATE TABLE q (id INT PRIMARY KEY, a TEXT, b TEXT);
CREATE INDEX q_idx ON q USING inverted (id, a probe_en, (a || b));
INSERT INTO q VALUES (1, 'red', 'x'), (2, 'blue', 'y');
PREPARE find AS SELECT count(*) FROM q WHERE a @@ $1;
EXECUTE find('ts_like(''%'')');
SELECT count(*) FROM q WHERE a @@ websearch_to_tsquery('ts_like(''%'')');
SELECT count(*) FROM q WHERE a @@ ts_like('RE%');
SELECT count(*) FROM q WHERE a || b @@ 'redx';
SELECT count(*) FROM q WHERE concat(a, b) @@ 'redx';
SELECT :'LAST_ERROR_MESSAGE';
SELECT count(*) FROM q WHERE a @@ 'red' OR a = 'zz';
SELECT :'LAST_ERROR_MESSAGE';
-- expect:
-- 2
-- 0
-- 0
-- 1
-- @@ requires an inverted-indexed column on one side
-- TSQUERY expression evaluated outside an `@@` match against an inverted-indexed column.

-- probe: top-k-plan
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-search/references/plan.md, skills/serenedb-search/references/errors.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency, norm);
CREATE TABLE k (id INT PRIMARY KEY, body TEXT) WITH (optimize_top_k = 'bm25(1.2, 0.75)');
CREATE INDEX k_idx ON k USING inverted (id, body probe_en);
\o :probe_tmp/pruned.plan
EXPLAIN SELECT id FROM k WHERE body @@ 'red' ORDER BY BM25(k.tableoid, 2.0, 0.75) DESC LIMIT 2;
\o :probe_tmp/other.plan
EXPLAIN SELECT id FROM k WHERE body @@ 'red' ORDER BY TFIDF(k.tableoid) DESC LIMIT 2;
\o
\set pruned_plan :probe_tmp '/pruned.plan'
\set other_plan :probe_tmp '/other.plan'
SELECT content LIKE '%Top: 2, optimized%' AND content LIKE '%Bounds: bm25(k1=1.2, b=0.75)%' FROM read_text(:'pruned_plan');
SELECT content LIKE '%Top: 2%' AND content NOT LIKE '%optimized%' FROM read_text(:'other_plan');
CREATE INDEX k_option ON k USING inverted (id, body probe_en) WITH (optimize_top_k = 'bm25(1.2, 0.75)');
SELECT :'LAST_ERROR_MESSAGE';
CREATE TEXT SEARCH DICTIONARY no_freq AS split_text() WITH (norm);
SELECT :'LAST_ERROR_MESSAGE';
CREATE TEXT SEARCH DICTIONARY bad_flag AS generate_sparse_ngrams() WITH (frequency, position);
SELECT :'LAST_ERROR_MESSAGE';
CREATE TEXT SEARCH DICTIONARY bad_option AS split_text(stemming := true);
SELECT :'LAST_ERROR_MESSAGE';
SELECT id FROM k_idx WHERE body @@ to_tsquery('body:red');
SELECT :'LAST_ERROR_MESSAGE' LIKE '%field prefixes need a whole-index operand%';
CREATE TABLE d (doc VARIANT);
CREATE INDEX d_idx ON d USING inverted (doc);
SELECT :'LAST_ERROR_MESSAGE';
-- expect:
-- t
-- t
-- optimize_top_k is a table option
-- missing feature 'frequency' required when 'norm' feature is specified
-- Unsupported index features are specified: position
-- split_text(): unknown option "stemming"
-- t
-- Column 'doc' has unsupported type VARIANT and can not be indexed

-- probe: geo-distance-is-a-filter
-- backs: skills/serenedb-search/references/vector-geo.md, skills/serenedb-search/references/features.md, skills/serenedb-search/references/errors.md
CREATE TEXT SEARCH DICTIONARY shape AS encode_geojson();
CREATE TABLE g (id INT PRIMARY KEY, geo GEOMETRY('OGC:CRS84'), txt TEXT);
CREATE INDEX g_idx ON g USING inverted (id, geo shape);
INSERT INTO g VALUES (1, 'POINT(37.616 55.704)', 'x'), (2, 'POINT(37.5595 55.7159)', 'x');
SELECT count(*) FROM g WHERE ST_Distance_Centroid(geo, 'POINT(37.616 55.704)'::GEOMETRY('OGC:CRS84')) < 500;
SELECT id FROM g ORDER BY ST_Distance_Centroid(geo, 'POINT(37.616 55.704)'::GEOMETRY('OGC:CRS84'));
SELECT :'LAST_ERROR_MESSAGE' LIKE 'Inverted index function called outside inverted index context%';
SET geometry_always_xy = true;
SELECT round(ST_Distance_Sphere(geo, 'POINT(37.616 55.704)'::GEOMETRY('OGC:CRS84')) / 1000) FROM g WHERE id = 2;
SET geometry_always_xy = false;
SELECT round(ST_Distance_Sphere(geo, 'POINT(37.616 55.704)'::GEOMETRY('OGC:CRS84')) / 1000) FROM g WHERE id = 2;
CREATE INDEX g_txt ON g USING inverted (txt shape);
SELECT :'LAST_ERROR_MESSAGE';
-- expect:
-- 1
-- t
-- 4
-- 6
-- Column 'txt' uses a geo analyzer; must be JSON (GeoJSON) or GEOMETRY
