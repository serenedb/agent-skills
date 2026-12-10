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
- The tools answer `POST /mcp`, as JSON-RPC 2.0.

The page is `sql/functions/docs.md#documentation-for-ai-agents-over-mcp`.

## Authenticate

- Every request needs an `Authorization` header, from the local machine too.
  Without one the endpoint answers 401.
- Basic auth checks the catalog roles. By default only `postgres` needs no
  password, and only from the local machine, so `postgres:` works on
  loopback. Any other role sends its password, whatever the MCP section says.
  `security/client_authentication.md`
- A server started with `--auth_bearer_token` or `--auth_api_key` accepts that
  token as the bootstrap superuser. Treat such a token like the superuser
  password.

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

This plugin registers `https://api.serenedb.com/mcp` as `serenedb-docs`. It
needs no setup and no SereneDB install, and it tracks the published site
rather than the user's version.
