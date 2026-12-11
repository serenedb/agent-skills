-- Server behaviour the data and query skills state.

-- probe: psql-getenv-into-create-secret
-- backs: skills/serenedb-data/SKILL.md, skills/serenedb-query/SKILL.md
\getenv key_id PROBE_KEY_ID
\getenv secret PROBE_SECRET
\o /dev/null
CREATE SECRET probe_env (TYPE s3, KEY_ID :'key_id', SECRET :'secret', REGION 'us-east-1');
\o
SELECT secret_string LIKE '%key_id=AKIAPROBE%' AND secret_string LIKE '%secret=redacted%' AND secret_string NOT LIKE '%probe-secret%' FROM sdb_secrets() WHERE name = 'probe_env';
\o /dev/null
DROP SECRET probe_env;
\o
-- expect:
-- t

-- probe: no-getenv-on-server
-- backs: skills/serenedb-data/SKILL.md, skills/serenedb-query/SKILL.md
SELECT getenv('HOME');
SELECT :'LAST_ERROR_MESSAGE' LIKE 'Scalar Function with name getenv does not exist%';
-- expect:
-- t

-- probe: no-s3-credential-chain
-- backs: skills/serenedb-data/SKILL.md, skills/serenedb-files/SKILL.md
CREATE SECRET probe_chain (TYPE s3, PROVIDER credential_chain);
SELECT :'LAST_ERROR_MESSAGE' LIKE 'Secret provider "credential_chain" not found for type "s3"%';
-- expect:
-- t

-- probe: azure-credential-chain
-- backs: skills/serenedb-data/SKILL.md
\o /dev/null
CREATE SECRET probe_azure (TYPE azure, PROVIDER credential_chain, ACCOUNT_NAME 'probe');
\o
SELECT provider FROM sdb_secrets() WHERE name = 'probe_azure';
\o /dev/null
DROP SECRET probe_azure;
\o
-- expect:
-- credential_chain

-- probe: attach-needs-a-type-and-server-options-are-fixed
-- backs: skills/serenedb-data/SKILL.md
ATTACH 'host=127.0.0.1 port=1 dbname=postgres' AS probe_untyped;
SELECT :'LAST_ERROR_MESSAGE' LIKE '%DuckDB database files are not supported%';
CREATE SERVER probe_srv FOREIGN DATA WRAPPER postgres_fdw OPTIONS (host '127.0.0.1', port 1);
SELECT :'LAST_ERROR_MESSAGE' LIKE 'syntax error at or near "1"%';
CREATE SERVER probe_srv FOREIGN DATA WRAPPER postgres_fdw OPTIONS (host '127.0.0.1', port '1', dbname 'postgres');
SELECT :'LAST_ERROR_MESSAGE' LIKE 'Unable to connect to Postgres%', (SELECT count(*) FROM pg_foreign_server WHERE srvname = 'probe_srv');
ALTER SERVER probe_srv OPTIONS (SET port '2');
SELECT :'LAST_ERROR_MESSAGE' LIKE 'syntax error at or near "OPTIONS"%';
-- expect:
-- t
-- t
-- t|0
-- t

-- probe: urls-need-a-server-file-role
-- backs: skills/serenedb-data/SKILL.md
DROP ROLE IF EXISTS probe_url;
CREATE ROLE probe_url;
SET ROLE probe_url;
SELECT * FROM read_text('https://127.0.0.1:1/x');
SELECT :'LAST_ERROR_MESSAGE' LIKE 'permission denied to access%';
RESET ROLE;
DROP ROLE probe_url;
-- expect:
-- t

-- probe: install-refused
-- backs: skills/serenedb-data/SKILL.md, skills/serenedb-files/SKILL.md
INSTALL excel;
SELECT :'LAST_ERROR_MESSAGE' LIKE 'syntax error at or near "excel"%';
LOAD httpfs;
SELECT :'LAST_ERROR_MESSAGE' LIKE 'syntax error at or near "httpfs"%';
-- expect:
-- t
-- t

-- probe: copy-csv-has-no-header
-- backs: skills/serenedb-data/SKILL.md, skills/serenedb-files/SKILL.md
\set noheader :probe_tmp '/noheader.csv'
\set header :probe_tmp '/header.csv'
COPY (SELECT 1 AS a) TO :'noheader';
SELECT content FROM read_text(:'noheader');
COPY (SELECT 1 AS a) TO :'header' (HEADER);
SELECT content FROM read_text(:'header');
-- expect:
-- 1
--
-- a
-- 1
--

-- probe: json-arrow-takes-keys
-- backs: skills/serenedb-data/SKILL.md, skills/serenedb-sql/SKILL.md, skills/serenedb-sql/references/semantics.md
SELECT '{"a":{"b":1}}'::JSON -> 'a' ->> 'b', ('{"a":{"b":1}}'::JSON -> '$.a.b') IS NULL, json_extract('{"a":{"b":1}}', '$.a.b');
-- expect:
-- 1|t|1

-- probe: export-database-and-search-indexes
-- backs: skills/serenedb-ops/SKILL.md, skills/serenedb-data/SKILL.md
CREATE TEXT SEARCH DICTIONARY probe_en AS split_text(case := 'lower') WITH (frequency);
CREATE TABLE ex (id INT PRIMARY KEY, body TEXT, emb FLOAT[3]);
CREATE INDEX ex_idx ON ex USING inverted (id, body probe_en, emb hnsw (metric = 'cosine'));
INSERT INTO ex VALUES (1, 'Hello world', [1, 0, 0]), (2, 'bye', [0, 1, 0]);
\set export_dir :probe_tmp '/export'
\set export_schema :probe_tmp '/export/schema.sql'
EXPORT DATABASE :'export_dir';
SELECT content LIKE '%CREATE TEXT SEARCH DICTIONARY public.probe_en%' AND content LIKE '%metric = ''cosine''%' FROM read_text(:'export_schema');
DROP DATABASE IF EXISTS probe_import;
CREATE DATABASE probe_import;
\c probe_import
IMPORT DATABASE :'export_dir';
SELECT string_agg(id::text, ',') FROM ex_idx WHERE body @@ 'hello';
\c postgres
DROP DATABASE probe_import;
-- expect:
-- t
-- 1
