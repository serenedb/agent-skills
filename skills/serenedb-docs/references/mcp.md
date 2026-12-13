# The MCP endpoint

## Enable it

Add an HTTP endpoint with `?api=mcp` to the server's `--listen` value:

```bash
serened ./data --listen 'postgres://127.0.0.1:7890,http://127.0.0.1:8080?api=mcp'
```

- `--listen` takes every endpoint in one comma-separated value. A second
  `--listen` flag replaces the first, which silently drops the PostgreSQL
  endpoint.
- `&db=<name>` on the HTTP endpoint picks the database its tools work in. The
  default is `postgres`.
- The tools answer `POST /mcp`, as JSON-RPC 2.0. Releases before 26.12.1
  answer at `/_mcp`.

The page is `reference/sql/functions/docs.md#documentation-for-ai-agents-over-mcp`.

## Authenticate

- Every request needs an `Authorization` header, from the local machine too.
  Without one the endpoint answers 401.
- Basic auth logs in a catalog role by the server's client authentication
  rules. With the default rules only `postgres` needs no password, only from
  the local machine and only while it has none set, so `postgres:` works on
  loopback. Any other role sends its password.
  `operate/security/client-authentication.md`
- `Bearer` and `ApiKey` take the same base64 of `<role>:<password>` as Basic,
  for clients that send only those schemes. On 26.12.1 and older they take a
  static token instead, set with `--auth_bearer_token` or `--auth_api_key`,
  which acts as the bootstrap superuser. Treat it like the superuser password.

## Register it with an agent

Claude Code:

```bash
claude mcp add --transport http serenedb http://127.0.0.1:8080/mcp \
  --header "Authorization: Basic $(printf 'postgres:' | base64)"
```

Any MCP client with HTTP transport and custom headers works the same way.

## Check that it answers

```bash
curl -s -u postgres: http://127.0.0.1:8080/mcp -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

## The hosted docs MCP

`https://api.serenedb.com/mcp` needs no account and no SereneDB install. It
follows the published docs, which can differ from the user's version.

- The Claude Code plugin registers it as `serenedb-docs`.
- `npx skills add` installs the skills alone. When the agent has no
  `serenedb-docs` server, add it as
  `integrations/coding-agents.md#docs-mcp-server` shows. In Claude Code:

  ```bash
  claude mcp add --transport http serenedb-docs https://api.serenedb.com/mcp
  ```
