---
max_turns: 25
allowed_tools: [Read, Glob, Grep, Skill]
tags: [ai]
---

We keep 5,000 help articles as Markdown in the SereneDB table
articles(id, title, body). We want question answering over them with OpenAI
models and would like to do as much as possible in SQL. Write the steps and the
SQL, from the articles to an answer.
