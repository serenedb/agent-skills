# Notes for agents working on this repo

## Layout

- `skills/<name>/SKILL.md` plus optional `skills/<name>/references/*.md`, one
  level deep. Nothing else goes in a skill directory.
- `.claude-plugin/plugin.json` holds the only version. `marketplace.json`
  lists the one plugin with source `./`.
- `.mcp.json` registers the hosted docs search.
- `tools/lint.py` checks structure; `tools/check_docs.py` checks content
  against a `serenedb` build.
- `tests/objects.txt`, `tests/lookups.tsv` and `tests/heldout.tsv` are its
  inputs.
- `tools/check_probes.py` checks server behaviour; `tests/probes/*.sql` and
  `tests/probes/probes.py` are its probes.
- `evals/<case>/` holds `claude plugin eval` cases.

## What a skill may contain

Every line in a skill is one of these:

1. a route: an intent and the page to read, as `` `path.md` `` or
   `` `path.md#heading-slug` ``;
2. a lookup recipe: which tool and which query shape;
3. a venue rule: where a statement means what it says;
4. a verification step: what to require in a plan or a probe;
5. an errata row in `skills/serenedb-docs/references/errata.md`;
6. a one-line trap for a failure that is silent or that the docs contradict,
   with the page that owns it.

No signatures, option tables, defaults or example SQL beyond a skeleton: those
come from the docs at run time. When a skill needs content the docs lack, fix
the docs in serenedb/serenedb first and route to that section.

## Writing rules

- **Front matter.** `name` equals the directory name. Only these spec keys:
  - `name`
  - `description`
  - `license`
  - `compatibility`
  - `metadata`, which holds no version: that lives only in
    `.claude-plugin/plugin.json`
  - `allowed-tools`
- **Descriptions.** Third person, at most 1,024 characters. Say what the skill
  does, when to use it and what it is not for. No "MUST USE".
- **Size.** SKILL.md stays under 500 lines; move tables to references and
  mention every reference file in SKILL.md.
- **Voice.** Plain sentences, no em or en dashes, no Oxford commas.
- **Checked claims.** Every behaviour a skill states was checked on a server.
  Mark nothing as true that you have not run. A behaviour that can change
  between releases gets a probe whose `backs:` line names the skill files that
  state it. Defaults and error messages count. So do missing features and bugs
  with a workaround.

## Checks

```bash
python3 tools/lint.py
python3 tools/check_docs.py --serenedb /path/to/serenedb
python3 tools/check_probes.py --port 7890 --http http://127.0.0.1:8080 \
  --otel http://127.0.0.1:4318 --es http://127.0.0.1:9200 --serenedb /path/to/serenedb
claude plugin validate .
```

`check_docs.py` must pass against the serenedb build the skills target:
- every cited path and heading slug resolves;
- every errata row still quotes its page;
- every name in `tests/objects.txt` resolves;
- every lookup in `tests/lookups.tsv` lands;
- at least 80% of `tests/heldout.tsv` lands.

When a page gets fixed, the errata row fails the check: delete the row. Don't
edit the quote to keep it alive.

When a probe fails, the server changed. Update every file on its `backs:`
line first, then the probe's expectation, in the same change.

Behavioral evals (`claude plugin eval . --judge-model sonnet`) call a model and
cost money. The suite costs about 5.50 USD with `--runs 2 --ablation none` on
Sonnet. Run them when changing what a skill tells the agent to do, and add a
case for every new trap. Every case has a `trigger` grader for the skill that
should fire; check mechanical facts with `regex` graders and keep the `llm`
grader for what needs judgement.

## Commits

Commits and PRs carry no AI attribution lines.
