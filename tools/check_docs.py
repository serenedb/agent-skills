#!/usr/bin/env python3
import argparse
import csv
import io
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
TESTS = ROOT / "tests"
ERRATA = SKILLS / "serenedb-docs" / "references" / "errata.md"

DOC_REF_RE = re.compile(r"`((?:[a-z0-9_-]+/)*[a-z0-9_.-]+\.mdx?)(?:#([^`\s]+))?`")
DIR_REF_RE = re.compile(r"(?:list_docs\(|starts_with\(path, )'((?:[a-z0-9_-]+/)+)'")
QUOTE_RE = re.compile(r'"(.+)"')


def slug(title):
    out = []
    for ch in title:
        if not ch.isascii():
            out.append(ch.lower())
        elif ch.isalnum() or ch in "-_":
            out.append(ch.lower())
        elif ch == " ":
            out.append("-")
    return "".join(out)


def squash(text):
    return " ".join(text.split())


def literal(text):
    return "$sdb$" + text + "$sdb$"


class Docs:
    def __init__(self, serenedb):
        self.serenedb = serenedb
        self.rows = self.query("SELECT path, title, depth FROM sdb_docs.docs")

    def query(self, sql):
        result = subprocess.run([self.serenedb, "shell", "--safe", "-csv", "-c", sql],
                                capture_output=True, text=True)
        if result.returncode != 0:
            raise SystemExit(f"serenedb shell failed: {result.stderr.strip() or result.stdout.strip()}")
        return list(csv.DictReader(io.StringIO(result.stdout)))

    def page_rows(self, page):
        return [r for r in self.rows if r["path"] == page or r["path"].startswith(page + "#")]

    def resolves(self, page, anchor):
        rows = self.page_rows(page)
        if not rows:
            return False
        if anchor is None:
            return True
        wanted = anchor.lower()
        return any(slug(r["title"]).startswith(wanted) or r["title"].lower() == wanted
                   or r["title"].lower().startswith(wanted + "(")
                   for r in rows if r["path"].startswith(page + "#"))

    def page_text(self, page):
        paths = [r["path"] for r in self.page_rows(page) if int(r["depth"]) <= 1]
        if not paths:
            return None
        rows = self.query("SELECT content FROM sdb_docs.docs WHERE path IN (" +
                          ", ".join(literal(p) for p in paths) + ")")
        return squash(" ".join(r["content"] for r in rows))


def skill_files():
    return sorted(SKILLS.rglob("*.md"))


def check_references(docs, problems):
    count = 0
    for path in skill_files():
        text = path.read_text()
        for match in DOC_REF_RE.finditer(text):
            page, anchor = match.group(1), match.group(2)
            if page in {"SKILL.md"} or page.startswith("references/"):
                continue
            count += 1
            if not docs.resolves(page, anchor):
                line = text[:match.start()].count("\n") + 1
                target = page + (f"#{anchor}" if anchor else "")
                problems.append(f"{path.relative_to(ROOT)}:{line}: {target} does not resolve")
        for match in DIR_REF_RE.finditer(text):
            count += 1
            prefix = match.group(1)
            if not any(r["path"].startswith(prefix) for r in docs.rows):
                line = text[:match.start()].count("\n") + 1
                problems.append(f"{path.relative_to(ROOT)}:{line}: no page under {prefix}")
    return count


def errata_rows():
    rows = []
    for number, line in enumerate(ERRATA.read_text().splitlines(), 1):
        if not line.startswith("| `"):
            continue
        cells = [c.strip().replace("\\|", "|")
                 for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        page = cells[0].strip("`")
        quote = QUOTE_RE.search(cells[1])
        rows.append((number, page, quote.group(1) if quote else None))
    return rows


def check_errata(docs, problems):
    rows = errata_rows()
    for number, page, quote in rows:
        where = f"{ERRATA.relative_to(ROOT)}:{number}"
        if quote is None:
            problems.append(f"{where}: the second cell needs the page's text in double quotes")
            continue
        text = docs.page_text(page)
        if text is None:
            problems.append(f"{where}: page {page} does not exist")
        elif squash(quote) not in text:
            problems.append(f"{where}: {page} no longer says \"{quote}\"; the page was fixed, delete the row")
    return len(rows)


def check_objects(docs, problems):
    names = [n.strip() for n in (TESTS / "objects.txt").read_text().splitlines()
             if n.strip() and not n.startswith("#")]
    sql = " UNION ALL ".join(
        f"SELECT {literal(n)} AS name, (SELECT count(*) FROM sdb_docs.object({literal(n)})) AS hits"
        for n in names)
    for row in docs.query(sql):
        if int(row["hits"]) == 0:
            problems.append(f"tests/objects.txt: {row['name']} resolves to no documented object")
    return len(names)


def check_lookups(docs, problems, name, threshold):
    path = TESTS / name
    cases = []
    for number, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        query, expected, depth, *scope = line.split("\t")
        cases.append((number, query, set(expected.split(",")), int(depth), scope[0] if scope else ""))
    parts = []
    for i, (_, query, _, depth, scope) in enumerate(cases):
        where = (f"WHERE starts_with(path, {literal(scope)}) AND NOT regexp_matches(path, '(^|/)index\\.md(#|$)')"
                 if scope else "")
        parts.append(f"SELECT {i} AS i, path, row_number() OVER (ORDER BY score DESC, path) AS rank FROM "
                     f"(SELECT path, score FROM sdb_docs.search({literal(query)}, {100 if scope else depth * 4}) {where})")
    found = {}
    for row in docs.query(" UNION ALL ".join(parts) + " ORDER BY i, rank"):
        pages = found.setdefault(int(row["i"]), [])
        page = row["path"].split("#", 1)[0]
        if page not in pages:
            pages.append(page)
    passed = 0
    misses = []
    for i, (number, query, expected, depth, _) in enumerate(cases):
        if expected & set(found.get(i, [])[:depth]):
            passed += 1
        else:
            misses.append(f"{path.relative_to(ROOT)}:{number}: {query!r} misses {sorted(expected)} "
                          f"in the top {depth}: {found.get(i, [])[:depth]}")
    rate = passed / max(len(cases), 1)
    if rate < threshold:
        problems.extend(misses)
        problems.append(f"{path.relative_to(ROOT)}: {passed}/{len(cases)} lookups land, "
                        f"below the {threshold:.0%} threshold")
    return f"{passed}/{len(cases)}", misses


def main():
    parser = argparse.ArgumentParser(description="Check the skills against the docs built into serenedb.")
    parser.add_argument("--serenedb", default=os.environ.get("SERENEDB") or shutil.which("serenedb") or "serenedb")
    parser.add_argument("--verbose", action="store_true", help="also list lookups that miss above the threshold")
    args = parser.parse_args()

    docs = Docs(args.serenedb)
    problems = []
    refs = check_references(docs, problems)
    errata = check_errata(docs, problems)
    objects = check_objects(docs, problems)
    curated, _ = check_lookups(docs, problems, "lookups.tsv", 1.0)
    heldout, misses = check_lookups(docs, problems, "heldout.tsv", 0.80)
    for problem in problems:
        print(problem)
    if args.verbose:
        for miss in misses:
            print("miss:", miss)
    print(f"{len(docs.rows)} doc rows; {refs} references, {errata} errata rows, {objects} objects, "
          f"lookups {curated}, held-out {heldout}; {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
