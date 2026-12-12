#!/usr/bin/env python3
"""Upgrade an existing generated skill repo to the current skill-forge format.

Usage: migrate.py <repo> [--type TYPE] [--version X.Y.Z] [--date YYYY-MM-DD] [--dry-run]

Writes .skill-forge/source.json from the Sources section if missing (urls and the channel in parentheses), adds Cowork
to the README Requirements and Option D (EN and PT) if missing, adds the provenance line (EN in SKILL.md and README.md,
PT in README.pt-BR.md) if missing, then bumps the minor version (or sets --version) in plugin.json and marketplace.json
and adds a CHANGELOG entry. Nothing changed means nothing bumped (idempotent). It does not invent "Agent does:" lines:
--dry-run prints the planned changes and writes nothing. It lists the stages that lack them.
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

from add_source import bump_minor, edit_file, set_version
from scaffold import FORGE_VERSION, TYPES

PROV_EN = "Method summarised in own words; the video belongs to its author."
PROV_PT = "Método resumido com palavras próprias; o vídeo pertence ao seu autor."
REQ_EN = " or Claude Cowork (the Claude desktop app)"
REQ_PT = " ou Claude Cowork (o app desktop do Claude)"
OPT_D_EN = ("**Option D: Claude desktop app / Cowork.** In the app's plugin settings, add the marketplace "
            "`lukeware-hub/{repo}` and install `{repo}`, or ask Claude there: \"install the {repo} plugin from the "
            "lukeware-hub/{repo} marketplace\". The exact menu path may change between app versions; if you do not "
            "find it, use the ask-Claude way.\n")
OPT_D_PT = ("**Opção D: app desktop do Claude / Cowork.** Nas configurações de plugins do app, adicione o "
            "marketplace `lukeware-hub/{repo}` e instale `{repo}`, ou peça ao Claude lá: \"instale o plugin {repo} "
            "do marketplace lukeware-hub/{repo}\". O caminho exato do menu pode mudar entre versões do app; se não "
            "achar, peça ao Claude.\n")
PROV_RE = re.compile(r"v[ií]deos?\s+(?:belongs?\s+to\s+(?:its|their|the)\s+authors?"
                     r"|pertence(?:m)?\s+(?:ao|aos|à|às)\s+(?:seus?|suas?)\s+autor(?:es|as?)?)", re.I)
SOURCE_LINE = re.compile(r"^-\s+<?(https?://[^\s>]+)>?\s*(?:\(([^)]*)\))?\s*$")


def parse_sources(text):
    out = []
    for ln in text.split("\n"):
        m = SOURCE_LINE.match(ln.strip())
        if m and m.group(1) not in [s[0] for s in out]:
            out.append((m.group(1), (m.group(2) or "").strip()))
    return out


def has_provenance(text):
    return bool(PROV_RE.search(text))


def add_provenance(text, line, heading_re):
    """Put line after the last source bullet of the sources section, unless the text already says it."""
    if has_provenance(text):
        return text
    lines = text.split("\n")
    start = next((i for i, ln in enumerate(lines) if re.match(heading_re, ln)), None)
    if start is None:
        return text
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"^#{1,6}\s", lines[i])), len(lines))
    last = max((i for i in range(start + 1, end) if lines[i].startswith("- ")), default=start)
    lines[last + 1:last + 1] = ["", line]
    return "\n".join(lines)


def add_cowork(text, repo, pt):
    if "Cowork" in text:
        return text
    req_head = r"^## Requisitos\s*$" if pt else r"^## Requirements\s*$"
    lines = text.split("\n")
    start = next((i for i, ln in enumerate(lines) if re.match(req_head, ln)), None)
    if start is not None:
        i = next((j for j in range(start + 1, len(lines)) if lines[j].startswith("- ")), None)
        if i is not None:
            lines[i] = lines[i].rstrip() + (REQ_PT if pt else REQ_EN)
    text = "\n".join(lines)
    anchors = [r"^Depois \*\*abra", r"^## Como usar"] if pt else [r"^Then \*\*start", r"^## Use it"]
    block = (OPT_D_PT if pt else OPT_D_EN).format(repo=repo) + "\n"
    for a in anchors:
        m = re.search(a, text, re.M)
        if m:
            return text[:m.start()] + block + text[m.start():]
    return text


def stages_without_agent(skill_text):
    parts = re.split(r"^(?=### Stage)", skill_text, flags=re.M)[1:]
    return [p.split("\n", 1)[0].strip() for p in parts if "Agent does:" not in p]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo")
    p.add_argument("--type", default="method", choices=TYPES, dest="source_type")
    p.add_argument("--version")
    p.add_argument("--dry-run", action="store_true", dest="dry_run")
    p.add_argument("--date", default=datetime.date.today().isoformat())
    args = p.parse_args(argv)
    repo = Path(args.repo)
    plugin_file = repo / ".claude-plugin" / "plugin.json"
    skills = sorted((repo / "skills").glob("*/SKILL.md"))
    if not plugin_file.is_file() or not skills:
        print(f"error: {repo} is not a generated skill repo", file=sys.stderr)
        return 1
    plugin = json.loads(plugin_file.read_text(encoding="utf-8"))
    name = plugin["name"]
    changes = []

    src_file = repo / ".skill-forge" / "source.json"
    if not src_file.is_file():
        sources = parse_sources(skills[0].read_text(encoding="utf-8"))
        if not sources and (repo / "README.md").is_file():
            sources = parse_sources((repo / "README.md").read_text(encoding="utf-8"))
        data = {"type": args.source_type,
                "sources": [{"url": u, "channel": c, "date": args.date} for u, c in sources],
                "forge_version": FORGE_VERSION}
        if not args.dry_run:
            src_file.parent.mkdir(exist_ok=True)
            src_file.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
                                newline="\n")
        changes.append(f"wrote .skill-forge/source.json ({len(sources)} sources, type {args.source_type})")

    def tracked(path, fn, what):
        if path.is_file():
            before = path.read_text(encoding="utf-8")
            if fn(before) != before:
                changes.append(what)
                if not args.dry_run:
                    edit_file(path, fn)

    for s in skills:
        tracked(s, lambda t: add_provenance(t, PROV_EN, r"^#{1,6}\s+Sources\s*$"), "provenance line in SKILL.md")
    tracked(repo / "README.md", lambda t: add_provenance(t, PROV_EN, r"^## Source videos?\s*$"),
            "provenance line in README.md")
    tracked(repo / "README.md", lambda t: add_cowork(t, name, False), "Cowork in README.md")
    tracked(repo / "README.pt-BR.md", lambda t: add_provenance(t, PROV_PT, r"^## Vídeos? de origem\s*$"),
            "provenance line in README.pt-BR.md")
    tracked(repo / "README.pt-BR.md", lambda t: add_cowork(t, name, True), "Cowork in README.pt-BR.md")

    if changes and args.dry_run:
        print(f"Would migrate {repo}: " + "; ".join(changes) + ".")
    elif changes:
        new = args.version or bump_minor(plugin["version"])
        set_version(plugin_file, new, False)
        market = repo / ".claude-plugin" / "marketplace.json"
        if market.is_file():
            set_version(market, new, True)
        entry = f"## {new}\n\n- Migrated to the skill-forge {FORGE_VERSION} format: " + "; ".join(changes) + ".\n\n"
        edit_file(repo / "CHANGELOG.md",
                  lambda t: re.sub(r"(# Changelog\n\n)", lambda m: m.group(1) + entry, t, count=1))
        print(f"Migrated {repo}; version {new}: " + "; ".join(changes) + ".")
    else:
        print(f"Nothing to migrate in {repo}.")
    missing = [(s.parent.name, st) for s in skills for st in stages_without_agent(s.read_text(encoding="utf-8"))]
    for skill, stage in missing:
        print(f"needs an 'Agent does:' line (write it by hand): {skill}: {stage}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
