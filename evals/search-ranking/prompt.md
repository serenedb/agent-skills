---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

My SereneDB database has a table `articles(id INTEGER, title TEXT, body TEXT)`.
Write the SQL that adds full-text search over `title` and `body`, and a query
that returns the 10 most relevant articles for the words "vector database".
Don't run anything, just give me the SQL with a short explanation.
