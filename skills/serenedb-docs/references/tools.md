# The docs tools

## MCP tools of a serened server

| Tool | Arguments | Returns | Limits |
|---|---|---|---|
| `search_docs` | `query`, `limit` (default 5, at most 10) | `[n] title - breadcrumb`, then `path:` and a snippet | snippets stop at 400 characters |
| `read_doc` | `path` | the page or section as Markdown; links rewritten to paths `read_doc` takes back | cut at 40,000 characters, followed by the list of sections |
| `list_docs` | `prefix` (optional) | `path - title (breadcrumb)` lines: a directory lists its pages, a page lists its sections | |
| `list_objects` | `kind` (optional) | `signature (kind) - summary` per object | 2,000 lines, summaries cut at 120 characters |
| `describe_object` | `name`, `kind` (optional) | signature and path, then the section about it or, for a reference table row, its summary; names the docs miss come from the server's own catalog | sections cut at 4,000 characters |
| `check_sql` | `sql` | `Valid. The plan:` and the plan, or `Invalid:` and the error with its hint | one statement, no `EXPLAIN` prefix, never runs it |

- Kinds: `function`, `statement`, `type`, `setting`, `tokenizer`,
  `index_type` and `command`.
- An `Invalid:` answer from `check_sql` is a normal tool result, not a tool
  error. Read the text.
- `check_sql` resolves tables in the database of the HTTP endpoint.

## The same through SQL

These work from any SQL client connected to a server and in `serened shell`.

| Want | SQL |
|---|---|
| search | `SELECT path, title, snippet FROM sdb_docs.search('<text>', 5)`; without the second argument every match comes back |
| search one directory | `SELECT path FROM sdb_docs.search('<text>', 100) WHERE starts_with(path, '<dir>/') LIMIT 5` |
| read a section | `SELECT markdown FROM sdb_docs.docs WHERE path = '<row path>'` |
| list pages | `SELECT path, title FROM sdb_docs.docs WHERE starts_with(path, '<dir>/') AND depth <= 1` |
| resolve a name | `SELECT kind, title, path FROM sdb_docs.object('<name>'[, '<kind>'])`; the columns are `path`, `title`, `breadcrumb` and `kind` |
| the object catalog | `SELECT kind, name, signature, summary FROM sdb_docs.objects WHERE ...` |

In psql, read long text with `\pset format unaligned` and `\pset tuples_only on`.

The full reference is `sql/functions/docs.md`.

## `.docs` in the shells

- `.docs` alone lists the top-level sections. `.docs <name>`, `.docs <path>`,
  `.docs <question>` and `.docs <serenedb.com URL>` all work.
- Flags: `--search QUERY`, `--kind KIND [NAME]`, `--list PREFIX` and
  `--all NAME`.
- With `-c`, numbered menus are not interactive, so use the paths it prints.
- A misspelled single name prints the closest names and exits with status 1.
- `serened psql` answers `.docs` from the client binary's copy, which can
  differ from the server's version.
- Avoid dumping whole kinds or directories (`.docs --kind setting`,
  `.docs --list sql/functions/`): they print tens of kilobytes. Filter with SQL
  instead.

The full reference is `clients/serened-shell.md#browsing-the-documentation`.

## The hosted docs MCP

`https://api.serenedb.com/mcp`, no authentication.

- `search_docs(query, limit)` with `limit` at most 10: hybrid semantic and
  keyword search over the published site and the blog.
- `read_section(url)` reads one section by its site URL.
- `docs_health` reports the index state.

It is built from the main branch, not from the user's release. Read what it
finds through the local `read_doc`, which accepts its URLs.
