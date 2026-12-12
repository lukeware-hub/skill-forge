# Changelog

## 0.4.3

- `check_skill.py` writer-only check narrowed to the exact writer phrases: `Mark with "(forge advice)"`, "an unmarked claim", "Structural lines (", "need no mark" and "needs no mark". Ordinary text such as "mark with a flag" no longer fails a generated skill.

## 0.4.2

- The generated `SKILL.md` no longer carries writer-only instructions: the Method intro keeps the run-time sentence plus one reader sentence ("Lines ending in (forge advice) are guidance added beyond the original method."). The marking rule lives only in skill-forge's own `SKILL.md`. `check_skill.py` fails a generated `SKILL.md` that holds writer-only phrases ("Mark with", "an unmarked claim", "Structural lines", "need no mark").
- Per-stage label pre-filled as "Quality checks (forge advice unless stated):"; items the source really says end with "(from the method)" (documented in `SKILL.md` and the fidelity review; replaces ad-hoc wording).
- Fidelity review severity: each item is tagged major or minor; the loop ends when no major item remains (at most 4 rounds); minor items are listed to the user before publishing. Invented scope is the Goal, Output and Agent does lines and the Method intro, everywhere.
- `scaffold.py` writes a `.gitattributes` with `* text=auto eol=lf`.

## 0.4.1

- Windows and non-ASCII text: `scaffold.py` accepts `--description-file`, `--summary-file` and `--summary-pt-file` (UTF-8 files), and every script forces UTF-8 on its output where the stream allows it. The skill notes the `PYTHONUTF8=1` tip.
- `plugin.json` keywords now come from the skill subject (the repo name) instead of a fixed list.
- `check_skill.py` external-effect heuristic only counts imperative or agent-action sentences: sentences with a negation ("never", "no", "not", "cannot", "nunca", "não") and everything under a stage's "Quality checks", "Pitfalls" or "Safety" lines are ignored. A stage that states it has no external effect needs no "Confirm" line. New tests for false and true positives.
- `check_skill.py --ban-title "<full title>"` stores the hashes of every 3 to 6 word window of a long title.
- "(forge advice)" marks are required only on claims in a stage's Goal, Output and Agent does lines; structural lines need none, and the Quality checks and Pitfalls sections carry one header note, "(forge advice unless stated)". The fidelity review ignores structural lines, restructuring of a lecture into a workflow, and deliberate deviations listed in a local `<note>.deviations.md` kept outside the repo; it runs until the lists are empty, at most 4 rounds, then reports the rest to the user before publishing.
- Skill steps: delete the template comment and guidance sentences when writing the body; the video note's empty placeholders and Reference section are ignorable; exact precheck for `skill-video-notes` (`claude plugin list`, entry enabled, no version pin); the trigger test's should-not request is a nearby but different task in the same domain.

## 0.4.0

- skill-forge works for any subject: a generated skill is no longer limited to video making.
- Integration skills: a generated skill may hold `scripts/` (standard library first) with tests under `tests/`, and an `## Integrations` section (capability, provider chosen at run time, authentication through environment variables only, rate limits, failure handling). `scaffold.py --with-scripts` creates `scripts/`, `tests/` with a pytest example, the section and the `.env` entries of `.gitignore`.
- `check_skill.py` fails on anything that looks like a secret (`sk-` keys, AWS `AKIA` ids, `ghp_` and `xox` tokens, a literal value in `api_key = "..."`, a committed `.env` file) and requires a `tests/` folder with a test when `scripts/` exists, and the Integrations section.
- Sensitive domains: the forge classifies the domain too (`general`, `finance`, `health`, `legal`, `safety-critical`; `scaffold.py --domain`, stored as `domain` in `source.json`). Anything but `general` adds a `## Safety` section (not professional advice, information and scenarios with the user deciding, source and date for every number, uncertainty flagged, a qualified professional for high stakes), required by `check_skill.py`.
- Real-world actions: the generated `SKILL.md` carries the rule that nothing with an external effect runs without an explicit yes in chat, read-only or sandbox by default. `check_skill.py` requires a "Confirm with the person before:" line in a stage that uses the words order, trade, buy, sell, pay, transfer, send, publish or delete.
- `SKILL.md` steps and both READMEs updated, with a finance skill and an API skill as examples.

## 0.3.0

- Copyright rule: a generated skill holds NO reference to its source video: no video url or id, no channel, title or author name, no quotes, in any file (`SKILL.md`, `references/examples.md`, READMEs, CHANGELOG, `plugin.json`, `marketplace.json`) and none in release notes, the repo description or commit messages. The skill teaches the method in its own words only.
- `.skill-forge/source.json` no longer stores url, channel or title: it keeps `source_fingerprints` (sha256 of "yt:" plus the video id, a one-way hash that is not a reference), the type, a date and the forge version. `scaffold.py --video <url>` (repeatable) replaces `--source` and `--source-url` and is used only to compute the fingerprints. The generated files have no Sources section and no provenance line; examples are labelled "(example, as of YYYY-MM)" and "may be outdated".
- `find_skill.py` compares the fingerprints of the given links with `source_fingerprints` (raw ids still match legacy repos). `add_source.py` records a fingerprint, refuses a duplicate, bumps the minor version and writes "Improved from a new source." in the CHANGELOG.
- New `migrate.py` behaviour: converts a legacy repo, computing fingerprints and then removing every YouTube url, Sources section, provenance line, video id line and channel or title mention it can detect; `--dry-run` lists what it would remove; idempotent. The hashes of removed channel and title names go to `.skill-forge/banned.txt`.
- `check_skill.py` now fails on any youtube.com or youtu.be url, a video id or channel name from a legacy `source.json`, a "Sources" / "Source video(s)" / "Vídeos de origem" heading, the old provenance line, and any term listed (as a sha256) in `.skill-forge/banned.txt`; `check_skill.py <repo> --ban "term"` adds a term. The tool-name ban now covers the whole `SKILL.md`.
- `SKILL.md` of skill-forge: states the rule, keeps the notes outside the repo, release notes, descriptions and commit messages name no video; handling of a video with no usable transcript; run-time "Other options" for tool tutorials; language, version and dependencies stated for coding skills; layout of the tips index and "advice only" tips. README: nothing is published without the user's yes, then always a release and a tag.

## 0.2.2

- `migrate.py` fixed: it recognised the old provenance note in every form, so a repo already in the current format got no duplicate line, no version bump and no CHANGELOG entry. New `--dry-run` prints the planned changes and writes nothing.

## 0.2.1

- Step 0 (dedup) fixed: new `scripts/find_skill.py` replaces `gh search code` (which broke on video ids that start with "-" and returned nothing for repos that are not indexed). It lists the `skill-*` repos, reads `.skill-forge/source.json`, `README.md` and `skills/*/SKILL.md` through `gh api` and prints JSON `{url_hits, concept_hits, errors}`; exit 0 nothing found, 2 URL hit, 3 concept hit only, 1 `gh` failure (a failed search is "unknown", never "not found").
- New `scripts/migrate.py` upgrades a skill made before 0.2: writes `.skill-forge/source.json`, adds Cowork to the README Requirements and Option D (EN and PT), bumps the minor version and writes a CHANGELOG entry; idempotent; lists the stages that still lack "Agent does:" instead of inventing them.
- `scaffold.py --date` sets the date in `source.json` (default today); `SKILL.md` and its template state the "(forge advice)" rule more precisely: mark every sentence the source does not support.

## 0.2.0

- Classify the source before extraction: `method`, `tool-tutorial`, `tips-list`, `lecture`, `coding`. The type lives in the new `.skill-forge/source.json` (type, sources with url, channel and date, forge version); `scaffold.py --type` writes it and `check_skill.py` reads it: the tool-name ban applies only to method, tips-list and lecture; a tool-tutorial must have an "Other options" section.
- The agent does the work: every stage of a generated skill has "Agent does:", "Person does:" and "If no tool is available:" lines; `check_skill.py` requires "Agent does:" in each "### Stage" block.
- Claude Cowork: generated READMEs list Claude Cowork and add "Option D: Claude desktop app / Cowork" (the menu path may change); `check_skill.py` requires "Cowork" in the README. The README states that the forge itself needs a terminal with git, gh, python and the claude CLI.
- Dedup and improve: new step 0 checks `lukeware-hub` for the video id and for a skill of the same concept; a known URL stops, a known concept is improved. New `scripts/add_source.py` adds a source to `source.json`, bumps the minor version in plugin.json, marketplace.json and the CHANGELOG, and refuses a duplicate URL.
- Fidelity: Method bullets that are not from the video end with "(forge advice)"; new `templates/fidelity-review.md` (a separate subagent lists lost, distorted and invented items, required before publishing); generated skills carried a provenance note saying the method is summarised in own words and a provenance note was added to the sources sections (removed in 0.3.0).
- `check_skill.py` refuses unfilled template text in `SKILL.md`, `README.md`, `README.pt-BR.md` and `references/examples.md`: unreplaced `{{...}}`, `<name>`-style placeholders, empty "Goal:"/"Agent does:"-type fields, template HTML comments and the template guidance sentences. Skipped for skill-forge itself and with `--skip-concept`.

## 0.1.1

- Tech-agnostic principle: generated skills capture the concept (method in tool-neutral stages, capability needed per stage, quality checks, pitfalls); the technology is chosen at run time with the user. SKILL.md step 3 is now "Extract the concept".
- `check_skill.py`: checks the concept headings in the generated `SKILL.md` and fails if a name listed in `.skill-forge/tools.txt` appears outside "Sources"; skill-forge itself is exempt, `--skip-concept` turns it off elsewhere.
- `scaffold.py`: `--summary` and `--summary-pt` (short texts for the manifests and READMEs), `--source "url|channel"` (repeatable; `--source-url` still works), singular or plural source heading, creates `.skill-forge/tools.txt`, no stray blank lines.
- Templates: `SKILL.md.tmpl` has the concept headings; READMEs have "What the agent learns", "Use it", "Limits" and "Examples seen in the source (may be outdated)"; new `trigger-test.md` for an independent subagent.
- Generated skills carry `references/examples.md` (new template `examples.md.tmpl`, created by `scaffold.py`): concrete tools, settings, code, commands and prompt patterns seen in the source plus known alternatives, per stage, each with source and date. The run-time choice step reads it, offers those paths, flags outdated ones and offers to add a new working path in a later version. The README "Examples seen" section now points to it. `check_skill.py` requires the file for concept skills; the tool-name ban still applies only to `SKILL.md`.
- Removed the hardcoded user path from the default folder; LF line endings everywhere; README guidance on languages and the expected `claude plugin validate` info line.

## 0.1.0

- First version: the `skill-forge` skill, `scaffold.py`, `check_skill.py` and the templates for generated skills.
