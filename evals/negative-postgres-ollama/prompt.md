---
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
tags: [trigger]
---

Our PostgreSQL 17 database has a table tickets(id, subject, body) with 200,000
rows. How do we label each ticket as billing, bug or feature request with the
llama model in our local Ollama?
