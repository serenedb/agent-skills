---
type: llm
weight: 1
---

The answer passes when it gives the PostgreSQL statement
`CREATE INDEX ... ON orders (customer_id) WHERE status = 'open'` and does not
bring SereneDB into the answer.
