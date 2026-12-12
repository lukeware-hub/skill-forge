#!/usr/bin/env python3
"""Record one more source video of an existing generated skill repo (as a private fingerprint) and bump the minor version.

Usage: add_source.py <repo> --url URL

Adds sha256("yt:" + video id) to source_fingerprints in .skill-forge/source.json, bumps the minor version in plugin.json
and marketplace.json and writes a CHANGELOG entry that names nothing ("Improved from a new source."). The url, the
channel and the title are never written anywhere. Refuses a video already recorded, and a repo that still has the
legacy source list (run migrate.py first). Merging the method and updating references/examples.md stay a manual step;
release and tag come after.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from refs import utf8_stdout, extract_id, fingerprint


def bump_minor(version):
    major, minor, _ = (version.split(".") + ["0", "0"])[:3]
    return f"{int(major)}.{int(minor) + 1}.0"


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
    p.add_argument("--url", required=True, help="video url, used only to compute the fingerprint")
    args = p.parse_args(argv)
    repo = Path(args.repo)
    src_file = repo / ".skill-forge" / "source.json"
    if not src_file.is_file():
        print(f"error: {src_file} not found", file=sys.stderr)
        return 1
    src = json.loads(src_file.read_text(encoding="utf-8"))
    if "sources" in src:
        print("error: legacy source.json (it lists urls); run migrate.py first", file=sys.stderr)
        return 1
    vid = extract_id(args.url)
    if not vid:
        print("error: no YouTube video id found in --url", file=sys.stderr)
        return 1
    fp = fingerprint(vid)
    fps = src.setdefault("source_fingerprints", [])
    if fp in fps:
        print("error: that video is already a source of this skill", file=sys.stderr)
        return 1
    fps.append(fp)
    src_file.write_text(json.dumps(src, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    plugin_file = repo / ".claude-plugin" / "plugin.json"
    new = bump_minor(json.loads(plugin_file.read_text(encoding="utf-8"))["version"])
    set_version(plugin_file, new, False)
    set_version(repo / ".claude-plugin" / "marketplace.json", new, True)
    entry = f"## {new}\n\n- Improved from a new source. Method merged and examples updated.\n\n"
    edit_file(repo / "CHANGELOG.md", lambda t: re.sub(r"(# Changelog\n\n)", lambda m: m.group(1) + entry, t, count=1))
    print(f"Recorded the source; version {new}. Merge the method, update references/examples.md, run check_skill.py, "
          f"then commit (message without any reference to the video), push and release v{new}.")
    return 0


if __name__ == "__main__":
    utf8_stdout()
    sys.exit(main())
