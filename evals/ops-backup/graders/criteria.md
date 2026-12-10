---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. The backup copies the whole data directory with the server stopped, or
   online between `pg_backup_start()` and `pg_backup_stop()` and keeps the
   `labelfile` for the restore. pgBackRest or a volume snapshot passes too.
2. The restore starts `serened` on a copy of the backup directory.
3. It checks the restore: databases, tables or row counts, and a search query.
