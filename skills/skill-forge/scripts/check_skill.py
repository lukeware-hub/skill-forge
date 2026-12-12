#!/usr/bin/env python3
"""Check that a generated skill plugin repo is consistent. Exit 1 listing problems."""
import json
import re
import sys
from pathlib import Path


def load_json(path, problems):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        problems.append(f"{path.name}: missing")
    except json.JSONDecodeError as e:
        problems.append(f"{path.name}: invalid JSON ({e})")
    return None


def frontmatter(text):
    m = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.S)
    if not m:
        return None
    fields = {}
    for line in m.group(1).splitlines():
        k, sep, v = line.partition(":")
        if sep:
            fields[k.strip()] = v.strip()
    return fields


def check(repo):
    repo = Path(repo).resolve()
    problems = []
    plugin = load_json(repo / ".claude-plugin" / "plugin.json", problems)
    market = load_json(repo / ".claude-plugin" / "marketplace.json", problems)
    name = repo.name
    if plugin is not None and plugin.get("name") != name:
        problems.append(f"plugin.json name {plugin.get('name')!r} != repo {name!r}")
    if market is not None:
        if market.get("name") != name:
            problems.append(f"marketplace.json name {market.get('name')!r} != repo {name!r}")
        entries = market.get("plugins") or [{}]
        if entries[0].get("name") != name:
            problems.append(f"marketplace.json plugin name {entries[0].get('name')!r} != repo {name!r}")
        if plugin is not None and entries[0].get("version") != plugin.get("version"):
            problems.append(f"version differs: plugin.json {plugin.get('version')!r} vs "
                            f"marketplace.json {entries[0].get('version')!r}")
    skills = sorted((repo / "skills").glob("*/SKILL.md"))
    if not skills:
        problems.append("skills/*/SKILL.md: none found")
    for s in skills:
        fm = frontmatter(s.read_text(encoding="utf-8"))
        rel = s.relative_to(repo).as_posix()
        if fm is None:
            problems.append(f"{rel}: no frontmatter")
            continue
        for key in ("name", "description"):
            if not fm.get(key):
                problems.append(f"{rel}: frontmatter missing {key}")
    readme = repo / "README.md"
    if not readme.is_file():
        problems.append("README.md: missing")
    else:
        text = readme.read_text(encoding="utf-8")
        if "## Install" not in text:
            problems.append("README.md: missing '## Install'")
        if f"/plugin marketplace add lukeware-hub/{name}" not in text:
            problems.append(f"README.md: missing '/plugin marketplace add lukeware-hub/{name}'")
    if not (repo / "LICENSE").is_file():
        problems.append("LICENSE: missing")
    return problems


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    repo = argv[0] if argv else "."
    problems = check(repo)
    if problems:
        print("Problems:")
        for p in problems:
            print(f"- {p}")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
