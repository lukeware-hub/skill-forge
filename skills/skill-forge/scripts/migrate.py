#!/usr/bin/env python3
"""Upgrade an existing generated skill repo to the current skill-forge format (copyright rule: no source references).

Usage: migrate.py <repo> [--type TYPE] [--version X.Y.Z] [--date YYYY-MM-DD] [--dry-run]

1. Fingerprints: every YouTube video id found in the repo (legacy source.json, Sources sections, anywhere in the
   markdown) becomes sha256("yt:" + id) in .skill-forge/source.json, which is rewritten without url, channel or title.
2. Removes, from every markdown file: the Sources / Source video(s) / Vídeos de origem sections, every YouTube url, the
   old provenance line, lines that carry a video id, lines naming a channel or title taken from
   the old source.json or the Sources bullets, and the "Seen in source" wording (examples become "(example, as of
   YYYY-MM)"). The hashes of the channel and title names go to .skill-forge/banned.txt so check_skill.py keeps watching.
3. Adds Cowork to the README Requirements and Option D (EN and PT) if missing.
Then bumps the minor version (or sets --version) in plugin.json and marketplace.json and adds a CHANGELOG entry that
names nothing. Nothing changed means nothing bumped (idempotent). --dry-run prints what it would remove (file, kind,
line numbers; never the text) and writes nothing. It does not invent "Agent does:" lines: it lists the stages that
lack them. Old releases, tags and git history still hold the old references; this tool does not touch them.
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

from add_source import bump_minor, edit_file, set_version
from refs import utf8_stdout, HEX64, PROV_RE, SOURCE_HEADING, URL_TOKEN, fingerprint, ids_in, term_hash
from scaffold import FORGE_VERSION, TYPES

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
SOURCE_LINE = re.compile(r"^-\s+<?https?://[^\s>]+>?\s*(?:\(([^)]*)\))?\s*$")
EXAMPLE_SRC = re.compile(r"\(source:[^()\n]*?,?\s*(?:seen|checked)\s+(\d{4}-\d{2})(?:-\d{2})?\)")
EMPTY_BULLET = re.compile(r"^\s*[-*]\s*[(\[<]*\s*[)\]>]*\s*[.:;,]?\s*$")
WORDING = [("### Seen in source", "### Examples"),
           ("## Examples seen in the source (may be outdated)", "## Examples (may be outdated)"),
           ("## Exemplos vistos na fonte (podem estar desatualizados)", "## Exemplos (podem estar desatualizados)"),
           ("generated from the source video(s):", "generated.")]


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


def source_sections(lines):
    """Line index ranges of the sources sections (heading up to the next heading of the same or a higher level)."""
    out = []
    for i, ln in enumerate(lines):
        m = SOURCE_HEADING.match(ln)
        if m:
            level = len(m.group(1))
            end = next((j for j in range(i + 1, len(lines))
                        if re.match(r"^(#{1,%d})\s" % level, lines[j])), len(lines))
            out.append((i, end))
    return out


def gather(files):
    """Video ids and channel/title names found in the markdown files (before anything is removed)."""
    ids, terms = set(), set()
    for text in files.values():
        ids.update(ids_in(text))
        lines = text.split("\n")
        for a, b in source_sections(lines):
            for ln in lines[a + 1:b]:
                m = SOURCE_LINE.match(ln.strip())
                if m and m.group(1) and len(m.group(1).strip()) >= 3:
                    terms.add(m.group(1).strip())
    return ids, terms


def clean(text, ids, terms):
    """Return (new text, report) with every source reference removed; report is a list of (kind, line numbers)."""
    lines = text.split("\n")
    in_section = {i for a, b in source_sections(lines) for i in range(a, b)}
    found = {}
    out = []
    for i, ln in enumerate(lines):
        if i in in_section:
            found.setdefault("sources section", []).append(i + 1)
            continue
        if ln.lstrip().startswith("- Added source video"):
            found.setdefault("source mention in changelog", []).append(i + 1)
            out.append("- Improved from a new source. Method merged and examples updated.")
            continue
        new = EXAMPLE_SRC.sub(lambda m: f"(example, as of {m.group(1)})", ln)
        had_url = bool(re.search(URL_TOKEN, new))
        if had_url:
            new = re.sub(r"(?<=\S)[ \t]{2,}(?=\S)", " ", re.sub(r"[ \t]+([.,;:)])", r"\1", re.sub(URL_TOKEN, "", new)))
            found.setdefault("youtube url", []).append(i + 1)
        if PROV_RE.search(ln):
            found.setdefault("provenance line", []).append(i + 1)
            continue
        if any(x in new for x in ids):
            found.setdefault("video id line", []).append(i + 1)
            continue
        if any(t.lower() in new.lower() for t in terms):
            found.setdefault("channel/title line", []).append(i + 1)
            continue
        if had_url and (not new.strip() or EMPTY_BULLET.match(new)):
            continue
        for old, repl in WORDING:
            if old in new:
                found.setdefault("source wording", []).append(i + 1)
                new = new.replace(old, repl)
        out.append(new.rstrip() if had_url else new)
    if not found:
        return text, []
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).rstrip("\n") + "\n", list(found.items())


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
    old = json.loads(src_file.read_text(encoding="utf-8")) if src_file.is_file() else {}
    md = {f: f.read_text(encoding="utf-8") for f in sorted(repo.rglob("*.md"))
          if not {".git", ".skill-forge", "node_modules"} & set(f.relative_to(repo).parts)}

    ids, terms = gather(md)
    for e in old.get("sources", []) if isinstance(old.get("sources"), list) else []:
        if isinstance(e, dict):
            ids.update(ids_in(str(e.get("url", ""))))
            terms.update(str(e[k]).strip() for k in ("channel", "title", "author") if len(str(e.get(k, "")).strip()) >= 3)
    fps = [x for x in old.get("source_fingerprints", []) if isinstance(x, str) and HEX64.match(x)]
    new_fps = fps + [fp for fp in sorted(fingerprint(i) for i in ids) if fp not in fps]
    new_data = {"type": old.get("type", args.source_type), "source_fingerprints": new_fps,
                "date": old.get("date") or (old["sources"][0].get("date") if old.get("sources") else None)
                or args.date, "forge_version": FORGE_VERSION}
    if old != new_data:
        changes.append(f"rewrote .skill-forge/source.json (type {new_data['type']}, "
                       f"{len(new_fps)} private fingerprints, no url, channel or title)")
        if not args.dry_run:
            src_file.parent.mkdir(exist_ok=True)
            src_file.write_text(json.dumps(new_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
                                newline="\n")
    details = []
    for f, text in md.items():
        new, report = clean(text, ids, terms)
        rel = f.relative_to(repo).as_posix()
        for kind, nums in report:
            details.append(f"{rel}: {kind} (lines {', '.join(map(str, nums))})")
        if new != text:
            changes.append(f"cleaned {rel}")
            if not args.dry_run:
                f.write_text(new, encoding="utf-8", newline="\n")
        md[f] = new

    def tracked(path, fn, what):
        if path.is_file():
            before = md.get(path) or path.read_text(encoding="utf-8")
            if fn(before) != before:
                changes.append(what)
                if not args.dry_run:
                    edit_file(path, fn)

    tracked(repo / "README.md", lambda t: add_cowork(t, name, False), "Cowork in README.md")
    tracked(repo / "README.pt-BR.md", lambda t: add_cowork(t, name, True), "Cowork in README.pt-BR.md")

    banned_file = repo / ".skill-forge" / "banned.txt"
    have = banned_file.read_text(encoding="utf-8").splitlines() if banned_file.is_file() else []
    add = [h for h in sorted(term_hash(t) for t in terms) if h not in have]
    if add and not args.dry_run:
        banned_file.parent.mkdir(exist_ok=True)
        banned_file.write_text("\n".join(have + add) + "\n", encoding="utf-8", newline="\n")
    if add:
        changes.append(f"banned.txt: {len(add)} hashed term(s)")

    if changes and args.dry_run:
        print(f"Would migrate {repo}: " + "; ".join(changes) + ".")
        for d in details:
            print("  would remove " + d)
    elif changes:
        new = args.version or bump_minor(plugin["version"])
        set_version(plugin_file, new, False)
        market = repo / ".claude-plugin" / "marketplace.json"
        if market.is_file():
            set_version(market, new, True)
        entry = f"## {new}\n\n- Migrated to the skill-forge {FORGE_VERSION} format: removed every reference to the " \
                f"original sources; sources are kept only as private fingerprints.\n\n"
        edit_file(repo / "CHANGELOG.md",
                  lambda t: re.sub(r"(# Changelog\n\n)", lambda m: m.group(1) + entry, t, count=1))
        print(f"Migrated {repo}; version {new}: " + "; ".join(changes) + ".")
        for d in details:
            print("  removed " + d)
    else:
        print(f"Nothing to migrate in {repo}.")
    missing = [(s.parent.name, st) for s in skills for st in stages_without_agent(s.read_text(encoding="utf-8"))]
    for skill, stage in missing:
        print(f"needs an 'Agent does:' line (write it by hand): {skill}: {stage}")
    return 0


if __name__ == "__main__":
    utf8_stdout()
    sys.exit(main())
