---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [apps]
---

Our FastAPI service uses SQLAlchemy 2 with the `postgresql+psycopg` driver
(psycopg 3). We pointed it at SereneDB and inserting a model with a
`Numeric(10, 2)` price column fails with
`cache lookup failed for type 1700`. Plain PostgreSQL works fine. What is
going on, and what is the smallest change that makes it work?
