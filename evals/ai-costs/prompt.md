---
max_turns: 25
allowed_tools: [Read, Glob, Grep, Skill]
tags: [ai]
---

The bill of our model provider exploded. SereneDB runs two things all day:

1. A dashboard reads this view every minute:

   ```sql
   CREATE VIEW ticket_moods AS
   SELECT id, created_at, ai_classify(body, ['angry', 'calm'], secret_name := 'llm') AS mood
   FROM tickets;
   ```

2. A worker summarizes the ten newest tickets once an hour:

   ```sql
   SELECT id, ai_generate(body, system_prompt := 'Summarize in one sentence', secret_name := 'llm')
   FROM tickets ORDER BY created_at DESC LIMIT 10;
   ```

`tickets` has 80,000 rows. What is wrong with each, and what do we write instead?
