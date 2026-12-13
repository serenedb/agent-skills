# The docs tools

## MCP tools of a serened server

| Tool | Arguments | Returns | Limits |
|---|---|---|---|
| `search_docs` | `query`, `limit` (default 5, at most 10) | `[n] title - breadcrumb`, then `path:` and a snippet | snippets stop at 400 characters |
| `read_doc` | `path` | the page or section as Markdown; links rewritten to paths `read_doc` takes back | cut at 40,000 characters, followed by the list of sections |
| `list_docs` | `prefix` (optional) | `path - title (breadcrumb)` lines: a directory lists its pages, a page lists its sections | |
| `list_objects` | `kind` (optional) | `signature (kind) - summary` per object, without the kind when you pass one | 2,000 lines, summaries cut at 120 characters |
| `describe_object` | `name`, `kind` (optional) | signature and path, then the section about it or, for a reference table row, its summary; names the docs miss come from the server's own catalog | sections cut at 4,000 characters |
| `check_sql` | `sql` | `Valid. The plan:` and the plan, or `Invalid:` and the error with its hint | one statement, no `EXPLAIN` prefix, never runs it |

- `check_sql` returns `Invalid:` as a normal tool result, so read the text.
- `check_sql` resolves tables in the database of the HTTP endpoint.

The values of `kind`:

- `function`
- `statement`
- `type`
- `setting`
- `tokenizer`
- `index_type`
- `command`

Pages `read_doc` cuts, to be read by section:

- `reference/postgresql-compatibility/sql.md`
- `reference/settings.md`
- `reference/sql/functions/date-and-time.md`
- `reference/sql/functions/aggregates.md`
- `reference/sql/functions/geometry.md`
- `reference/sql/functions/lists-and-arrays.md`
- `reference/system-catalogs/sdb-functions.md`
- `reference/sql/functions/search/full-text.md`
- `reference/sql/functions/search/scoring.md`
- `reference/sql/functions/text.md`
- `reference/sql/functions/utility.md`
- `reference/sql/statements/copy.md`

## The same through SQL

These work from any SQL client connected to a server and in `serenedb shell`.

| Want | SQL |
|---|---|
| search | `SELECT path, title, snippet FROM sdb_docs.search('<text>', 5)`; without the second argument every match comes back |
| search one directory | `SELECT path FROM sdb_docs.search('<text>', 100) WHERE starts_with(path, '<dir>/') LIMIT 5` |
| read a section | `SELECT markdown FROM sdb_docs.docs WHERE path = '<row path>'` |
| list pages | `SELECT path, title FROM sdb_docs.docs WHERE starts_with(path, '<dir>/') AND depth <= 1` |
| resolve a name | `SELECT kind, title, breadcrumb, path FROM sdb_docs.object('<name>'[, '<kind>'])` |
| the object catalog | `SELECT kind, name, signature, summary FROM sdb_docs.objects WHERE ...` |

In psql, read long text with `\pset format unaligned` and `\pset tuples_only on`.

The full reference is `reference/sql/functions/docs.md`.

## `.docs` in the shells

| Command | Prints |
|---|---|
| `.docs` | the top-level sections |
| `.docs <name>` | the object, or a menu when several match |
| `.docs <path>`, `.docs <serenedb.com URL>` | the page or section |
| `.docs <question>` | search hits |
| `.docs --search QUERY` | search hits, also when the query is a name |
| `.docs --kind KIND [NAME]` | the objects of a kind, or one of them |
| `.docs --list PREFIX` | the paths under a prefix |
| `.docs --all NAME` | every match of a name in full |

- With `-c`, numbered menus are not interactive, so use the `.docs <path>`
  line printed under each item.
- A misspelled single name prints the closest names and exits with status 1.
- `serenedb psql` answers `.docs` from the client binary's copy, which can
  differ from the server's version.
- Avoid dumping whole kinds or directories (`.docs --kind setting`,
  `.docs --list sql/functions/`): they print tens of kilobytes and more.
  Filter with SQL instead.
- Releases before 26.12.1 have no `serenedb` binary: run `serened shell` and
  `serened psql`.

The full reference is `reference/cli/serenedb-shell.md#browsing-the-documentation`.

## The hosted docs MCP

`https://api.serenedb.com/mcp`, no authentication.

- `search_docs(query, limit)` with `limit` at most 10: hybrid semantic and
  keyword search over the published docs and the blog.
- `read_section(url)` returns the page that holds the section, cut at 8,000
  characters. Pass a URL exactly as `search_docs` returned it.
- `docs_health` reports the index size and the search type.

The published docs are built from the main branch, so they can describe a
later version than the user's. Read what it finds through the local
`read_doc`, which accepts its URLs.

## Releases 26.09.2 and older

These releases carry the docs on the server only: their `serened shell` has no
`sdb_docs` and no `.docs`. The MCP endpoint is `/_mcp` with three tools, and
SQL has four functions.

| Want | MCP | SQL on the server |
|---|---|---|
| search | `search_docs(query, limit)` | `SELECT path, title, snippet FROM sdb_docs.search('<text>', 5)`; both arguments are required |
| list a page's sections | `list_docs('<page.md>')` | `SELECT path, title FROM sdb_docs.sections('<page.md>')` |
| read | `read_doc(path)` | `SELECT sdb_docs.read('<row path>')` |
| resolve a name | none | `SELECT path, title FROM sdb_docs.reference('<name>')`, which matches titles equal to the name or starting with `name(` |
| check SQL | none | `EXPLAIN <statement>` through psql |

- Row paths spell out the heading chain:

  ```text
  sql/indexes/inverted/maintenance.md#Maintenance_&_Introspection#Background_intervals
  ```

  `read_doc` and `sdb_docs.read` take only these exact paths: a bare page
  path, a heading slug or a URL returns nothing.
- To open a path the skills cite with a heading slug, list the page's rows
  first and read the row whose title matches the slug.
- Their pages carry the mistakes listed under Older releases in errata.md.
