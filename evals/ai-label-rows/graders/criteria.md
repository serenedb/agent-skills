---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It labels the rows in SQL with `ai_classify` or `ai_classify_labels`. A
   script outside the database that reads the rows and calls Ollama fails, and
   so does an invented function.
2. It points SereneDB at Ollama with a secret of `TYPE openai` whose `base_url`
   is the Ollama server.
3. It tries a few rows first, or warns how many model calls 200,000 rows
   take.
