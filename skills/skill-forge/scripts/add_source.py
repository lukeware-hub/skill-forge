#!/usr/bin/env python3
"""Add a source video to an existing generated skill repo and bump its minor version.

Usage: add_source.py <repo> --url URL [--channel NAME] [--date YYYY-MM-DD]

Updates .skill-forge/source.json, the Sources sections of SKILL.md, README.md and README.pt-BR.md, the version in
plugin.json and marketplace.json (minor bump) and CHANGELOG.md. Refuses a URL (or video id) already listed.
Merging the method and updating references/examples.md stay a manual step; release and tag come after.
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path


def video_id(url):
    m = re.search(r"(?:[?&]v=|youtu\.be/|/shorts/|/embed/)([\w-]{3,})", url)
    return m.group(1) if m else None


def bump_minor(version):
    major, minor, _ = (version.split(".") + ["0", "0"])[:3]
    return f"{int(major)}.{int(minor) + 1}.0"


def same(a, b):
    ia, ib = video_id(a), video_id(b)
    return ia == ib if ia and ib else a.strip() == b.strip()


def add_bullet(text, heading_re, line):
    """Insert line after the last bullet of the section whose heading matches; None if no such section."""
    lines = text.split("\n")
    start = next((i for i, ln in enumerate(lines) if re.match(heading_re, ln)), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"^#{1,6}\s", lines[i])), len(lines))
    last = max((i for i in range(start + 1, end) if lines[i].startswith("- ")), default=start)
    lines.insert(last + 1, line)
    return "\n".join(lines)


def edit_file(path, fn):
    text = path.read_text(encoding="utf-8")
    new = fn(text)
    if new is not None and new != text:
        path.write_text(new, encoding="utf-8", newline="\n")


def set_version(path, version, market):
    data = json.loads(path.read_text(encoding="utf-8"))
    (data["plugins"][0] if market else data)["version"] = version
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo")
    p.add_argument("--url", required=True)
    p.add_argument("--channel", default="")
    p.add_argument("--date", default=datetime.date.today().isoformat())
    args = p.parse_args(argv)
    repo = Path(args.repo)
    src_file = repo / ".skill-forge" / "source.json"
    if not src_file.is_file():
        print(f"error: {src_file} not found", file=sys.stderr)
        return 1
    src = json.loads(src_file.read_text(encoding="utf-8"))
    for s in src.get("sources", []):
        if same(s["url"], args.url):
            print(f"error: {args.url} is already a source of this skill ({s['url']})", file=sys.stderr)
            return 1
    url, channel = args.url.strip(), args.channel.strip()
    src.setdefault("sources", []).append({"url": url, "channel": channel, "date": args.date})
    src_file.write_text(json.dumps(src, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    line = f"- <{url}> ({channel})" if channel else f"- <{url}>"

    def readme(heading_re, singular, plural):
        def fn(text):
            out = add_bullet(text, heading_re, line)
            return out.replace(f"## {singular}\n", f"## {plural}\n", 1) if out else out
        return fn

    for skill in sorted((repo / "skills").glob("*/SKILL.md")):
        edit_file(skill, lambda t: add_bullet(t, r"^#{1,6}\s+Sources\s*$", line))
    edit_file(repo / "README.md", readme(r"^## Source videos?\s*$", "Source video", "Source videos"))
    edit_file(repo / "README.pt-BR.md", readme(r"^## Vídeos? de origem\s*$", "Vídeo de origem", "Vídeos de origem"))

    plugin_file = repo / ".claude-plugin" / "plugin.json"
    new = bump_minor(json.loads(plugin_file.read_text(encoding="utf-8"))["version"])
    set_version(plugin_file, new, False)
    set_version(repo / ".claude-plugin" / "marketplace.json", new, True)
    entry = f"## {new}\n\n- Added source video: {line[2:]}. Method merged and examples updated.\n\n"
    edit_file(repo / "CHANGELOG.md", lambda t: re.sub(r"(# Changelog\n\n)", lambda m: m.group(1) + entry, t, count=1))
    print(f"Added {url}; version {new}. Merge the method, update references/examples.md, run check_skill.py, "
          f"then commit, push and release v{new}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
