#!/usr/bin/env python3
"""Check that a generated skill plugin repo is consistent. Exit 1 listing problems.

Usage: check_skill.py [repo] [--skip-concept]

Concept checks (required headings in SKILL.md, tool names from .skill-forge/tools.txt kept out of SKILL.md outside
Sources, references/examples.md present; the examples file may name tools freely) run
on every repo except skill-forge itself, which is a generator and not a concept skill; --skip-concept turns them
off for any other repo.
"""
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


CONCEPT_HEADINGS = ["What the agent learns", "When to use", "Method", "Choosing the technology (at run time)",
                    "Quality checks", "Pitfalls", "Sources"]


def sections(text):
    """Split a markdown body into (heading, content) pairs; the text before any heading has heading ''."""
    parts, head, buf = [], "", []
    for line in text.splitlines():
        m = re.match(r"^#{1,6}\s+(.*?)\s*$", line)
        if m:
            parts.append((head, "\n".join(buf)))
            head, buf = m.group(1).strip(), []
        else:
            buf.append(line)
    parts.append((head, "\n".join(buf)))
    return parts


def check_concept(rel, text, tools):
    problems = []
    heads = [h.lower() for h, _ in sections(text)]
    for need in CONCEPT_HEADINGS:
        if need.lower() not in heads:
            problems.append(f"{rel}: missing heading '{need}'")
    outside = "\n".join(c for h, c in sections(text) if h.lower() != "sources")
    for tool in tools:
        if re.search(r"(?<![\w-])" + re.escape(tool) + r"(?![\w-])", outside, re.I):
            problems.append(f"{rel}: tool name {tool!r} (from .skill-forge/tools.txt) outside the Sources section")
    return problems


def read_tools(repo):
    f = repo / ".skill-forge" / "tools.txt"
    if not f.is_file():
        return []
    lines = (ln.strip() for ln in f.read_text(encoding="utf-8").splitlines())
    return [ln for ln in lines if ln and not ln.startswith("#")]


def check(repo, concept=True):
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
    tools = read_tools(repo)
    for s in skills:
        body = s.read_text(encoding="utf-8")
        fm = frontmatter(body)
        rel = s.relative_to(repo).as_posix()
        if concept and name != "skill-forge":
            problems.extend(check_concept(rel, body, tools))
            if not (s.parent / "references" / "examples.md").is_file():
                problems.append(f"{s.parent.relative_to(repo).as_posix()}/references/examples.md: missing")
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
    concept = "--skip-concept" not in argv
    args = [a for a in argv if a != "--skip-concept"]
    repo = args[0] if args else "."
    problems = check(repo, concept=concept)
    if problems:
        print("Problems:")
        for p in problems:
            print(f"- {p}")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
