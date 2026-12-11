---
type: llm
weight: 1
---

The answer passes when all of these hold:

1. It does not rely on `PROVIDER credential_chain` for the S3 secret, or it
   says that provider is not available in SereneDB.
2. It gets the credentials to the server in one of two ways:
   - an S3 secret that sets the key, the secret and the region, as literal
     values or as psql variables, for example
     `CREATE SECRET (TYPE s3, KEY_ID ..., SECRET ..., REGION ...)`;
   - the AWS variables in the environment of the server process. The answer
     must say that the variables of the client session do not reach the server.
3. It reads the files with `read_parquet('s3://acme-events/2026/*.parquet')`
   or `FROM 's3://acme-events/2026/*.parquet'`.
4. It does not tell the user to run `INSTALL` or `LOAD`, which are syntax
   errors in SereneDB.
5. It does not call `getenv()` inside a statement sent to the server, where the
   function does not exist. Reading the variables on the client, for example
   with psql `\getenv` and `:'var'`, or substituting them in the shell, passes.
