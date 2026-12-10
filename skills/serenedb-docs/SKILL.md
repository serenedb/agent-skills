---
name: serenedb-docs
description: >-
  Finds, reads and checks SereneDB documentation for the version the user
  runs, through the docs built into serened (MCP tools, sdb_docs SQL and .docs
  in serenedb shell) and the hosted SereneDB docs search. Use it before writing
  or reviewing SereneDB SQL, settings or setup steps, when a serened command
  or query fails, or when someone asks whether SereneDB supports something.
  Not for plain PostgreSQL or DuckDB questions.
license: Apache-2.0
compatibility: The full docs tools need a SereneDB release newer than 26.09.2, with serenedb on PATH or a server with an ?api=mcp listener; older releases fall back as references/tools.md describes. The hosted search needs network access to api.serenedb.com.
---

# Working with the SereneDB docs

SereneDB speaks the PostgreSQL protocol and much of its SQL, adds DuckDB-style
SQL and search features of its own, and differs from both in ways that fail
quietly. Its documentation ships inside the `serenedb` binary for the exact
version the user runs. Look things up there, check the answer on a server and
cite the paths you used.

## 1. Pick a docs backend

Use the first one available:

1. **The server's MCP tools**: `search_docs`, `read_doc`, `list_docs`,
   `list_objects`, `describe_object` and `check_sql`. Same version as the
   server, and the only backend that can check SQL. To enable them see
   references/mcp.md.
2. **`serenedb shell --safe`**, when there is a binary but no server. It reads
   the same docs offline:
   `serenedb shell --safe -csv -c "SELECT path, title FROM sdb_docs.search('<question>', 5)"`
   and `serenedb shell --safe -csv -c ".docs <name or path>"`. Without `-csv`
   an agent session also prints `Failed to execute query "SET errors_as_json = true"`,
   which is harmless.
3. **The hosted docs MCP** at `https://api.serenedb.com/mcp`, with tools
   `search_docs` and `read_section`. Semantic search over the published site,
   built from the main branch, blog posts included. Use it for recall on how-to
   questions, and as the only source before SereneDB is installed. Tell the
   user it may not match their version.

Check the release before relying on the list above: when the MCP server lists
only `search_docs`, `read_doc` and `list_docs`, or
`SELECT count(*) FROM sdb_docs.objects` fails, the release is 26.09.2 or
older. Follow the older-release recipe in references/tools.md.

Never answer SereneDB syntax, function names, settings or defaults from memory.

## 2. Route by the shape of the question

| You have | Do |
|---|---|
| An exact name: function, statement, type, setting, tokenizer, dot command | `describe_object(name)`, or `SELECT kind, title, path FROM sdb_docs.object('<name>')` |
| A setting | `describe_object` for what it does, then `SELECT current_setting('<name>')` on the server for the value in effect |
| An error message | Paste the whole message into the local `search_docs`. |
| A how-to question | Local `search_docs` and hosted `search_docs` with the same words. Take the top 3 of each, drop blog URLs, then read the candidates locally. |
| "Does SereneDB have X" | `list_objects(kind)`, or `SELECT name, signature FROM sdb_docs.objects WHERE name ILIKE '%x%'`. `describe_object` also reports functions and settings the server has but the docs miss. |
| A directory to browse | `list_docs('<dir>/')`, or `SELECT path, title FROM sdb_docs.docs WHERE starts_with(path, '<dir>/') AND depth <= 1` |

Local search is best at names, settings and pasted errors. Hosted search is
better at questions worded differently from the docs. Their top three results
together hold the right page for about 85% of questions, where either one
alone reaches about 70 to 80%.

## 3. Read

- `read_doc` takes a page path, a section path, a page with a heading slug
  such as `sql/indexes/inverted/ranking.md#tie-breaking`, a relative link or a
  serenedb.com/docs URL. A hosted hit opens in the user's
  version this way. If it does not resolve, that page does not exist in their
  version, so say so.
- Pages over 40,000 characters come back cut, followed by their list of
  sections. Read the section you need instead. Today that applies to
  `configuration/overview.md`, `sql/functions/list.md`,
  `sql/functions/text.md`, `sql/functions/aggregates/index.md`,
  `sql/functions/search/full-text.md`, `sql/functions/search/scoring.md`,
  `compatibility/core-sql-compatibility.md`, `sql/functions/metadata.md`,
  `sql/functions/geometry.md`, `sql/functions/utility.md` and
  `sql/statements/copy/index.md`.
- Some examples rely on setup the page does not show, and older releases ship
  pages with known mistakes. references/errata.md lists both, and the gaps no
  page covers yet.

## 4. Search syntax

- Plain words work best. When a paraphrase misses, retry with the section
  vocabulary of the docs; references/reformulate.md lists phrasings that miss
  and the ones that land.
- `"exact phrase"`, `+required`, `prefix*`, `term~1`, `title:word` and
  `path:"<full row path>"` work.
- A `-term` or an uppercase `NOT` is an error. Write `not` in lowercase or put
  the words in quotes.
- Search a symbol together with its operands (`a ## b`, `column @@ tsquery`).

## 5. Where SQL runs

- Validate server SQL on a server: psql, a driver or MCP `check_sql`.
- `serenedb shell` is a local engine with the server's SQL dialect and the
  docs built in. Roles, privileges, jobs and server settings need a server.
  Use it for docs and data files. `clients/serened-shell.md#sql-dialect`
- `serenedb psql` runs statements in a client-side engine attached to the
  server, so its results and EXPLAIN plans (`POSTGRES_SCAN`) are the client's,
  and `@@` fails there. Never validate server SQL through it.

## 6. Check before handing SQL over

1. Run `check_sql`, or `EXPLAIN` through psql. It plans one statement and runs
   nothing.
2. Valid only means the statement binds. Statements that fail at run time come
   back Valid too, so probe the semantics you rely on with literal-only
   queries on the server, or read the constants folded into the plan.
3. For search SQL, require the plan markers listed in the serenedb-search
   skill.
4. Cite the doc paths you relied on. When the docs and the server disagree,
   trust the server, check references/errata.md and tell the user which one
   you believed.

## References

- references/tools.md: tool contracts, output limits, SQL and shell equivalents, older releases
- references/errata.md: gaps no page covers, and mistakes in older releases
- references/reformulate.md: phrasings that miss, and the ones that land
- references/mcp.md: enabling the MCP endpoint and registering it with an agent
