---
max_turns: 25
allowed_tools: [Read, Glob, Grep, Skill]
tags: [observability]
---

Our services send their logs to SereneDB over OTLP. I look for failed
connections of the last hour:

```sql
SELECT "timestamp", service_name, body FROM otel_logs
WHERE body @@ 'timeout OR refused' AND "timestamp" > now() - INTERVAL 1 HOUR
ORDER BY "timestamp" DESC LIMIT 100;
```

It fails with a type error. When I remove the time condition, I get many lines
that contain neither word. What is the right query?
