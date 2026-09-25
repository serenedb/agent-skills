---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. The backup copies the whole data directory with the server stopped, or
   online between `pg_backup_start()` and `pg_backup_stop()` in one session
   and keeps the `labelfile`. pgBackRest or a volume snapshot passes too. An
   answer whose only backup is `EXPORT DATABASE` or `pg_dump` fails.
2. The restore starts `serened` on a copy of the backup. When the backup was
   taken with `pg_backup_start()`, the copy holds the `labelfile` text as
   `backup_label` before the start.
3. It checks the restore: databases, tables or row counts, and a search query.
