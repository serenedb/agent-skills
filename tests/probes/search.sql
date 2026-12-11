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
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-observability/SKILL.md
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
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-search/references/relevance.md, skills/serenedb-review/SKILL.md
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
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-search/references/plan.md, skills/serenedb-search/references/vector-geo.md, skills/serenedb-review/SKILL.md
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
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-observability/SKILL.md, skills/serenedb-review/SKILL.md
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
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-search/references/plan.md, skills/serenedb-search/references/errors.md, skills/serenedb-review/SKILL.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency, norm);
CREATE TABLE k (id INT PRIMARY KEY, body TEXT) WITH (optimize_top_k = 'bm25(1.2, 0.75)');
CREATE INDEX k_idx ON k USING inverted (id, body probe_en);
\o :probe_tmp/pruned.plan
EXPLAIN SELECT id FROM k WHERE body @@ 'red' ORDER BY BM25(k.tableoid, 2.0, 0.75) DESC LIMIT 2;
\o :probe_tmp/other.plan
EXPLAIN SELECT id FROM k WHERE body @@ 'red' ORDER BY TFIDF(k.tableoid) DESC LIMIT 2;
\o :probe_tmp/unlimited.plan
EXPLAIN SELECT id FROM k WHERE body @@ 'red' ORDER BY BM25(k.tableoid) DESC;
\o
\set pruned_plan :probe_tmp '/pruned.plan'
\set other_plan :probe_tmp '/other.plan'
\set unlimited_plan :probe_tmp '/unlimited.plan'
SELECT content LIKE '%Top: 2, optimized%' AND content LIKE '%Bounds: bm25(k1=1.2, b=0.75)%' FROM read_text(:'pruned_plan');
SELECT content LIKE '%Top: 2%' AND content NOT LIKE '%optimized%' FROM read_text(:'other_plan');
SELECT content LIKE '%ORDER_BY%' AND content NOT LIKE '%Top:%' FROM read_text(:'unlimited_plan');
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

-- probe: weights-and-scores
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-search/references/relevance.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency, norm);
CREATE TABLE r (id INT PRIMARY KEY, name TEXT, body TEXT, sales INT);
CREATE INDEX r_idx ON r USING inverted (id, name probe_en, body probe_en);
INSERT INTO r VALUES (1, 'Wireless headphones', 'Over ear', 900), (2, 'Cable', 'For wireless headphones and wired headphones', 1), (3, 'Cable for headphones', 'Headphones not included', 1);
PREPARE best(text, int) AS SELECT string_agg(id::text, ',' ORDER BY s DESC) FROM (
  SELECT id, BM25(r_idx.tableoid) AS s FROM r_idx WHERE name @@ (plainto_tsquery($1) ^ $2) OR body @@ plainto_tsquery($1));
EXECUTE best('headphones', 1);
EXECUTE best('headphones', 5);
SELECT string_agg(id::text, ',' ORDER BY s DESC) FROM (SELECT id, BM25(r_idx.tableoid) * ln(2 + sales) AS s FROM r_idx WHERE name @@ 'headphones' OR body @@ 'headphones');
SELECT count(DISTINCT s) FROM (
  SELECT round(BM25(r_idx.tableoid)::numeric, 4) AS s FROM r_idx WHERE (name @@ 'headphones' OR body @@ 'headphones') AND id = 3
  UNION ALL SELECT round(BM25(r_idx.tableoid)::numeric, 4) FROM r_idx WHERE (name @@ 'headphones' OR body @@ 'headphones')::merge('max') AND id = 3);
SELECT count(*) FROM (SELECT id, BM25(r_idx.tableoid) FROM r_idx WHERE name @@ 'headphones' UNION ALL SELECT id, TFIDF(r_idx.tableoid) FROM r_idx WHERE body @@ 'headphones');
SELECT count(*) FROM r_idx WHERE name @@ ('headphones'::TSQUERY ^ 3);
SELECT count(*) FROM r_idx WHERE name @@ ('headphones' ^ 3);
SELECT :'LAST_ERROR_MESSAGE' LIKE '%@@(VARCHAR, DOUBLE)%';
SELECT BM25(name) FROM r_idx WHERE name @@ 'headphones';
SELECT :'LAST_ERROR_MESSAGE' LIKE '%bm25(VARCHAR)%';
SELECT count(*) FROM r_idx JOIN (SELECT 'headphones' AS text) q ON name @@ q.text;
SELECT :'LAST_ERROR_MESSAGE';
DROP TEXT SEARCH DICTIONARY probe_en;
SELECT :'LAST_ERROR_MESSAGE';
-- expect:
-- 3,2,1
-- 3,1,2
-- 1,3,2
-- 2
-- 4
-- 2
-- t
-- t
-- TSQUERY expression evaluated outside an `@@` match against an inverted-indexed column.
-- cannot drop text search dictionary probe_en because other objects depend on it

-- probe: score-once-per-query
-- backs: skills/serenedb-search/references/relevance.md, skills/serenedb-ai/references/rag.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency, norm);
CREATE TABLE d (id INT PRIMARY KEY, body TEXT);
CREATE INDEX d_idx ON d USING inverted (id, body probe_en);
INSERT INTO d VALUES (1, 'refund policy'), (2, 'shipping times'), (3, 'refund and shipping');
CREATE TABLE queries AS SELECT * FROM (VALUES (1, 'refund policy'), (2, 'shipping')) q(qid, text);
CREATE TABLE runs (qid INT, doc_id INT, rank INT);
SELECT qid, id FROM queries, LATERAL (SELECT id FROM d_idx WHERE body @@ plainto_tsquery(text) LIMIT 10);
SELECT :'LAST_ERROR_MESSAGE';
PREPARE run(int, text) AS INSERT INTO runs SELECT $1, id, ROW_NUMBER() OVER (ORDER BY s DESC) FROM (
  SELECT id, BM25(d_idx.tableoid) AS s FROM d_idx WHERE body @@ plainto_tsquery($2) ORDER BY s DESC LIMIT 10);
SELECT format('EXECUTE run(%s, %L)', qid, text) FROM queries \gexec
SELECT string_agg(concat_ws(':', qid, doc_id, rank), ' ' ORDER BY qid, rank) FROM runs;
-- expect:
-- TSQUERY expression evaluated outside an `@@` match against an inverted-indexed column.
-- 1:1:1 2:2:1 2:3:2

-- probe: filters-add-to-the-score
-- backs: skills/serenedb-search/SKILL.md, skills/serenedb-search/references/relevance.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency, norm);
CREATE TABLE f (id INT PRIMARY KEY, name TEXT, cat TEXT);
CREATE INDEX f_idx ON f USING inverted (id, name probe_en, cat);
INSERT INTO f VALUES (1, 'running shoes', 'shoes'), (2, 'shoes', 'shoes'), (3, 'boots', 'shoes'), (4, 'socks for running and for shoes of every kind', 'socks');
SELECT string_agg(id::text, ',' ORDER BY s DESC) FROM (SELECT id, BM25(f_idx.tableoid) AS s FROM f_idx WHERE name @@ 'running shoes');
SELECT string_agg(id::text, ',' ORDER BY s DESC) FROM (SELECT id, BM25(f_idx.tableoid) AS s FROM f_idx WHERE name @@ 'running shoes' AND cat IN ('shoes', 'socks'));
SELECT string_agg(id::text, ',' ORDER BY s DESC) FROM (SELECT id, BM25(f_idx.tableoid) AS s FROM f_idx WHERE name @@ 'running shoes' AND (cat IN ('shoes', 'socks'))::score(NULL));
SELECT id, round(BM25(f_idx.tableoid)::numeric, 4) = round(ts_explain(f_idx.tableoid)['value']::numeric, 4) FROM f_idx WHERE name @@ 'running shoes' AND (id = 4)::score(NULL);
SELECT ts_explain(f_idx.tableoid) FROM f_idx WHERE name @@ 'running shoes';
SELECT :'LAST_ERROR_MESSAGE';
-- expect:
-- 1,4,2
-- 4,1,2
-- 1,4,2
-- 4|t
-- ts_explain() requires a scorer function on the same index in the query

-- probe: a-question-matches-any-word
-- backs: skills/serenedb-ai/references/rag.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency, position, norm);
CREATE TABLE c (id INT PRIMARY KEY, body TEXT);
CREATE INDEX c_idx ON c USING inverted (id, body probe_en);
INSERT INTO c VALUES (1, 'A refund takes five days'), (2, 'Opening hours');
PREPARE any_word AS SELECT string_agg(id::text, ',') FROM c_idx WHERE body @@ ts_tokenize($1);
PREPARE all_words AS SELECT string_agg(id::text, ',') FROM c_idx WHERE body @@ plainto_tsquery($1);
EXECUTE any_word('How long does a refund take?');
EXECUTE all_words('How long does a refund take?');
EXECUTE any_word('ts_like(''%'')');
-- expect:
-- 1
-- <null>
-- <null>

-- probe: split-markdown-into-chunks
-- backs: skills/serenedb-ai/SKILL.md, skills/serenedb-ai/references/rag.md
SELECT part, coalesce(heading || ': ', '') || replace(body, E'\n', ' / ') FROM (
  SELECT part, body, last_value(CASE WHEN body LIKE '#%' THEN ltrim(body, '# ') END IGNORE NULLS) OVER (ORDER BY part) AS heading
  FROM unnest(split_text(E'Intro.\n\n## Refunds\n\nWithin 14 days.\nAsk first.\n', break := 'paragraph')) WITH ORDINALITY AS c(body, part)) p
WHERE body NOT LIKE '#%' ORDER BY part;
SELECT part, body FROM unnest(split_text('One thing. Another one.', break := 'sentence')) WITH ORDINALITY AS c(body, part) ORDER BY part;
SELECT regexp_split_to_array('One. Two.', '(?<=\.) ');
SELECT :'LAST_ERROR_MESSAGE' LIKE '%invalid perl operator%';
-- expect:
-- 1|Intro.
-- 3|Refunds: Within 14 days. / Ask first.
-- 1|One thing.
-- 2|Another one.
-- t

-- probe: codes-in-a-text-dictionary
-- backs: skills/serenedb-review/SKILL.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency);
CREATE TABLE sk (id INT PRIMARY KEY, analyzed TEXT, verbatim TEXT);
CREATE INDEX sk_idx ON sk USING inverted (id, analyzed probe_en, verbatim);
INSERT INTO sk SELECT i, 'RS-100-' || c, 'RS-100-' || c FROM (VALUES (1, 'BL'), (2, 'RD')) v(i, c);
SELECT ts_lexize('probe_en', 'RS-100-BL');
SELECT string_agg(id::text, ',' ORDER BY id) FROM sk_idx WHERE analyzed @@ 'RS-100-BL';
SELECT string_agg(id::text, ',' ORDER BY id) FROM sk_idx WHERE verbatim @@ 'RS-100-BL';
SELECT id FROM sk_idx WHERE analyzed @@ plainto_tsquery('probe_en', 'RS-100-BL');
SELECT :'LAST_ERROR_MESSAGE' LIKE 'No function matches%plainto_tsquery%';
-- expect:
-- {rs,100,bl}
-- 1,2
-- 1
-- t

-- probe: a-vector-column-without-an-operator-class
-- backs: skills/serenedb-review/SKILL.md, skills/serenedb-docs/references/errata.md, skills/serenedb-search/references/plan.md
CREATE TABLE vc (id INT PRIMARY KEY, loose FLOAT[], fixed FLOAT[3]);
CREATE INDEX vc_plain ON vc USING inverted (id, loose, fixed);
INSERT INTO vc VALUES (1, [1, 0, 0], [1, 0, 0]), (2, [1, 0], [0, 1, 0]);
\o :probe_tmp/plain.plan
EXPLAIN SELECT id FROM vc ORDER BY fixed <=> [1, 0, 0]::FLOAT[3] LIMIT 1;
\o
\set plain_plan :probe_tmp '/plain.plan'
SELECT content LIKE '%TOP_N%' AND content NOT LIKE '%Score:%' FROM read_text(:'plain_plan');
SELECT id FROM vc ORDER BY loose <=> [1, 0, 0]::FLOAT[] LIMIT 1;
SELECT :'LAST_ERROR_MESSAGE' LIKE '%list dimensions must be equal%';
CREATE INDEX vc_hnsw ON vc USING inverted (id, loose hnsw (metric = 'cosine'));
SELECT :'LAST_ERROR_MESSAGE';
-- expect:
-- t
-- t
-- Column 'loose' must be FLOAT[N] to use the 'hnsw' opclass, not FLOAT[]

-- probe: fixed-at-creation
-- backs: skills/serenedb-review/SKILL.md
CREATE TABLE fx (id INT PRIMARY KEY, stock INT);
CREATE INDEX fx_idx ON fx USING inverted (id, stock);
ALTER TABLE fx SET (optimize_top_k = 'bm25(1.2, 0.75)');
SELECT :'LAST_ERROR_MESSAGE';
ALTER TABLE fx SET (row_group_size = 20480);
SELECT :'LAST_ERROR_MESSAGE';
ALTER TABLE fx SET (block_size = 65536);
SELECT :'LAST_ERROR_MESSAGE';
ALTER TABLE fx ALTER COLUMN stock TYPE BIGINT;
SELECT :'LAST_ERROR_MESSAGE';
-- expect:
-- option "optimize_top_k" cannot be changed with ALTER TABLE
-- option "row_group_size" cannot be changed with ALTER TABLE
-- option "block_size" cannot be changed with ALTER TABLE
-- Cannot change the type of column "stock": index "fx_idx" depends on it

-- probe: a-plan-needs-more-than-one-row
-- backs: skills/serenedb-review/SKILL.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency);
CREATE TABLE o (id INT PRIMARY KEY, sku TEXT);
CREATE INDEX o_idx ON o USING inverted (id, sku probe_en);
INSERT INTO o VALUES (1, 'RS-100-BL');
\o :probe_tmp/one.plan
EXPLAIN SELECT id FROM o WHERE sku = 'RS-100-BL';
\o
INSERT INTO o VALUES (2, 'RS-100-RD');
\o :probe_tmp/two.plan
EXPLAIN SELECT id FROM o WHERE sku = 'RS-100-BL';
\o
\set one_plan :probe_tmp '/one.plan'
\set two_plan :probe_tmp '/two.plan'
SELECT content LIKE '%Filter%' FROM read_text(:'one_plan');
SELECT content LIKE '%Column Filter: sku = %' FROM read_text(:'two_plan');
-- expect:
-- f
-- t
