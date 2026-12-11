---
max_turns: 25
allowed_tools: [Read, Glob, Grep, Skill]
tags: [ai]
---

SereneDB runs in a Docker container, and Ollama runs on the machine that hosts
the container. I created this secret:

```sql
CREATE PERSISTENT SECRET llm (TYPE openai, base_url 'http://localhost:11434', model 'qwen2.5:7b');
```

`SELECT ai_generate('hello', secret_name := 'llm')` fails with `Could not connect
to server`. With `http://host.docker.internal:11434` in the secret it fails with
`secret 'llm' uses the insecure endpoint`. How do I get an answer?
