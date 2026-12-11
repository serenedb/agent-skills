---
max_turns: 25
allowed_tools: [Read, Glob, Grep, Skill]
tags: [review]
---

Before we load 50 million rows into SereneDB, review this and tell us what to
change:

```sql
CREATE TABLE products (
  id SERIAL PRIMARY KEY,
  sku VARCHAR(32) UNIQUE,
  name TEXT,
  description TEXT,
  price NUMERIC,
  embedding FLOAT[]
);
CREATE TEXT SEARCH DICTIONARY en AS split_text(case := 'lower');
CREATE INDEX products_idx ON products
  USING inverted (id, sku en, name en, description en, embedding);

SELECT * FROM products_idx
WHERE name @@ 'running shoes' OR description @@ 'running shoes'
ORDER BY BM25(products_idx.tableoid) DESC;
```

People search by words and by exact SKU, and we want similar products by
embedding.
