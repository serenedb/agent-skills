#!/usr/bin/env python3
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
ALLOWED_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SKILL_MENTION_RE = re.compile(r"\bserenedb-[a-z]+(?:-[a-z]+)*\b")
REFERENCE_RE = re.compile(r"\breferences/([A-Za-z0-9_.-]+\.md)\b")
DASHES = ("—", "–")
MAX_BODY_LINES = 500
MAX_DESCRIPTION = 1024
MAX_COMPATIBILITY = 500

errors = []


def fail(path, message):
    errors.append(f"{path.relative_to(ROOT)}: {message}")


def front_matter(path):
    text = path.read_text()
    if not text.startswith("---\n"):
        fail(path, "must start with a --- front matter block")
        return None, text
    end = text.find("\n---\n", 4)
    if end < 0:
        fail(path, "front matter is not closed")
        return None, text
    try:
        meta = yaml.safe_load(text[4:end])
    except yaml.YAMLError as e:
        fail(path, f"front matter is not valid YAML: {e}")
        return None, text
    return meta, text[end + 5:]


def check_skill(skill_dir, names):
    skill = skill_dir / "SKILL.md"
    if not skill.is_file():
        fail(skill_dir, "has no SKILL.md")
        return
    meta, body = front_matter(skill)
    if not isinstance(meta, dict):
        return
    for key in sorted(set(meta) - ALLOWED_KEYS):
        fail(skill, f"front matter key {key!r} is not in the Agent Skills spec")
    name = meta.get("name")
    if name != skill_dir.name:
        fail(skill, f"name {name!r} must equal the directory name {skill_dir.name!r}")
    if not isinstance(name, str) or not NAME_RE.match(name) or len(name) > 64:
        fail(skill, "name must be 1-64 lowercase letters, digits and single hyphens")
    elif "anthropic" in name or "claude" in name:
        fail(skill, "name must not contain 'anthropic' or 'claude'")
    description = meta.get("description")
    if not isinstance(description, str) or not description.strip():
        fail(skill, "description is required")
    else:
        if len(description) > MAX_DESCRIPTION:
            fail(skill, f"description has {len(description)} characters, the limit is {MAX_DESCRIPTION}")
        if "<" in description or ">" in description:
            fail(skill, "description must not contain angle brackets")
    compatibility = meta.get("compatibility")
    if compatibility is not None and (not isinstance(compatibility, str) or len(compatibility) > MAX_COMPATIBILITY):
        fail(skill, f"compatibility must be a string of at most {MAX_COMPATIBILITY} characters")
    metadata = meta.get("metadata")
    if metadata is not None and (not isinstance(metadata, dict)
                                 or not all(isinstance(k, str) and isinstance(v, str) for k, v in metadata.items())):
        fail(skill, "metadata must map strings to strings")
    if "version" in (metadata or {}):
        fail(skill, "the version lives only in .claude-plugin/plugin.json")
    if len(body.splitlines()) > MAX_BODY_LINES:
        fail(skill, f"body has more than {MAX_BODY_LINES} lines")

    files = [p for p in skill_dir.rglob("*") if p.is_file()]
    references = set()
    for path in files:
        relative = path.relative_to(skill_dir)
        if relative == Path("SKILL.md"):
            continue
        if len(relative.parts) != 2 or relative.parts[0] != "references" or path.suffix != ".md":
            fail(path, "skills hold only SKILL.md and references/*.md")
            continue
        references.add(relative.parts[1])

    texts = {path: path.read_text() for path in files if path.suffix == ".md"}
    mentioned = set(REFERENCE_RE.findall(texts[skill]))
    for missing in sorted(mentioned - references):
        fail(skill, f"mentions references/{missing}, which does not exist")
    for orphan in sorted(references - mentioned):
        fail(skill_dir / "references" / orphan, "is not mentioned in SKILL.md")
    for path, text in texts.items():
        for other in sorted(set(SKILL_MENTION_RE.findall(text)) - names):
            fail(path, f"mentions skill {other}, which does not exist")
        for dash in DASHES:
            if dash in text:
                line = text[:text.index(dash)].count("\n") + 1
                fail(path, f"line {line}: use no em or en dashes in skill text")


def check_manifests(names):
    plugin_path = ROOT / ".claude-plugin" / "plugin.json"
    market_path = ROOT / ".claude-plugin" / "marketplace.json"
    try:
        plugin = json.loads(plugin_path.read_text())
        market = json.loads(market_path.read_text())
    except (OSError, json.JSONDecodeError) as e:
        errors.append(f"manifests: {e}")
        return
    if not re.match(r"^\d+\.\d+\.\d+$", str(plugin.get("version", ""))):
        fail(plugin_path, "needs a semantic version")
    entries = [p for p in market.get("plugins", []) if p.get("name") == plugin.get("name")]
    if len(entries) != 1:
        fail(market_path, f"must list plugin {plugin.get('name')!r} exactly once")
    for entry in entries:
        if entry.get("source") != "./":
            fail(market_path, "the plugin source must be ./")
        if "version" in entry:
            fail(market_path, "the version lives only in plugin.json")
    mcp = ROOT / ".mcp.json"
    if mcp.exists():
        try:
            json.loads(mcp.read_text())
        except json.JSONDecodeError as e:
            fail(mcp, f"is not valid JSON: {e}")


def main():
    dirs = sorted(p for p in SKILLS.iterdir() if p.is_dir())
    names = {p.name for p in dirs}
    for skill_dir in dirs:
        check_skill(skill_dir, names)
    check_manifests(names)
    for error in errors:
        print(error)
    print(f"{len(dirs)} skills, {len(errors)} problems")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
