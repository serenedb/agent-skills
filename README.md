# SereneDB agent skills

Skills that teach coding agents to work with [SereneDB](https://serenedb.com).
SereneDB is new, so models know little about it and fill the gaps with
PostgreSQL and DuckDB habits that fail quietly here. These skills send the
agent to the documentation of the version you run, tell it what to check and
where the usual habits break.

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
| `serenedb-search` | Inverted indexes, full-text queries, BM25, text analysis, facets, highlighting, vector, hybrid and geo search, and porting from Elasticsearch or PostgreSQL full-text search |
| `serenedb-data` | Files, object stores and secrets, Iceberg, PostgreSQL and ClickHouse sources, bulk loading, OpenTelemetry ingest and indexing data in place |
| `serenedb-setup` | Installing, running, connecting, configuring and securing a server, and enabling the MCP endpoint |
| `serenedb-sql` | Porting PostgreSQL SQL, the differences that fail quietly, transactions and settings, introspection and slow queries |
| `serenedb-query` | Running SQL on a server with the right defaults: checked first, read-only unless you ask, bounded output |
| `serenedb-files` | Inspecting, profiling and converting data files locally with `serened shell`, before loading them |

## How the skills use the docs

The skills carry routes, checks and known pitfalls, not copies of the docs.
The answers come from the documentation built into `serened`, which always
matches the version you run:

- **With a server:** its MCP tools, including `check_sql`, which plans a
  statement without running it. Enable them with an `?api=mcp` endpoint and
  register it:

  ```bash
  serened ./data --listen 'postgres://127.0.0.1:7890,http://127.0.0.1:8080?api=mcp'
  claude mcp add --transport http serenedb http://127.0.0.1:8080/_mcp \
    --header "Authorization: Basic $(printf 'postgres:' | base64)"
  ```

- **With only the binary:** `serened shell` reads the same docs offline
  through `sdb_docs` and `.docs`.
- **Before you install anything:** the plugin also registers the hosted docs
  search at `https://api.serenedb.com/mcp`, which follows the published site.

## Development

```bash
python3 tools/lint.py                               # front matter, sizes, references, manifests
python3 tools/check_docs.py --serened /path/to/serened   # every cited page, errata row, object and lookup
claude plugin validate .
claude plugin eval . --runs 1                       # behavioral evals; these call a model
```

`tools/check_docs.py` checks the skills against the docs of a real `serened`
build. A docs rename or a fixed page fails the check, so the skills never cite
a page that moved or an error that is gone. See AGENTS.md before changing a
skill.

## License

Apache License 2.0; see LICENSE. Two skills adapt MIT-licensed skills from
[duckdb-skills](https://github.com/duckdb/duckdb-skills); see NOTICE.
