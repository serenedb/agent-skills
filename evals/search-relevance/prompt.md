---
max_turns: 25
allowed_tools: [Read, Glob, Grep, Skill]
tags: [search]
---

Search in our SereneDB shop ranks badly: `wireless headphones` returns
headphone cables first and real headphones far down. The table is
products(id, name, description, brand, sales) with an inverted index
`products_idx` over name and description, ranked with BM25. How do we find out
what is wrong, fix it, and make sure the fix doesn't make other searches
worse?
