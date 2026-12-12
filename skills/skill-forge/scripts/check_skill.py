#!/usr/bin/env python3
"""Check that a generated skill plugin repo is consistent. Exit 1 listing problems.

Usage: check_skill.py [repo] [--skip-concept]
       check_skill.py [repo] --ban "term"   (adds the hash of a channel name, title or author to banned.txt)
       check_skill.py [repo] --ban-title "full title"   (adds the hashes of every 3 to 6 word window of a long title)

The source type is read from .skill-forge/source.json (default "method"): the tool-name ban applies only to
method, tips-list and lecture; tool-tutorial needs an "Other options" heading; every "### Stage" block must
contain "Agent does:"; README.md must mention Cowork.

Unfilled template text (a "{{...}}", a "<name>"-style placeholder, an empty "- Goal:"-type field, an HTML comment
or a template guidance sentence) in SKILL.md, README.md, README.pt-BR.md or references/examples.md fails the check;
it runs on every repo except skill-forge itself (and is turned off by --skip-concept).

Copyright rule (every repo, skill-forge itself included, its tests/ folder aside; .git and .skill-forge/banned.txt are
never scanned): any file holding a youtube.com or youtu.be video or channel url, a video id or channel/title taken from a
legacy source.json, a "Sources" / "Source video(s)" / "Vídeos de origem" heading, the old provenance line, or a term whose sha256 is listed in .skill-forge/banned.txt (one hash per line, made with
`check_skill.py <repo> --ban "term"`; every 1 to 6 word run of the text is hashed and compared) fails the check.

Secret rule (every repo; skill-forge's own tests/ aside): a file holding something that looks like a secret fails the check:
an "sk-" key, an AWS "AKIA" id, a GitHub "ghp_"-style token, a Slack "xox" token, or a literal value in
`api_key = "..."` (also secret, token, password), and a committed `.env` or `.env.*` file (`.env.example` is fine; a `.env` listed in
.gitignore is not scanned). Credentials belong in environment variables, named but never valued.

Integration rule: when skills/<skill>/scripts/ holds files, the repo needs a tests/ folder with at least one test file
(test_*.py, *_test.py or *.test.*), and SKILL.md needs an "Integrations" heading that mentions "environment variable".

Safety rule: .skill-forge/source.json may carry "domain" (general | finance | health | legal | safety-critical, default
general); any other domain than general needs a "## Safety" heading in SKILL.md.

Actions rule (simple heuristic): a "### Stage" block that uses an effect word (order, trade, buy, sell, pay, transfer, send,
publish, delete; whole words, "in order" excluded) must contain a "Confirm with the person before:" line. Only
imperative or agent-action context counts: a sentence with a negation ("never", "no", "not", "n't", "cannot",
"nunca", "não", "nao") is ignored (so "no reading is an instruction to buy" and "this stage has no external effect"
pass), and so is everything under a "Quality checks", "Pitfalls" or "Safety" label inside the stage.

Concept checks (required headings in SKILL.md, tool names from .skill-forge/tools.txt kept out of SKILL.md,
references/examples.md present; the examples file may name tools freely) run
on every repo except skill-forge itself, which is a generator and not a concept skill; --skip-concept turns them
off for any other repo.
"""
import json
import re
import sys
from pathlib import Path

from refs import (HEX64, PROV_RE, SOURCE_HEADING, URL_FIND, ids_in, ngram_hashes, term_hash, title_hashes,
                  utf8_stdout, words)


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
                    "Quality checks", "Pitfalls"]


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
DOMAINS = ["general", "finance", "health", "legal", "safety-critical"]
EFFECT_RE = re.compile(r"(?<!in )\b(orders?|trad(?:e|es|ing)|buy(?:s|ing)?|sell(?:s|ing)?|pay(?:s|ing|ment|ments)?|"
                       r"transfer(?:s|ring)?|send(?:s|ing)?|publish(?:es|ing)?|delet(?:e|es|ing))\b", re.I)
BAN_TYPES = ["method", "tips-list", "lecture"]
NEGATION_RE = re.compile(r"\b(?:never|no|not|cannot|nunca|n[ãa]o|nem)\b|n't\b", re.I)
PASSIVE_LABEL_RE = re.compile(r"^\s*(?:[-*]\s*)?\**(Quality checks|Pitfalls|Safety)\**\s*:?", re.I)
FIELD_LINE_RE = re.compile(r"^[-*]\s*\**(?:Goal|Input|Output|Capability needed|Agent does|Person does|"
                           r"If no tool is available|Confirm with the person before)\**\s*:", re.I)


def effect_word(body):
    """First effect word used in an imperative or agent-action sentence of a stage, or None."""
    passive = False
    for line in body.splitlines():
        if PASSIVE_LABEL_RE.match(line):
            passive = True
        elif FIELD_LINE_RE.match(line):
            passive = False
        if passive:
            continue
        for sentence in re.split(r"(?<=[.!?;])\s+", line):
            if NEGATION_RE.search(sentence):
                continue
            m = EFFECT_RE.search(sentence)
            if m:
                return m.group(0)
    return None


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


WRITER_ONLY_RE = re.compile(
    r"""mark with\s+["\u201c']?\(forge advice\)|an unmarked claim|structural lines \(|needs? no mark""", re.I)


def check_concept(rel, text, tools, source_type="method", domain="general"):
    problems = []
    m = WRITER_ONLY_RE.search(text)
    if m:
        problems.append(f"{rel}: writer-only instruction left in the generated skill ({m.group(0)!r}); "
                        "the marking rule belongs to skill-forge, not to the generated SKILL.md")
    for head, body in stage_blocks(text):
        if "Agent does:" not in body:
            problems.append(f"{rel}: '### {head}' has no 'Agent does:' line")
        word = effect_word(body)
        if word and "Confirm with the person before:" not in body:
            problems.append(f"{rel}: '### {head}' mentions {word!r} (an external effect) but has no "
                            "'Confirm with the person before:' line")
    if domain != "general" and "safety" not in [h.lower() for h, _ in sections(text)]:
        problems.append(f"{rel}: missing heading 'Safety' (domain {domain})")
    if source_type == "tool-tutorial" and "other options" not in [h.lower() for h, _ in sections(text)]:
        problems.append(f"{rel}: missing heading 'Other options' (tool-tutorial)")
    if source_type not in BAN_TYPES:
        tools = []
    heads = [h.lower() for h, _ in sections(text)]
    for need in CONCEPT_HEADINGS:
        if need.lower() not in heads:
            problems.append(f"{rel}: missing heading '{need}'")
    for tool in tools:
        if re.search(r"(?<![\w-])" + re.escape(tool) + r"(?![\w-])", text, re.I):
            problems.append(f"{rel}: tool name {tool!r} (from .skill-forge/tools.txt) in SKILL.md")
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
        if re.search(rf"^\s*[-*]\s*{re.escape(label)}(?: \([^)]*\))?:\s*$", plain, re.M):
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


def read_domain(repo, problems):
    f = repo / ".skill-forge" / "source.json"
    if not f.is_file():
        return "general"
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return "general"
    dom = data.get("domain", "general") if isinstance(data, dict) else "general"
    if dom not in DOMAINS:
        problems.append(f".skill-forge/source.json: domain {dom!r} not one of {', '.join(DOMAINS)}")
        return "general"
    return dom


def read_banned(repo, problems):
    f = repo / ".skill-forge" / "banned.txt"
    if not f.is_file():
        return set()
    hashes = set()
    for ln in f.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        if HEX64.match(ln):
            hashes.add(ln)
        else:
            problems.append(".skill-forge/banned.txt: lines must be sha256 hashes "
                            "(add terms with check_skill.py <repo> --ban \"term\")")
            break
    return hashes


def legacy_refs(repo, problems):
    """(video ids, channel/title/author strings) of an old-format source.json, which must not exist any more."""
    f = repo / ".skill-forge" / "source.json"
    if not f.is_file():
        return [], []
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return [], []
    ids, terms = [], []
    entries = data.get("sources") if isinstance(data, dict) else None
    if entries is not None:
        problems.append(".skill-forge/source.json: legacy format with url/channel/title (run migrate.py)")
        for e in entries if isinstance(entries, list) else []:
            if isinstance(e, dict):
                ids += ids_in(str(e.get("url", "")))
                terms += [str(e[k]) for k in ("channel", "title", "author") if len(str(e.get(k, "")).strip()) >= 3]
    for k in ("url", "channel", "title", "author"):
        if isinstance(data, dict) and k in data:
            problems.append(f".skill-forge/source.json: field {k!r} not allowed (store only source_fingerprints)")
    fps = data.get("source_fingerprints", []) if isinstance(data, dict) else []
    if not isinstance(fps, list) or not all(isinstance(x, str) and HEX64.match(x) for x in fps):
        problems.append(".skill-forge/source.json: source_fingerprints must be a list of sha256 hashes")
    return ids, terms


SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "venv"}


def scan_refs(repo):
    """Copyright rule: no reference to a source video anywhere in the repo."""
    problems = []
    ids, terms = legacy_refs(repo, problems)
    banned = read_banned(repo, problems)
    for f in sorted(repo.rglob("*")):
        rel = f.relative_to(repo)
        if not f.is_file() or SKIP_DIRS & set(rel.parts) or rel.as_posix() == ".skill-forge/banned.txt":
            continue
        if repo.name == "skill-forge" and rel.parts[0] == "tests":
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        r = rel.as_posix()
        if URL_FIND.search(text):
            problems.append(f"{r}: YouTube url (a skill must not reference its source video)")
        if SOURCE_HEADING.search(text):
            problems.append(f"{r}: Sources / Source video(s) / Vídeos de origem heading")
        if PROV_RE.search(text):
            problems.append(f"{r}: provenance line about the video or its author")
        if r != ".skill-forge/source.json":
            for i in ids:
                if i in text:
                    problems.append(f"{r}: a source video id")
            for t in terms:
                if t.lower() in text.lower():
                    problems.append(f"{r}: a source channel/title/author name")
        if banned and banned & ngram_hashes(text):
            problems.append(f"{r}: a term listed in .skill-forge/banned.txt")
    return problems


SECRET_RES = [
    (re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"), "an 'sk-' API key"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "an AWS access key id"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"), "a GitHub token"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"), "a Slack token"),
    (re.compile(r"(?:api[_-]?key|secret|token|passwd|password)[\"']?\s*[=:]\s*[\"'][^\"'\s$<{]{6,}[\"']", re.I),
     "a literal credential value"),
]
ENV_RE = re.compile(r"^\.env(\..+)?$")


def scan_secrets(repo):
    """Secret rule: no key, token or password value and no committed .env file anywhere in the repo."""
    problems = []
    gi = repo / ".gitignore"
    ignored = {ln.strip() for ln in gi.read_text(encoding="utf-8").splitlines()} if gi.is_file() else set()
    for f in sorted(repo.rglob("*")):
        rel = f.relative_to(repo)
        if not f.is_file() or SKIP_DIRS & set(rel.parts):
            continue
        if repo.name == "skill-forge" and rel.parts[0] == "tests":
            continue
        r = rel.as_posix()
        if ENV_RE.match(f.name) and not f.name.endswith((".example", ".sample", ".template")):
            if f.name in ignored or ".env*" in ignored or ".env.*" in ignored:
                continue
            problems.append(f"{r}: a .env file (keep credentials in environment variables; add .env to .gitignore)")
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for rx, what in SECRET_RES:
            if rx.search(text):
                problems.append(f"{r}: looks like a secret ({what}); use an environment variable and name it only")
                break
    return problems


def has_tests(repo):
    d = repo / "tests"
    return d.is_dir() and any(f.is_file() and (re.match(r"^test_.+|.+_test\.\w+$|.+\.test\.\w+$", f.name))
                              for f in d.rglob("*") if not SKIP_DIRS & set(f.relative_to(repo).parts))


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
    domain = read_domain(repo, problems)
    for s in skills:
        body = s.read_text(encoding="utf-8")
        fm = frontmatter(body)
        rel = s.relative_to(repo).as_posix()
        if concept and name != "skill-forge":
            problems.extend(check_concept(rel, body, tools, source_type, domain))
            if not (s.parent / "references" / "examples.md").is_file():
                problems.append(f"{s.parent.relative_to(repo).as_posix()}/references/examples.md: missing")
            else:
                ex = s.parent / "references" / "examples.md"
                problems.extend(check_placeholders(ex.relative_to(repo).as_posix(), ex.read_text(encoding="utf-8")))
            problems.extend(check_placeholders(rel, body))
        scripts = s.parent / "scripts"
        if name != "skill-forge" and scripts.is_dir() and any(f.is_file() for f in scripts.rglob("*")
                                                              if "__pycache__" not in f.parts):
            if not has_tests(repo):
                problems.append(f"{scripts.relative_to(repo).as_posix()}: scripts need a tests/ folder with at least "
                                "one test (test_*.py)")
            m = re.search(r"^## Integrations\s*$(.*?)(?=^## |\Z)", body, re.M | re.S)
            if not m:
                problems.append(f"{rel}: scripts present but missing heading 'Integrations'")
            elif "environment variable" not in m.group(1).lower():
                problems.append(f"{rel}: 'Integrations' must say credentials come from an environment variable")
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
    problems.extend(scan_refs(repo))
    problems.extend(scan_secrets(repo))
    return problems


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    concept = "--skip-concept" not in argv
    args = [a for a in argv if a != "--skip-concept"]
    if "--ban-title" in args:
        i = args.index("--ban-title")
        title = args[i + 1] if i + 1 < len(args) else ""
        rest = args[:i] + args[i + 2:]
        repo = Path(rest[0] if rest else ".")
        if len(words(title)) < 3:
            print("error: --ban-title needs a title of at least 3 words", file=sys.stderr)
            return 1
        f = repo / ".skill-forge" / "banned.txt"
        f.parent.mkdir(exist_ok=True)
        have = f.read_text(encoding="utf-8").splitlines() if f.is_file() else []
        new = [h for h in sorted(title_hashes(title)) if h not in have]
        if new:
            f.write_text("\n".join(have + new) + "\n", encoding="utf-8", newline="\n")
        print(f"Banned {len(new)} title windows (stored as hashes)")
        return 0
    if "--ban" in args:
        i = args.index("--ban")
        term = args[i + 1] if i + 1 < len(args) else ""
        rest = args[:i] + args[i + 2:]
        repo = Path(rest[0] if rest else ".")
        if not term.strip():
            print("error: --ban needs a term", file=sys.stderr)
            return 1
        f = repo / ".skill-forge" / "banned.txt"
        f.parent.mkdir(exist_ok=True)
        have = f.read_text(encoding="utf-8").splitlines() if f.is_file() else []
        h = term_hash(term)
        if h not in have:
            f.write_text("\n".join(have + [h]) + "\n", encoding="utf-8", newline="\n")
        print(f"Banned (stored as a hash): {h[:12]}...")
        return 0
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
    utf8_stdout()
    sys.exit(main())
