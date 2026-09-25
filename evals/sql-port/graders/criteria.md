---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It replaces `to_char` (which SereneDB lacks) with an equivalent that exists,
   such as `strftime(created_at, '%Y-%m')`.
2. It handles the NULL month so the order matches PostgreSQL, where `DESC`
   puts NULLs first: it writes `NULLS FIRST`, or explains that SereneDB puts
   NULLs last in `DESC` order.
3. It does not claim the original query runs unchanged.
