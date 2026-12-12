#!/usr/bin/env python3
"""Create the skeleton of a skill-<topic> plugin repo from the templates."""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

from refs import extract_id, fingerprint, utf8_stdout

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
REPO_RE = re.compile(r"^skill-[a-z0-9-]+$")
GITIGNORE = "__pycache__/\n*.pyc\n.pytest_cache/\n"
SCRIPTS_GITIGNORE = ".env\n.env.*\n!.env.example\n"
DOMAINS = ["general", "finance", "health", "legal", "safety-critical"]
SAFETY = """## Safety

This skill works in a sensitive domain ({domain}).

- It is not professional advice. It never gives personalised buy, sell, treatment or legal recommendations framed as advice: it presents information, criteria and scenarios, and the user decides.
- Every number shown comes with its data source and its date.
- Uncertainty is flagged, never hidden.
- For high stakes, the agent suggests a qualified professional."""
INTEGRATIONS = """## Integrations

Credentials come from environment variables only: name the variable, never write a value in any file. Scripts live in `scripts/` (standard library first) and their tests in `tests/`.

### Integration: <capability>

- Capability: <what the external service must do>
- Provider: chosen at run time from the options in `references/examples.md`; the user decides.
- Auth: environment variable <NAME_OF_VARIABLE>, never a value in any file.
- Rate limits: <limits and how the scripts respect them>
- Failure handling: <timeouts, retries, and what the agent tells the person when the service fails>
- Mode: read-only, sandbox or paper mode by default."""
EXAMPLE_SCRIPT = '''"""Example script (standard library only). Replace it with the real integration code."""
import os


def api_key(var="SERVICE_API_KEY"):
    """Read a credential from the environment; never hard-code it."""
    value = os.environ.get(var)
    if not value:
        raise RuntimeError(f"set the environment variable {var}")
    return value
'''
EXAMPLE_TEST = '''import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "SKILL_NAME" / "scripts"))
import example  # noqa: E402


def test_api_key_comes_from_the_environment(monkeypatch):
    monkeypatch.setenv("SERVICE_API_KEY", "from-env")
    assert example.api_key() == "from-env"


def test_missing_variable_is_an_error(monkeypatch):
    monkeypatch.delenv("SERVICE_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        example.api_key()
'''
ACTION_RULE = ("Never execute an action with an external effect (an order or trade, a payment or transfer, a message sent, "
               "something published, deleted or written to an account) without an explicit yes in chat for that action; "
               "a stage that has such an effect carries a \"Confirm with the person before:\" line. Prefer read-only, "
               "sandbox or paper modes by default.")
FORGE_VERSION = "0.4.3"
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
OTHER_OPTIONS = ("## Other options\n\nTools or ways to reach the same result besides the main one, "
                 "each with a date; the user chooses at run time.")
TOOLS_TXT = ("# Tool, product, vendor and model names to keep out of SKILL.md steps, one per line.\n"
             "# check_skill.py fails if any appears in SKILL.md.\n")


RAW_JSON_KEYS = {"keywords"}


def keywords_for(repo):
    """plugin.json keywords come from the skill subject: 'skill' plus the words of the repo name."""
    words = [w for w in repo.split("-") if w and w != "skill"]
    return ", ".join(json.dumps(w) for w in ["skill"] + words)


def render(text, values, as_json=False):
    for key, val in values.items():
        if val == "":
            text = text.replace("{{" + key + "}}\n\n", "")
        if as_json and key not in RAW_JSON_KEYS:
            val = json.dumps(val, ensure_ascii=False)[1:-1]
        text = text.replace("{{" + key + "}}", val)
    return text


def parse(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", required=True, help="repo and plugin name, skill-<topic>")
    p.add_argument("--skill", required=True, help="skill name (kebab-case)")
    p.add_argument("--description", help="what the skill does and when to use it")
    p.add_argument("--description-file", help="UTF-8 file holding the description (use it on Windows with non-ASCII text)")
    p.add_argument("--summary", help="short human summary for plugin.json, marketplace.json and the README "
                                     "(default: the description)")
    p.add_argument("--summary-file", help="UTF-8 file holding the summary (replaces --summary)")
    p.add_argument("--summary-pt", help="the same summary in Portuguese for README.pt-BR.md (default: --summary)")
    p.add_argument("--summary-pt-file", help="UTF-8 file holding the Portuguese summary (replaces --summary-pt)")
    p.add_argument("--video", action="append", default=[], metavar="URL",
                   help="source video url, repeatable; used only to compute a private fingerprint, never written")
    p.add_argument("--type", default="method", choices=TYPES, dest="source_type",
                   help="kind of source: method (default), tool-tutorial, tips-list, lecture, coding")
    p.add_argument("--domain", default="general", choices=DOMAINS,
                   help="sensitive domain: general (default), finance, health, legal, safety-critical; "
                        "anything but general adds a Safety section")
    p.add_argument("--with-scripts", action="store_true",
                   help="create scripts/ (stdlib-first code), tests/ with a pytest example, an Integrations section "
                        "and .env entries in .gitignore")
    p.add_argument("--out", required=True, help="folder to create")
    p.add_argument("--version", default="0.1.0")
    p.add_argument("--date", default=datetime.date.today().isoformat(), help="date of the sources (default: today); its month dates the examples")
    p.add_argument("--force", action="store_true", help="write into a non-empty folder")
    args = p.parse_args(argv)
    for name in ("description", "summary", "summary_pt"):
        path = getattr(args, name + "_file")
        if path:
            try:
                setattr(args, name, Path(path).read_text(encoding="utf-8-sig").strip())
            except OSError as e:
                p.error(f"cannot read --{name.replace('_', '-')}-file: {e}")
    if not args.description:
        p.error("--description or --description-file is required")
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
    fingerprints = []
    for url in args.video:
        vid = extract_id(url)
        if not vid:
            print("error: --video needs a YouTube video url or id", file=sys.stderr)
            return 1
        if fingerprint(vid) not in fingerprints:
            fingerprints.append(fingerprint(vid))
    summary = args.summary or args.description
    values = {
        "repo": args.repo,
        "skill": args.skill,
        "description": args.description,
        "version": args.version,
        "summary": summary,
        "summary_pt": args.summary_pt or summary,
        "month": args.date[:7],
        "keywords": keywords_for(args.repo),
        "type": args.source_type,
        "type_note": TYPE_NOTES[args.source_type],
        "action_rule": ACTION_RULE,
        "safety": SAFETY.format(domain=args.domain) if args.domain != "general" else "",
        "integrations": INTEGRATIONS if args.with_scripts else "",
        "other_options": OTHER_OPTIONS if args.source_type == "tool-tutorial" else "",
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
    source_json = {"type": args.source_type, "source_fingerprints": fingerprints, "date": args.date,
                   "forge_version": FORGE_VERSION, "domain": args.domain}
    (out / ".skill-forge" / "source.json").write_text(json.dumps(source_json, indent=2, ensure_ascii=False) + "\n",
                                                      encoding="utf-8", newline="\n")
    (out / ".gitattributes").write_text("* text=auto eol=lf\n", encoding="utf-8", newline="\n")
    gitignore = GITIGNORE + (SCRIPTS_GITIGNORE if args.with_scripts else "")
    (out / ".gitignore").write_text(gitignore, encoding="utf-8", newline="\n")
    if args.with_scripts:
        scripts = out / "skills" / args.skill / "scripts"
        scripts.mkdir(parents=True, exist_ok=True)
        (scripts / "example.py").write_text(EXAMPLE_SCRIPT, encoding="utf-8", newline="\n")
        (out / "tests").mkdir(exist_ok=True)
        (out / "tests" / "test_example.py").write_text(EXAMPLE_TEST.replace("SKILL_NAME", args.skill),
                                                       encoding="utf-8", newline="\n")
    print(f"Created {out}")
    return 0


if __name__ == "__main__":
    utf8_stdout()
    sys.exit(main())
