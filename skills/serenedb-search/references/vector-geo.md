# Vector, hybrid and geo

## Vector

- **Column type.** Vectors must be `FLOAT[N]` with a fixed N; cast lists in a
  view if needed. `sql/indexes/inverted/vector-search.md#column-types`
- **Index.** `emb ivf (metric = '<l2|cosine|ip|l1>')` or
  `emb hnsw (metric = '...')` inside `USING inverted`; a bare `ivf` is an
  error. `sql/indexes/inverted/vector-search.md#creating-a-vector-index`,
  `sql/indexes/inverted/vector-search.md#hnsw`
- **Query the index relation.** `SELECT ... FROM <index> ORDER BY emb <-> q LIMIT k`.
  The same query on the base table returns exact results from a full scan.
- **Operator.** Match it to the metric: `<->` l2, `<=>` cosine, `<#>` inner
  product, `<+>` l1. DuckDB's `array_distance` family does not use the index.
  `sql/functions/vector.md#operators-metrics-and-the-ivf-index`
- **Quantization is on by default.** `l2`, `ip` and `cosine` indexes store
  `sq8` codes unless `quant` says otherwise; read the section before choosing
  another. `sql/indexes/inverted/vector-search.md#quantization`
- **Settings.** `sdb_ivf_search_nprobe`, `sdb_rerank_factor` and
  `sdb_hnsw_ef_search` are on `sql/indexes/inverted/maintenance.md#session-settings`.
  On an HNSW index with `quant = 'none'`, `sdb_hnsw_ef_search` (64 by
  default) also caps the rows a query returns, so raise it above the `LIMIT`.
- **Parameters from drivers.** A client list of floats arrives as `DOUBLE[]`:
  cast it, `$1::FLOAT[768]`. The serenedb-apps skill has the driver details.
- **Embeddings.** `ai_embed()` returns `FLOAT[]`; cast it to the column's
  `FLOAT[N]`, and use the same model for documents and queries.
  `sql/functions/ai.md`

## Hybrid

- **Filtered ANN** (a text predicate and a vector ORDER BY in one scan):
  `sql/indexes/inverted/hybrid-search.md#filtered-ann`.
- **Score fusion** of separate text and vector rankings:
  `sql/indexes/inverted/hybrid-search.md#score-fusion` and
  `cookbook/search/reciprocal-rank-fusion.md`. Rank each branch by its own
  order: BM25 descending, distance ascending.

## Geo

- **Columns.** A geo index needs a JSON (GeoJSON) or `GEOMETRY('OGC:CRS84')`
  column, not VARCHAR.
  `sql/indexes/inverted/geospatial-search.md#creating-a-geospatial-index`
- **Templates.** `encode_geojson` for shapes and GEOMETRY columns,
  `encode_geopoint` for JSON documents with latitude and longitude fields.
- **Predicates.** `ST_Intersects`, `ST_Contains`, `ST_Distance_Between` and
  `ST_Distance_Centroid` on an index are search predicates
  (`sql/functions/search/geo.md`). The same names on GEOMETRY values are
  scalar functions (`sql/functions/geometry.md`). Check which one
  `describe_object` returned.
- **Coordinate order.** It differs between GeoJSON, the `encode_geopoint`
  options and the scalar geometry functions. Check each call against its own
  page.
- **Invalid geometries** index silently with no terms.
