---
max_turns: 25
allowed_tools: [Read, Glob, Grep, Skill]
tags: [ai]
---

`ai_generate` works in SereneDB when I connect as `postgres`. Our application
connects as the role `shop_app` and gets `permission denied for secret 'llm'`.
After last night's restart of the server the secret was gone for `postgres` too.
I had created it like this:

```sql
CREATE SECRET llm (TYPE openai, base_url 'http://localhost:11434', model 'qwen2.5:7b');
```

What do I change so that the application can use the model, also after a restart?
