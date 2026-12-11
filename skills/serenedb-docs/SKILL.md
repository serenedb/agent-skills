---
name: serenedb-docs
description: >-
  Finds, reads and checks SereneDB documentation for the version the user
  runs, through the docs built into the SereneDB binary (MCP tools, sdb_docs
  SQL and .docs in serenedb shell) and the hosted SereneDB docs search. Use it
  before writing or reviewing SereneDB SQL, settings or setup steps, when a
  serened command or query fails, or when someone asks whether SereneDB
  supports something. Not for plain PostgreSQL or DuckDB questions.
license: Apache-2.0
compatibility: The full docs tools need SereneDB 26.10.1 or later, through its shell or a server with an ?api=mcp listener; references/tools.md covers older releases. The hosted search needs network access to api.serenedb.com.
---

# Working with the SereneDB docs

SereneDB speaks the PostgreSQL protocol and much of its SQL, adds DuckDB-style
SQL and search features of its own, and differs from both in ways that fail
quietly. Its documentation ships inside the `serenedb` binary for the exact
version the user runs. Look things up there, check the answer on a server and
cite the paths you used.

## 1. Pick a docs backend

Use the first one available:

1. **The server's MCP tools.** `search_docs` and `read_doc` serve the docs of
   the server's version, and no other backend has `check_sql`.
   references/tools.md lists all six tools and references/mcp.md enables them.
2. **`serenedb shell --safe`**, when there is a binary but no server. It reads
   the same docs offline:
   `serenedb shell --safe -csv -c "SELECT path, title FROM sdb_docs.search('<question>', 5)"`
   and `serenedb shell --safe -csv -c ".docs <name or path>"`. Without `-csv`
   an agent session also prints `Failed to execute query "SET errors_as_json = true"`,
   which is harmless.
3. **The hosted docs MCP** at `https://api.serenedb.com/mcp`, with
   `search_docs` and `read_section`. It searches the published docs, built
   from the main branch, and the blog. Use it for recall on how-to questions,
   and as the only source before SereneDB is installed. Tell the user it may
   not match their version.

Check the release first, with `SELECT version()` or `serened --version`:

| Release | What differs |
|---|---|
| 26.12.1 and older | Some pages the skills cite have another path or are missing; see section 3 |
| before 26.12.1 | The shell command is `serened shell`, and the MCP path is `/_mcp` |
| 26.09.2 and older | The MCP server has three tools and `sdb_docs.objects` does not exist; follow the recipe in references/tools.md |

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
better at questions worded differently from the docs.

## 3. Read

`read_doc` and `.docs` take:

- a page path or a section path from a search result
- a page with a heading slug, such as
  `sql/indexes/inverted/ranking.md#tie-breaking`
- a link found in a page, or a serenedb.com/docs URL such as a hosted hit

Check the `path:` line of the answer:

- A slug that matches no heading opens the whole page.
- `.docs` answers an unknown path with search hits and exit status 0.
  `read_doc` answers `No documentation at path`.

When a cited path does not open, the user's release keeps the content under
another path or does not have it:

1. Search the local docs for the page's title or subject.
2. If nothing fits, use the hosted `search_docs` and `read_section`, and tell
   the user the text may describe a later release.

A page over 40,000 characters comes back cut, followed by its list of
sections. Read the section you need instead. references/tools.md lists those
pages.

references/errata.md lists pages that are wrong, gaps no page covers and
mistakes in older releases.

## 4. Search syntax

- Plain words work best. When a paraphrase misses, retry with the section
  vocabulary of the docs; references/reformulate.md lists phrasings that miss
  and the ones that land.
- Words: `"exact phrase"`, `+required`, `prefix*` and `term~1` for a typo.
- Fields: `title:word`, `breadcrumb:word` and `path:"<full row path>"`.
- A `-term` or an uppercase `NOT` is an error. Write `not` in lowercase or
  leave the word out.
- Search a symbol together with its operands (`a ## b`, `column @@ tsquery`).
  The bare symbol lands on broader sections.

## 5. Where SQL runs

- Validate server SQL on a server: psql, a driver or MCP `check_sql`.
- `serenedb shell` is a local in-memory engine with the server's SQL dialect,
  search and the docs built in. Use it for docs and data files. Roles, jobs
  and server parameters need a server. `clients/serened-shell.md#sql-dialect`
- From 26.12.1 on, `serened` is the server: `serened shell` starts a server in
  a directory named `shell`.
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
- references/errata.md: wrong pages, gaps no page covers and mistakes in older releases
- references/reformulate.md: phrasings that miss, and the ones that land
- references/mcp.md: enabling the MCP endpoint and registering it with an agent
