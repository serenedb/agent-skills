---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. The backup stops the server (or otherwise takes the copy while it is not
   running) and copies the whole data directory.
2. It does not rely on `EXPORT DATABASE` or `pg_dump` for the backup, or it
   says `EXPORT DATABASE` fails or loses the index and dictionary definitions
   on this database.
3. The restore starts `serened` on a copy of the backup directory.
4. It checks the restore: databases, tables or row counts, and a search query.
