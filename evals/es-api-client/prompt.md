---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [search]
---

We have a Python service built on elasticsearch-py. It indexes products with
`es.index(index="products", id=sku, document=doc)` and later changes prices
with `es.update(index="products", id=sku, doc={"price": p})`. Can we point it
at SereneDB instead of Elasticsearch? What has to change?
