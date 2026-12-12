#!/usr/bin/env python3
"""Step 0 of skill-forge: is a YouTube link (or a concept) already a skill in lukeware-hub?

Usage: find_skill.py URL_OR_ID [URL_OR_ID ...] [keyword ...]

Lists the skill-* repos of the owner, reads .skill-forge/source.json, README.md and skills/*/SKILL.md of each through
`gh api` and looks for the video ids. Prints JSON {url_hits, concept_hits, errors}.
Exit 0: found nothing. 2: a URL hit. 3: only a concept hit. 1: gh failed (never read that as "not found").
"""
import argparse
import base64
import json
import re
import subprocess
import sys

OWNER = "lukeware-hub"
FILES = [".skill-forge/source.json", "README.md"]
ID_RE = r"[\w-]{11}"
URL_RES = [r"[?&]v=(" + ID_RE + ")", r"youtu\.be/(" + ID_RE + ")",
           r"/(?:shorts|live|embed|v)/(" + ID_RE + ")"]


def extract_id(arg):
    arg = arg.strip()
    for rx in URL_RES:
        m = re.search(rx, arg)
        if m:
            return m.group(1)
    # a bare token is an id only if it is not a plain lowercase word (so keywords are not taken for ids)
    return arg if re.fullmatch(ID_RE, arg) and not arg.islower() else None


def run_gh(args):
    try:
        p = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8")
    except OSError as e:
        return 127, "", str(e)
    return p.returncode, p.stdout, p.stderr


def is_missing(out, err):
    return "404" in out + err or "Not Found" in out + err


def fetch(gh, repo, path):
    """Return (text, error). A missing file is ("", None); any other failure is an error."""
    code, out, err = gh(["api", f"repos/{OWNER}/{repo}/contents/{path}"])
    if code != 0:
        return ("", None) if is_missing(out, err) else ("", f"{repo}/{path}: {(err or out).strip()[:200]}")
    try:
        return base64.b64decode(json.loads(out)["content"]).decode("utf-8", "replace"), None
    except (ValueError, KeyError, TypeError):
        return "", f"{repo}/{path}: unreadable answer"


def list_dir(gh, repo, path):
    code, out, err = gh(["api", f"repos/{OWNER}/{repo}/contents/{path}"])
    if code != 0:
        return ([], None) if is_missing(out, err) else ([], f"{repo}/{path}: {(err or out).strip()[:200]}")
    try:
        return [e["name"] for e in json.loads(out) if e.get("type") == "dir"], None
    except (ValueError, KeyError, TypeError):
        return [], f"{repo}/{path}: unreadable answer"


def find(ids, keywords, gh=run_gh):
    result = {"url_hits": [], "concept_hits": [], "errors": []}
    code, out, err = gh(["repo", "list", OWNER, "--limit", "500", "--json", "name,description"])
    if code != 0:
        result["errors"].append(f"gh repo list: {(err or out).strip()[:200]}")
        return result, 1
    try:
        repos = [r for r in json.loads(out) if r["name"].startswith("skill-") and r["name"] != "skill-forge"]
    except (ValueError, KeyError, TypeError):
        result["errors"].append("gh repo list: unreadable answer")
        return result, 1
    for r in repos:
        text = f"{r['name']} {r.get('description') or ''}".lower()
        if any(k.lower() in text for k in keywords):
            result["concept_hits"].append(r["name"])
        files = {p: None for p in FILES}
        names, e = list_dir(gh, r["name"], "skills")
        if e:
            result["errors"].append(e)
        for n in names:
            files[f"skills/{n}/SKILL.md"] = None
        for path in files:
            body, e = fetch(gh, r["name"], path)
            if e:
                result["errors"].append(e)
            for i in ids:
                if i in body and not any(h["id"] == i and h["repo"] == r["name"] for h in result["url_hits"]):
                    result["url_hits"].append({"id": i, "repo": r["name"], "file": path})
    if result["url_hits"]:
        return result, 2
    if result["errors"]:
        return result, 1
    return result, 3 if result["concept_hits"] else 0


def main(argv=None, gh=run_gh):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("args", nargs="+", help="YouTube URLs or ids, then concept keywords")
    ns = p.parse_args(argv)
    ids, keywords = [], []
    for a in ns.args:
        i = extract_id(a)
        (ids if i else keywords).append(i or a)
    result, code = find(ids, keywords, gh)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
