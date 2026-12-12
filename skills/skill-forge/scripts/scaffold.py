#!/usr/bin/env python3
"""Create the skeleton of a skill-<topic> plugin repo from the templates."""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
REPO_RE = re.compile(r"^skill-[a-z0-9-]+$")
GITIGNORE = "__pycache__/\n*.pyc\n.pytest_cache/\n"
FORGE_VERSION = "0.2.2"
TYPES = ["method", "tool-tutorial", "tips-list", "lecture", "coding"]
TYPE_NOTES = {
    "method": "One concept skill with tool-neutral steps: no product, vendor, model or app names in the steps; "
              "name capabilities instead.",
    "tool-tutorial": "The tool IS the subject, so the steps MAY name it; keep the Other options section for "
                     "alternatives.",
    "tips-list": "One skill per coherent method, or one bundle skill with a tips index. Tool-neutral steps.",
    "lecture": "One skill per coherent method, or one bundle skill with a tips index. Tool-neutral steps.",
    "coding": "Steps include code and commands; hold the code snippets in references/examples.md.",
}
OTHER_OPTIONS = ("## Other options\n\nTools or ways to reach the same result besides the one in the video, "
                 "each with a date; the user chooses at run time.")
TOOLS_TXT = ("# Tool, product, vendor and model names seen in the source video, one per line.\n"
             "# check_skill.py fails if any appears in SKILL.md outside the Sources section.\n")


def render(text, values, as_json=False):
    for key, val in values.items():
        if val == "":
            text = text.replace("{{" + key + "}}\n\n", "")
        if as_json:
            val = json.dumps(val, ensure_ascii=False)[1:-1]
        text = text.replace("{{" + key + "}}", val)
    return text


def parse(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", required=True, help="repo and plugin name, skill-<topic>")
    p.add_argument("--skill", required=True, help="skill name (kebab-case)")
    p.add_argument("--description", required=True)
    p.add_argument("--summary", help="short human summary for plugin.json, marketplace.json and the README "
                                     "(default: the description)")
    p.add_argument("--summary-pt", help="the same summary in Portuguese for README.pt-BR.md (default: --summary)")
    p.add_argument("--source", action="append", default=[], metavar="URL|CHANNEL",
                   help="source video as 'url|channel name', repeatable")
    p.add_argument("--source-url", action="append", default=[], help="source video url only, repeatable")
    p.add_argument("--type", default="method", choices=TYPES, dest="source_type",
                   help="kind of source: method (default), tool-tutorial, tips-list, lecture, coding")
    p.add_argument("--out", required=True, help="folder to create")
    p.add_argument("--version", default="0.1.0")
    p.add_argument("--date", default=datetime.date.today().isoformat(), help="date of the sources (default: today)")
    p.add_argument("--force", action="store_true", help="write into a non-empty folder")
    args = p.parse_args(argv)
    if not REPO_RE.match(args.repo):
        p.error("--repo must match ^skill-[a-z0-9-]+$")
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", args.skill):
        p.error("--skill must be kebab-case")
    return args


def main(argv=None):
    args = parse(argv)
    out = Path(args.out)
    if out.exists() and any(out.iterdir()) and not args.force:
        print(f"error: {out} exists and is not empty (use --force)", file=sys.stderr)
        return 1
    sources = [s.partition("|")[::2] for s in args.source] + [(u, "") for u in args.source_url]
    lines = [f"- <{u.strip()}> ({c.strip()})" if c.strip() else f"- <{u.strip()}>" for u, c in sources]
    plural = len(sources) >= 2
    summary = args.summary or args.description
    values = {
        "repo": args.repo,
        "skill": args.skill,
        "description": args.description,
        "version": args.version,
        "summary": summary,
        "summary_pt": args.summary_pt or summary,
        "source_heading": "Source videos" if plural else "Source video",
        "source_heading_pt": "Vídeos de origem" if plural else "Vídeo de origem",
        "date": args.date,
        "type": args.source_type,
        "type_note": TYPE_NOTES[args.source_type],
        "other_options": OTHER_OPTIONS if args.source_type == "tool-tutorial" else "",
        "source_urls": "\n".join(lines) if lines else "- (none)",
    }
    files = {
        ".claude-plugin/plugin.json": ("plugin.json.tmpl", True),
        ".claude-plugin/marketplace.json": ("marketplace.json.tmpl", True),
        f"skills/{args.skill}/SKILL.md": ("SKILL.md.tmpl", False),
        f"skills/{args.skill}/references/examples.md": ("examples.md.tmpl", False),
        "README.md": ("README.md.tmpl", False),
        "README.pt-BR.md": ("README.pt-BR.md.tmpl", False),
        "CHANGELOG.md": ("CHANGELOG.md.tmpl", False),
        "LICENSE": ("LICENSE", False),
    }
    for rel, (tmpl, as_json) in files.items():
        text = (TEMPLATES / tmpl).read_text(encoding="utf-8")
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        body = render(text, values, as_json).rstrip("\n") + "\n"
        dest.write_text(body, encoding="utf-8", newline="\n")
    (out / ".skill-forge").mkdir(exist_ok=True)
    (out / ".skill-forge" / "tools.txt").write_text(TOOLS_TXT, encoding="utf-8", newline="\n")
    today = values["date"]
    source_json = {"type": args.source_type,
                   "sources": [{"url": u.strip(), "channel": c.strip(), "date": today} for u, c in sources],
                   "forge_version": FORGE_VERSION}
    (out / ".skill-forge" / "source.json").write_text(json.dumps(source_json, indent=2, ensure_ascii=False) + "\n",
                                                      encoding="utf-8", newline="\n")
    (out / ".gitignore").write_text(GITIGNORE, encoding="utf-8", newline="\n")
    print(f"Created {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
