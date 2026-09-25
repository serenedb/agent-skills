---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

I have the `serenedb` binary and no server. Give me the commands that turn
`/data/people.csv`, whose first line holds the column names, into
`/data/people.tsv` for a colleague who opens it in a spreadsheet, and into the
Parquet file `/data/people.pq`.
