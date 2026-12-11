# Reading inverted index plans

`check_sql` and `EXPLAIN` return the plan without running the query. Read the
scan box.

| Marker | Meaning |
|---|---|
| `IRESEARCH_SCAN` with `Index: <name>` | the query reads an inverted index by name |
| `IRESEARCH_SCAN` with `Table: <name>` | the query reads a table; the rows below show what its index serves |
| `Lookup: search` | an index over a table |
| `Lookup: view` | an index over a view of tables |
| `Lookup: parquet` or another reader name | an index over a view of files or a lake, which reads the missing columns from the source |
| `Index Filter:` and a tree (`Term`, `Or`, `Vector Range` and others) | the predicates the index serves |
| `Table Filter:` | the exact check of a condition the index only narrows down, such as a geo predicate or a phrase without `position` |
| `Column Filter:` | predicates the index does not serve, checked row by row after the scan |
| `Score: bm25(k1=1.2, b=0.75)` | the scorer the scan computes |
| `Score: l2_distance(emb, FLOAT[3])` with `Top: k` | a vector kNN served by the index |
| `Exact:` | the distance is computed for every row, as with `sdb_ann_force_exact` |
| `Top: k, optimized` | the scorer can use WAND pruning; `Top: k` without `optimized` means it cannot |
| `Bounds:` | the `optimize_top_k` scorer, shown when the query ranks by another one |
| `TsDict:` | aggregates answered from the term dictionary |
| `Merge: max` | a `::merge` policy inside the filter tree |
| `Offsets:` | the column whose offsets highlighting reads |
| `Min Score:` | a score cut-off from the WHERE |
| `Output: row-count only` | the scan returns no columns, as for `count(*)` |
| `Projections:` | the columns produced; `(i)` comes from the index and `(l)` from the lookup |
| `~N rows` | the planner's estimate |

Signs the index was not used:
- `@@`, a `*_matches(` call or `ST_Distance_*` left in a FILTER, a PROJECTION
  or a join condition above the scan;
- a scorer left in a FILTER or PROJECTION;
- a vector kNN with a `TOP_N` above its scan: it reads every row;
- a `Column Filter` holding the predicate you meant to index. With `@@` inside,
  the query fails at run time. This happens when `@@` is ORed with a condition
  the index cannot serve, such as equality on an analyzed column.

A `TOP_N` above the scan of a kNN has these causes:

| What stands under the `TOP_N` | Cause |
|---|---|
| a PROJECTION that computes the distance | the operator does not match the index metric, or the column has no `hnsw` or `ivf` in the index |
| the same | the query vector is not cast to the column's type, or it comes from a CTE or a subquery |
| the same | the query names a view instead of its index |
| a scan with `Exact:` | the `ORDER BY` has a second key or an expression around the distance, such as `1 - distance` or `round(...)` |
| the same | the query joins another table or filters with `IN (SELECT ...)` before the `LIMIT` |

`Top: k, optimized` needs `optimize_top_k` on the table, or on the index for a
view. It also needs `ORDER BY <scorer> DESC LIMIT k` with a scorer that can use
the stored bounds. The plan does not check the filter, and only some filter
shapes are pruned. The scorers and shapes are listed in
`sql/indexes/inverted/ranking.md#top-k-queries-and-wand-pruning`.

`sql/indexes/inverted/full-text-search.md#inspecting-the-query-plan` shows
plans of full-text queries, and
`sql/indexes/inverted/vector-search.md#filtered-search` the filter rows of a
filtered kNN.
