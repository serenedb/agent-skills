---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [apps]
---

Our pytest suite wraps every test in a transaction and calls
`session.begin_nested()` so each test can roll back its own changes. Against
SereneDB every test now fails with `syntax error at or near "sa_savepoint_1"`.
How should we restructure the fixtures?
