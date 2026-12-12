#!/usr/bin/env python3
"""Check that a generated skill plugin repo is consistent. Exit 1 listing problems.

Usage: check_skill.py [repo] [--skip-concept]

The source type is read from .skill-forge/source.json (default "method"): the tool-name ban applies only to
method, tips-list and lecture; tool-tutorial needs an "Other options" heading; every "### Stage" block must
contain "Agent does:"; README.md must mention Cowork.

Unfilled template text (a "{{...}}", a "<name>"-style placeholder, an empty "- Goal:"-type field, an HTML comment
or a template guidance sentence) in SKILL.md, README.md, README.pt-BR.md or references/examples.md fails the check;
it runs on every repo except skill-forge itself (and is turned off by --skip-concept).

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


TYPES = ["method", "tool-tutorial", "tips-list", "lecture", "coding"]
BAN_TYPES = ["method", "tips-list", "lecture"]


def stage_blocks(text):
    """(heading, content) of every '### Stage ...' block, up to the next heading of level 1-3."""
    blocks, head, buf = [], None, []
    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*?)\s*$", line)
        if m and len(m.group(1)) <= 3:
            if head is not None:
                blocks.append((head, "\n".join(buf)))
            head, buf = (m.group(2) if len(m.group(1)) == 3 and re.match(r"Stage\b", m.group(2)) else None), []
        elif head is not None:
            buf.append(line)
    if head is not None:
        blocks.append((head, "\n".join(buf)))
    return blocks


def check_concept(rel, text, tools, source_type="method"):
    problems = []
    for head, body in stage_blocks(text):
        if "Agent does:" not in body:
            problems.append(f"{rel}: '### {head}' has no 'Agent does:' line")
    if source_type == "tool-tutorial" and "other options" not in [h.lower() for h, _ in sections(text)]:
        problems.append(f"{rel}: missing heading 'Other options' (tool-tutorial)")
    if source_type not in BAN_TYPES:
        tools = []
    heads = [h.lower() for h, _ in sections(text)]
    for need in CONCEPT_HEADINGS:
        if need.lower() not in heads:
            problems.append(f"{rel}: missing heading '{need}'")
    outside = "\n".join(c for h, c in sections(text) if h.lower() != "sources")
    for tool in tools:
        if re.search(r"(?<![\w-])" + re.escape(tool) + r"(?![\w-])", outside, re.I):
            problems.append(f"{rel}: tool name {tool!r} (from .skill-forge/tools.txt) outside the Sources section")
    return problems


FIELD_LABELS = ["Goal", "Input", "Output", "Capability needed", "Agent does", "Person does",
                "If no tool is available", "Quality checks"]
GUIDANCE = ["After this skill the agent can ... (one sentence)", "Stages. For each: goal, input, output",
            "Depois desta skill o agente sabe ..."]


def check_placeholders(rel, text):
    """Problems for template text left unfilled in a generated file."""
    problems = []
    if re.search(r"\{\{.*?\}\}", text):
        problems.append(f"{rel}: unreplaced '{{{{...}}}}' placeholder")
    plain = re.sub(r"```.*?```", "", text, flags=re.S)
    plain = re.sub(r"`[^`\n]*`", "", plain)
    if re.search(r"<!--", plain):
        problems.append(f"{rel}: template HTML comment left in place")
    plain = re.sub(r"<!--.*?-->", "", plain, flags=re.S)
    for m in re.finditer(r"<([A-Za-z][^<>\n]*)>", plain):
        if not re.search(r"://|@", m.group(1)):
            problems.append(f"{rel}: placeholder {m.group(0)[:40]!r} not replaced")
            break
    for label in FIELD_LABELS:
        if re.search(rf"^\s*[-*]\s*{re.escape(label)}:\s*$", plain, re.M):
            problems.append(f"{rel}: empty '{label}:' field (template placeholder)")
    for sentence in GUIDANCE:
        if sentence in text:
            problems.append(f"{rel}: template guidance sentence left in place ({sentence[:30]!r}...)")
    return problems


def read_tools(repo):
    f = repo / ".skill-forge" / "tools.txt"
    if not f.is_file():
        return []
    lines = (ln.strip() for ln in f.read_text(encoding="utf-8").splitlines())
    return [ln for ln in lines if ln and not ln.startswith("#")]


def read_type(repo, problems):
    f = repo / ".skill-forge" / "source.json"
    if not f.is_file():
        return "method"
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        problems.append(f".skill-forge/source.json: invalid JSON ({e})")
        return "method"
    typ = data.get("type", "method") if isinstance(data, dict) else None
    if typ not in TYPES:
        problems.append(f".skill-forge/source.json: type {typ!r} not one of {', '.join(TYPES)}")
        return "method"
    return typ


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
    source_type = read_type(repo, problems)
    for s in skills:
        body = s.read_text(encoding="utf-8")
        fm = frontmatter(body)
        rel = s.relative_to(repo).as_posix()
        if concept and name != "skill-forge":
            problems.extend(check_concept(rel, body, tools, source_type))
            if not (s.parent / "references" / "examples.md").is_file():
                problems.append(f"{s.parent.relative_to(repo).as_posix()}/references/examples.md: missing")
            else:
                ex = s.parent / "references" / "examples.md"
                problems.extend(check_placeholders(ex.relative_to(repo).as_posix(), ex.read_text(encoding="utf-8")))
            problems.extend(check_placeholders(rel, body))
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
        if "Cowork" not in text:
            problems.append("README.md: missing 'Cowork' (Claude desktop app install option)")
        if f"/plugin marketplace add lukeware-hub/{name}" not in text:
            problems.append(f"README.md: missing '/plugin marketplace add lukeware-hub/{name}'")
    if concept and name != "skill-forge":
        for rd in ("README.md", "README.pt-BR.md"):
            if (repo / rd).is_file():
                problems.extend(check_placeholders(rd, (repo / rd).read_text(encoding="utf-8")))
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
