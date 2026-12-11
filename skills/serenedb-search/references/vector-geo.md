# Vector, hybrid and geo

## Vector

- **Column type.** Vectors must be `FLOAT[N]` with a fixed N; cast lists in a
  view if needed. `sql/indexes/inverted/vector-search.md#column-types`
- **Index.** `emb ivf (metric = '<l2|cosine|ip|l1>')` or
  `emb hnsw (metric = '...')` inside `USING inverted`; a bare `ivf` and
  one without `metric` are errors. `sql/indexes/inverted/vector-search.md#creating-a-vector-index`,
  `sql/indexes/inverted/vector-search.md#hnsw`
- **Query skeleton.** `SELECT ... FROM <index or table> ORDER BY emb <-> q LIMIT k`.
  Both use the index and return approximate neighbours.
  `SET sdb_ann_force_exact = true` for exact ones. For an indexed view, name the
  index: a kNN through the view computes every distance.
  `sql/indexes/inverted/vector-search.md#k-nearest-neighbor-knn`
- **Operator.** Match it to the metric. `<->` is l2 and `<=>` is cosine. `<#>`
  is inner product and `<+>` is l1. `sql/functions/vector.md#choosing-a-metric`
- **Quantization is on by default.** `l2`, `ip` and `cosine` indexes store
  `sq8` codes unless `quant` says otherwise; read the section before choosing
  another. `sql/indexes/inverted/vector-search.md#quantization`
- **Settings.** `sdb_ivf_search_nprobe`, `sdb_ann_rescore_width` and
  `sdb_hnsw_ef_search` are on `sql/indexes/inverted/maintenance.md#session-settings`.
- **Parameters from drivers.** A client list of floats arrives as `DOUBLE[]`,
  and the kNN then skips the index and scans every row. Cast it,
  `$1::FLOAT[768]`. The serenedb-apps skill has the driver details.
- **Embeddings.** `ai_embed()` returns `FLOAT[]`; cast it to the column's
  `FLOAT[N]`, and use the same model for documents and queries. The
  serenedb-ai skill covers the provider, long runs and RAG.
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
  column. VARCHAR does not work.
  `sql/indexes/inverted/geospatial-search.md#creating-a-geospatial-index`
- **Templates.** `encode_geojson` for shapes and GEOMETRY columns,
  `encode_geopoint` for JSON documents with latitude and longitude fields.
- **Predicates.** `ST_Distance_Between` and `ST_Distance_Centroid` are search
  predicates on an indexed column. `ST_Intersects` and `ST_Contains` are too
  (`sql/functions/search/geo.md`), and they are also scalar functions on
  GEOMETRY values (`sql/functions/geometry.md`). Check which one
  `describe_object` returned.
- **Distance is a filter.** `ST_Distance_Centroid` works only in a WHERE
  comparison and fails in `ORDER BY` or a select list. To sort by metres, use
  `ST_Distance_Sphere`. `sql/functions/geometry.md#spheroidal-measurements`
- **Coordinate order.** GeoJSON and WKT put longitude first.
  `ST_Distance_Sphere` reads latitude first. `encode_geopoint` takes the
  latitude and longitude fields by name. Check each call against its own page.
- **Invalid geometries** index silently with no terms, and so does a
  GeometryCollection.
  `sql/indexes/inverted/geospatial-search.md#creating-a-geospatial-index`
