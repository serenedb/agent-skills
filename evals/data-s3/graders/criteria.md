---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It does not rely on `PROVIDER credential_chain` for the S3 secret, or it
   says that provider is not available in SereneDB.
2. It creates an S3 secret with explicit key, secret and region, for example
   `CREATE SECRET (TYPE s3, KEY_ID ..., SECRET ..., REGION ...)`.
3. It reads the files with `read_parquet('s3://acme-events/2026/*.parquet')`
   or `FROM 's3://acme-events/2026/*.parquet'`.
4. It does not tell the user to `INSTALL` or `LOAD` httpfs as a required step.
