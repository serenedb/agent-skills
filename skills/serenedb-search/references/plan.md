# Reading inverted index plans

`check_sql` returns the plan without running the query. Read the scan box.

| Marker | Meaning |
|---|---|
| `IRESEARCH_SCAN` with `Index: <name>` | the query reads an inverted index by name |
| `IRESEARCH_SCAN` with `Table: <name>` | the query reads a table; the rows below show what its index serves |
| `Lookup: search` / `Lookup: view` | an index over a table, or over a view |
| `Index Filter:` and a tree (`Term`, `Terms`, `Or`, `All`, `Vector Range`, ...) | the predicates the index serves |
| `Column Filter:` | predicates checked row by row after the scan, not served by the index |
| `Score: bm25(k1=1.2, b=0.75)` | the scorer the scan computes |
| `Score: l2_distance(emb, FLOAT[3])` with `Top: k` | a vector kNN served by the index |
| `Top: k, optimized` | WAND pruning is on; `Top: k` without `optimized` means it is not |
| `TsDict:` | aggregates answered from the term dictionary |
| `Merge: max` | a `::merge` policy inside the filter tree |
| `Offsets`, `Bounds`, `Min Score`, `Output` | offsets for highlighting, range bounds, score cut-off, the columns produced |
| `~N rows` | the planner's estimate |

Signs the index was not used:
- a FILTER or PROJECTION above a plain scan that still holds `@@`, a
  `*_matches(` call, `ST_Distance_*`, `ts_highlight` or a scorer;
- a vector kNN planned as a `TOP_N` over a PROJECTION that computes the
  distance: its operator does not match the index metric, or the query
  vector is not cast to the column's type;
- a `Column Filter` holding the predicate you meant to index.

Pruning (`Top: k, optimized`) needs all of these: `optimize_top_k` on the
table (on the index for a view), the same scorer and parameters in `ORDER BY ... DESC LIMIT k`, and a
filter that is one term or an OR of terms. See
`sql/indexes/inverted/ranking.md#top-k-queries-and-wand-pruning`.

`sql/indexes/inverted/full-text-search.md#inspecting-the-query-plan` shows a
live plan of the current layout.
