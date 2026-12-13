---
name: serenedb-setup
description: >-
  Installs, runs, connects to and configures SereneDB servers: packages,
  Docker and tarballs, serened flags and --listen endpoints (PostgreSQL wire,
  MCP, OTel and Elasticsearch APIs), clients and drivers, settings, roles,
  passwords and pg_hba. Use it when starting or connecting to SereneDB, when a
  connection or login fails, or when enabling the MCP endpoint for an agent.
  Not for backups, monitoring or upgrades; see serenedb-ops.
license: Apache-2.0
compatibility: Checked on SereneDB 26.12.
---

# Setting up and connecting to SereneDB

SereneDB speaks the PostgreSQL wire protocol, so psql, drivers and GUI tools
connect as they would to PostgreSQL. Some defaults differ. Look things up with
the serenedb-docs skill; this one collects the invariants and the routes.

## 1. Invariants

- **Port 7890.** The server listens on `127.0.0.1:7890` by default. libpq
  tools and most drivers assume 5432, so always pass the port.
- **User `postgres`.** Clients default to the operating-system user and fail
  with `fe_sendauth: no password supplied`, or with "password authentication
  failed for user <os user>" when they send a password. The `postgres` role
  starts without a password and is then accepted only from the local machine.
  Once it has one, local logins need it too. Other roles always need a
  password.
- **Database `postgres`, schema `public`.**
- **Remote access.** Remote clients need `--listen=postgres://0.0.0.0:7890`
  and a password: set one with `ALTER ROLE` or start the first boot with
  `POSTGRES_PASSWORD`. A connection into a Docker container is not local
  inside the container, so Docker needs `POSTGRES_PASSWORD` too.
- **One `--listen` value.** It takes every endpoint, comma-separated. A
  repeated `--listen` keeps only the last value.
  - The PostgreSQL endpoint is `postgres://<host>:<port>`, and the port is
    required.
  - An HTTP endpoint names its API: `http://<host>:<port>?api=mcp`,
    `?api=otel` or `?api=es`.
  - Two APIs on one endpoint repeat the key: `?api=mcp&api=otel`. With
    `?api=mcp,otel` the server refuses to start.
  - `?api=es` needs an endpoint of its own.
- **HTTP endpoints need a login.** Every API answers 401 without an
  `Authorization` header, from the local machine too. Basic auth works on every
  release. `reference/sql/functions/docs.md#documentation-for-ai-agents-over-mcp`
- **Flags come from the binary.** The CLI page in the built-in docs has no flag
  list, so run `serened --help=<substring>`; `serened --helpfull` lists them
  all.

## 2. Routes

| Task | Pages |
|---|---|
| system requirements and install options | `get-started/install/index.md`, then `get-started/install/shell-script.md`, `get-started/install/docker.md`, `get-started/install/debian-ubuntu.md` or `get-started/install/tarball.md` |
| first steps | `get-started/quick-start.md` |
| clients and drivers | `integrations/index.md`, then `integrations/sql-clients/psql.md` or a language page such as `integrations/drivers/python.md`; application code is in the serenedb-apps skill |
| the built-in clients | `reference/cli/serenedb-psql.md`, `reference/cli/serenedb-shell.md` |
| GUI tools | `integrations/sql-clients/dbeaver.md`, `integrations/sql-clients/datagrip.md`, `integrations/grafana.md` |
| settings | `reference/settings.md` by section, `reference/sql/statements/set.md#scopes` |
| logging | `operate/logging.md` |
| security model and the first connection | `operate/security/index.md` |
| passwords, pg_hba and remote logins | `operate/security/client-authentication.md` |
| roles and privileges | `operate/security/roles.md`, `operate/security/privileges.md`, `operate/security/role-membership.md`, `reference/sql/statements/grant.md` |
| the MCP endpoint for agents | `integrations/coding-agents.md`, `reference/sql/functions/docs.md#documentation-for-ai-agents-over-mcp` and the MCP reference of the serenedb-docs skill |
| OpenTelemetry ingest | `data/opentelemetry.md#receiving-otlp-over-http`, then the serenedb-observability skill |
| Elasticsearch clients | `integrations/elasticsearch-api.md#enabling-the-api` |
| limits and memory | `reference/limits.md`, `analytics/performance/memory.md` |
| backups, monitoring, upgrades | the serenedb-ops skill |

## 3. Settings

- Read live values on the server: `SELECT current_setting('<name>')` or
  `SELECT name, value FROM sdb_settings() WHERE name LIKE '%<part>%'`. The
  configuration reference lists server defaults.
- Scope every change. `reference/sql/statements/set.md#scopes`
  - A plain `SET` of an engine option such as `default_null_order` or
    `preserve_insertion_order` is GLOBAL: it changes every session and needs a
    superuser.
  - `sdb_` search settings, `integer_division` and `threads` stay in the
    session.
  - `memory_limit` is global only.
  - Write `SET SESSION`, or `SET LOCAL` inside a transaction. Ask before
    changing a global setting on a shared server.
- `SET hba = '...'` is superuser-only, persists and applies to new
  connections. Run it outside a transaction.
  `operate/security/client-authentication.md`
- Some PostgreSQL settings are accepted and ignored with a warning:
  `lock_timeout` and `idle_in_transaction_session_timeout` among them. Others,
  such as `work_mem`, do not exist. Check the setting's row before relying on
  it. `reference/settings.md`

## 4. Verify

```bash
psql -h 127.0.0.1 -p 7890 -U postgres -d postgres -c 'select version()'
serened --version
```

For the MCP endpoint, run the `tools/list` smoke check from the MCP reference
of the serenedb-docs skill.

## 5. Traps

- `serenedb psql` runs SQL in a client-side engine and defaults to port 5432.
  Use real `psql` or a driver to see server behaviour.
- On releases 26.09.2 and older, client pages carry the mistakes listed in the
  errata of the serenedb-docs skill.
