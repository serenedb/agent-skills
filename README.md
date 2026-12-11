# SereneDB agent skills

Skills that teach coding agents to work with [SereneDB](https://serenedb.com).
Models know little about SereneDB and use PostgreSQL habits that fail quietly
here. These skills send the agent to the docs of the version you run. They also
tell it what to check and where those habits fail.

## Install

Claude Code:

```
/plugin marketplace add serenedb/agent-skills
/plugin install serenedb@serenedb
```

Other agents that read Agent Skills (Codex, Cursor and more):

```bash
npx skills add serenedb/agent-skills
```

## Skills

| Skill | What it covers |
|---|---|
| `serenedb-docs` | Finding, reading and checking the SereneDB docs: which docs backend to use, how to look up a name, an error or a question, and how to verify SQL before handing it over |
| `serenedb-search` | Inverted indexes, full-text queries, BM25, text analysis, facets, highlighting, vector, hybrid and geo search, measuring and tuning relevance, and porting from Elasticsearch or PostgreSQL full-text search |
| `serenedb-ai` | Calling language and embedding models from SQL to label, summarize or embed rows, question answering over your documents (RAG) and measuring its retrieval |
| `serenedb-data` | Files, object stores and secrets, Iceberg, PostgreSQL and ClickHouse sources, bulk loading and indexing data in place |
| `serenedb-setup` | Installing, running, connecting, configuring and securing a server, and enabling the MCP endpoint |
| `serenedb-sql` | Porting PostgreSQL SQL, the differences that fail quietly, transactions and settings, introspection and slow queries |
| `serenedb-query` | Running SQL on a server with the right defaults: checked first, read-only unless you ask, bounded output |
| `serenedb-files` | Inspecting, profiling and converting data files locally with `serenedb shell`, before loading them |
| `serenedb-apps` | Application code: drivers, ORMs, parameters for decimals and vectors, bulk loads from code, search and RAG with langchain-serenedb |
| `serenedb-observability` | SereneDB as an OpenTelemetry backend: OTLP ingest, the otel tables, log, trace and metric queries, finding the cause of an incident, tokens and tool calls of LLM agents, Grafana, retention |
| `serenedb-ops` | Backups, restores, upgrades, monitoring, logs, limits and index maintenance on a running server |
| `serenedb-review` | Reviewing a schema, its indexes and queries before a load or a release, with evidence for each finding |

## How the skills use the docs

The skills hold routes, checks and known pitfalls and copy no text from the
docs. The answers come from the documentation built into the `serenedb`
binary, which always matches the version you run. The skills cite the pages of
the release after 26.12.1. On older releases some pages have another path, and
the docs skill says how to find them.

- **With a server:** its MCP tools, including `check_sql`, which plans a
  statement without running it. Enable them with an `?api=mcp` endpoint and
  register it:

  ```bash
  serened ./data --listen 'postgres://127.0.0.1:7890,http://127.0.0.1:8080?api=mcp'
  claude mcp add --transport http serenedb http://127.0.0.1:8080/mcp \
    --header "Authorization: Basic $(printf 'postgres:' | base64)"
  ```

- **With only the binary:** `serenedb shell` reads the same docs offline
  through `sdb_docs` and `.docs`.
- **Before you install SereneDB:** the hosted docs search at
  `https://api.serenedb.com/mcp` follows the published site. The Claude Code
  plugin registers it. After `npx skills add`, register it as
  [AI coding agents](https://serenedb.com/docs/integrations/coding-agents#docs-mcp-server)
  shows.

## Development

```bash
python3 tools/lint.py                                    # front matter, sizes, references, manifests
python3 tools/check_docs.py --serenedb /path/to/serenedb # every cited page, errata row, object and lookup
python3 tools/check_probes.py --port 7890 \
  --http http://127.0.0.1:8080 --otel http://127.0.0.1:4318 \
  --es http://127.0.0.1:9200 --serenedb /path/to/serenedb # every server behaviour the skills state
claude plugin validate .
claude plugin eval . --runs 2 --judge-model sonnet       # behavioral evals; these call a model
```

The default Haiku judge fails correct answers on the search cases, so grade
with Sonnet. Each case also has a `trigger` grader that reports whether the
expected skill fired, and `negative-plain-postgres` checks that no SereneDB
skill fires on a plain PostgreSQL question.

`tools/check_docs.py` checks the skills against the docs of a real `serenedb`
build. A docs rename or a fixed page fails the check, so the skills never cite
a page that moved or an error that is gone.

`tools/check_probes.py` runs `tests/probes` against a running server: psql
scripts in `*.sql`, and driver, HTTP and shell checks in `probes.py`. Start
the server with a PostgreSQL endpoint and `?api=mcp`, `?api=otel` and
`?api=es` endpoints, and install `psycopg[binary]`, `psycopg2-binary`,
`asyncpg` and `sqlalchemy` for the driver checks. A probe fails when the
server stops behaving the way a skill says, including when a bug a skill warns
about gets fixed.

CI runs the docs check and the probes against the release named by the
`SERENED_RELEASE` repository variable, or by the `release` input of a manual
run. Without one it runs only the lint. See AGENTS.md before changing a
skill.

## License

Apache License 2.0; see LICENSE.
