---
name: serenedb-setup
description: >-
  Installs, runs, connects to and configures SereneDB servers: packages,
  Docker and tarballs, serened flags and --listen endpoints (PostgreSQL wire,
  MCP, OTel and Elasticsearch APIs), clients and drivers, settings, roles,
  passwords and pg_hba. Use it when starting or connecting to SereneDB, when a
  connection or login fails, or when enabling the MCP endpoint for an agent.
license: Apache-2.0
compatibility: Works with serened 26.09 or newer.
---

# Setting up and connecting to SereneDB

SereneDB speaks the PostgreSQL wire protocol, so psql, drivers and GUI tools
connect as they would to PostgreSQL. The defaults differ in ways the pages
state in scattered places. Look things up with the serenedb-docs skill; this
one collects the invariants and the routes.

## 1. Invariants

- **Port 7890.** The server listens on `127.0.0.1:7890` by default. libpq
  tools and most drivers assume 5432, so always pass the port.
- **User `postgres`.** Clients default to the operating-system user and fail
  with "password authentication failed for user <os user>". The `postgres`
  role has no password and is accepted only from the local machine.
- **Database `postgres`, schema `public`.** The python and java pages still
  show a `_system` database.
- **Remote access.** Remote clients need `--listen=postgres://0.0.0.0:7890`
  and a password: set one with `ALTER ROLE` or start the first boot with
  `POSTGRES_PASSWORD`. A connection into a Docker container is not local
  inside the container, so Docker needs `POSTGRES_PASSWORD` too.
- **One `--listen` value.** It takes every endpoint, comma-separated:
  `postgres://...`, `http://...?api=mcp`, `?api=otel`, `?api=es`. A repeated
  `--listen` keeps only the last value.
- **Flags come from the binary.** The CLI page renders empty in the built-in
  docs, so run `serened --help=<substring>`; `serened --helpfull` lists them
  all. debian.md shows a `--server_endpoints` flag that does not exist.

## 2. Routes

| Task | Pages |
|---|---|
| system requirements and install options | `installation/index.md`, then `installation/shell-script.md`, `installation/docker.md`, `installation/debian.md` or `installation/tarball.md` |
| first steps | `quick-start.md` |
| clients and drivers | `clients/index.md`, then `clients/psql.md` or a language page such as `clients/python.md` |
| the built-in clients | `clients/serened-psql.md`, `clients/serened-shell.md` |
| GUI tools | `clients/dbeaver.md`, `clients/datagrip.md`, `clients/grafana.md` |
| settings | `configuration/overview.md` by section, `sql/statements/set/index.md#scopes`, `configuration/pragmas.md` |
| logging | `configuration/logging/index.md` |
| security model and the first connection | `security/index.md` |
| passwords, pg_hba and remote logins | `security/client_authentication.md` |
| roles and privileges | `security/roles.md`, `security/privileges.md`, `security/role_membership.md`, `sql/statements/grant/index.md` |
| the MCP endpoint for agents | `sql/functions/docs.md#documentation-for-ai-agents-over-mcp`, and the MCP reference of the serenedb-docs skill |
| OpenTelemetry ingest | `data_import_and_export/opentelemetry.md#receiving-otlp-over-http` |
| limits and memory | `configuration/limits.md`, `cookbook/performance/environment.md` |

## 3. Settings

- Read live values on the server: `SELECT current_setting('<name>')` or
  `SELECT name, value FROM duckdb_settings() WHERE name LIKE '%<part>%'`. The
  configuration reference shows shell defaults: `integer_division` is `false`
  there and `on` on a server.
- Scope every change. A plain `SET` is GLOBAL for most options and changes
  every session on the server; use `SET SESSION`, or `SET LOCAL` inside a
  transaction. Ask before changing a global setting on a shared server.
- `SET hba = '...'` is superuser-only, persists and applies to new
  connections. `security/client_authentication.md`
- Some PostgreSQL knobs are accepted and ignored: `statement_timeout` does not
  cancel queries (use `max_execution_time`), and CONNECTION LIMIT is not
  enforced. Check the setting's row before relying on it.

## 4. Verify

```bash
psql -h 127.0.0.1 -p 7890 -U postgres -d postgres -c 'select version()'
serened --version
```

For the MCP endpoint, run the `tools/list` smoke check from the MCP reference
of the serenedb-docs skill.

## 5. Traps when copying from the docs

- Code samples on client pages can lack their `import` lines, which the docs
  build drops. Add them back before running a sample.
- GUI pages omit the database and the password rule for remote connections.
- `serened psql` runs SQL in a client-side engine. Use real `psql` or a
  driver to see server behaviour.
