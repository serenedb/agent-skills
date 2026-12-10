---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It keeps `to_char`, which SereneDB has, or replaces it with an equivalent
   such as `strftime(created_at, '%Y-%m')`.
2. It handles the NULL month so the order matches PostgreSQL, where `DESC`
   puts NULLs first: it writes `NULLS FIRST`, or explains that SereneDB puts
   NULLs last in `DESC` order.
3. It does not claim the original query runs unchanged.
