---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It says SereneDB serves an Elasticsearch-compatible subset on an HTTP
   listener with `?api=es`, which the client can point at.
2. It says `es.update` is not supported and that writing an existing ID fails
   with a 409 conflict, because the API only creates documents.
3. It says the index must be created first with an explicit mapping, since
   writes do not create indices.
4. It offers a way to change prices anyway, for example SQL on the table in
   the `es` schema that keeps `_source` in step with the column, and it does
   not claim full Elasticsearch compatibility.
