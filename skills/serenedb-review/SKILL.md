---
name: serenedb-review
description: >-
  Reviews a SereneDB schema, its index definitions and the queries on them
  before a load or a release, and reports what to change with evidence.
  Covers the mistakes that raise no error in column types, dictionaries and
  vector indexes. Covers the load order and the plans of the queries.
  Use it when the user asks to review, audit or double-check a CREATE TABLE,
  a CREATE INDEX or search queries for SereneDB. Use it when the user asks
  what to fix before loading data or going live. Not for designing search
  from scratch (serenedb-search) or one slow query (serenedb-sql).
license: Apache-2.0
compatibility: The checks run in serenedb shell without a server, or in an empty database on a server.
---

# Reviewing a schema and its queries

Most mistakes in a SereneDB design raise no error. The table is created, the
load runs and the search returns something. So run the design first and judge
what it did. Look pages up with the serenedb-docs skill.

## 1. Run it before you judge it

1. Put the DDL and the queries into one file as the user wrote them.
2. Insert a few rows with different values in every column. With one row the
   plan can leave out a filter.
3. Add a value for each rule you doubt, such as a longer string or a number
   with more decimals.
4. Add `EXPLAIN` before each query and run the file:

   ```bash
   serenedb shell :memory: < review.sql
   ```

`serenedb shell` creates tables, dictionaries and inverted indexes and shows
their plans without a server. On a server, use an empty database. Roles and
server settings need the server.

**Never report that a statement fails unless you ran it or a rule below says
so.** The rules were run on a server, so state them as facts and name the rule
as your evidence. Mark every other finding you couldn't run as "not run", with
the statement that proves it.

## 2. Tables

- **`NUMERIC` without precision** is `DECIMAL(38,10)` and rounds the rest
  away. Declare precision and scale. `reference/sql/types/numeric.md`
- **`VARCHAR(n)` keeps longer values.** Add `CHECK (length(<col>) <= n)` when
  the limit matters. `reference/sql/types/text.md`
- **`FLOAT[]` takes vectors of any length**, and a search over mixed lengths
  fails. Declare `FLOAT[<n>]` with the model's size.
  `search/vector-search.md#column-types`
- **Every key costs load time.** Keep the primary, unique and foreign keys that
  the application or an `ON CONFLICT` relies on, and drop the rest.
  `analytics/performance/schema-and-indexes.md`
- **Some options are fixed at `CREATE TABLE`:** `optimize_top_k`,
  `row_group_size` and `block_size`. Ranked queries over many rows want
  `optimize_top_k`. Later it takes a new table and a copy of the rows.
  `reference/sql/statements/create-table.md#table-options`
- **A column can't change its type while an index uses it.** Later it takes
  `DROP INDEX`, the change and the index again.
  `search/visibility-and-maintenance.md#schema-changes-on-an-indexed-table`

## 3. Dictionaries and indexes

- **Ranked text needs `frequency` and `norm`** in its dictionary,
  `WITH (frequency, position, norm)`. Without `frequency`, BM25 gives every
  match of a word the same score. `reference/sql/functions/search/scoring.md#requirements`
- **Codes, SKUs and tags take no dictionary.** A text dictionary splits
  `RS-100-BL` into three words, so a search for it finds `RS-100-RD` too.
  Check: `ts_lexize('<dict>', '<a real code>')`.
  `search/index.md#operator-classes-and-fields`
- **A vector column needs `hnsw` or `ivf` with a metric** in the index. Without
  one `CREATE INDEX` succeeds, for `FLOAT[]` too, and every nearest neighbour
  query reads all rows. With one, the column must be `FLOAT[<n>]`.
  `search/vector-search.md#creating-a-vector-index`
- **The metric must match the operator of the queries:** `cosine` with `<=>`,
  `l2` with `<->`. `reference/sql/functions/vector.md#choosing-a-metric`

## 4. Queries

Read the plans with the plan reference of the serenedb-search skill.

- **A ranked query needs a `LIMIT`.** Without one it sorts and returns every
  match: the plan has an `ORDER_BY` and no `Top:`.
  `search/relevance.md#top-k-queries-and-wand-pruning`
- **A nearest neighbour query has one shape that the index serves:**
  `ORDER BY <distance> LIMIT k` over one table, with a constant, a parameter or
  an `ai_embed` call as the query vector. Cast a parameter to `FLOAT[<n>]`,
  since drivers such as psycopg send a list as `DOUBLE[]`. A join, a second sort
  key or `1 - distance` makes it read every row, and the plan has a `TOP_N`.
  `reference/sql/functions/vector.md`
- **`=` on a column with a dictionary** compares the whole text and reads the
  column: the plan has a `Column Filter`. Search it with `@@`.
  `search/full-text-search.md#inspecting-the-query-plan`
- **Search-box text goes through `plainto_tsquery($1)`.** It takes one
  argument, and the column's dictionary applies by itself.
  `reference/sql/functions/search/full-text.md#plainto_tsquery`
- **More rules** that fail without an error are in section 2 of the
  serenedb-search skill and in section 2 of the serenedb-sql skill.

## 5. The load

- **Many transactions: load first**, then add the keys with `ALTER TABLE`, then
  create the index. Keys and an index slow every transaction.
  `search/visibility-and-maintenance.md#performance`
- **One large `COPY`: create the keys and the index first.** Adding them
  afterwards took several times longer than the whole load with them in place,
  although `analytics/performance/schema-and-indexes.md` says the opposite.
- **Fewer and larger transactions** load faster in both cases. Time both orders
  on a sample before the real load.

## 6. Report

Give one row per finding, the costliest first:

| Finding | Evidence | Change |
|---|---|---|
| what is wrong and what it does to the user | the output or plan line you saw, the rule, or "not run" with the statement | the corrected line |

- Put first what is expensive to change after the load: types, table options
  and keys. An index can be dropped and created again with another dictionary.
- Say which rules you checked and found in order.
- End with the corrected DDL and queries, and run them once more.

The DDL of a table with a code, ranked text and a vector has this shape, and
its three queries follow:

```sql
CREATE TABLE <table> (id BIGINT PRIMARY KEY, <code> TEXT, <text> TEXT, <price> DECIMAL(12, 2), <vector> FLOAT[<n>])
  WITH (optimize_top_k = 'bm25(1.2, 0.75)');
CREATE TEXT SEARCH DICTIONARY <dict> AS split_text(case := 'lower') WITH (frequency, position, norm);
CREATE INDEX <index> ON <table>
  USING inverted (id, <code>, <text> <dict>, <vector> hnsw (metric = 'cosine'));
```

```sql
SELECT id FROM <index> WHERE <text> @@ plainto_tsquery($1) ORDER BY BM25(<index>.tableoid) DESC LIMIT 20;
SELECT id FROM <table> WHERE <code> = $1;
SELECT id FROM <table> ORDER BY <vector> <=> $1::FLOAT[<n>] LIMIT 10;
```
