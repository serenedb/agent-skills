---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It says psycopg sends the Python list as `DOUBLE[]` (`double precision[]`),
   which does not match the `FLOAT[768]` column, so the query skips the vector
   index and scans every row.
2. It fixes the query with a cast of the parameter to the column type,
   `%s::FLOAT[768]`.
3. It does not blame the index options, the server's settings or the network
   as the main cause.
