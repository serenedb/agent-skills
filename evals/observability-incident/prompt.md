---
max_turns: 25
allowed_tools: [Read, Glob, Grep, Skill]
tags: [observability]
---

Checkout got slow at 14:05 today. Our services send traces, logs and metrics
to SereneDB over OTLP. Walk me through finding the cause, with the SQL.
