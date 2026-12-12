# Changelog

## 0.2.2

- `migrate.py` fixed: it now recognises the provenance line in every form (EN singular and plural, pt-BR singular and plural, any case), so a repo already in the current format gets no duplicate line, no version bump and no CHANGELOG entry. New `--dry-run` prints the planned changes and writes nothing.

## 0.2.1

- Step 0 (dedup) fixed: new `scripts/find_skill.py` replaces `gh search code` (which broke on video ids that start with "-" and returned nothing for repos that are not indexed). It lists the `skill-*` repos, reads `.skill-forge/source.json`, `README.md` and `skills/*/SKILL.md` through `gh api` and prints JSON `{url_hits, concept_hits, errors}`; exit 0 nothing found, 2 URL hit, 3 concept hit only, 1 `gh` failure (a failed search is "unknown", never "not found").
- New `scripts/migrate.py` upgrades a skill made before 0.2: writes `.skill-forge/source.json` from the Sources section, adds Cowork to the README Requirements and Option D (EN and PT), adds the provenance line, bumps the minor version and writes a CHANGELOG entry; idempotent; lists the stages that still lack "Agent does:" instead of inventing them.
- `scaffold.py --date` sets the date in `source.json` (default today); `SKILL.md` and its template state the "(forge advice)" rule more precisely: mark every sentence the source does not support.

## 0.2.0

- Classify the source before extraction: `method`, `tool-tutorial`, `tips-list`, `lecture`, `coding`. The type lives in the new `.skill-forge/source.json` (type, sources with url, channel and date, forge version); `scaffold.py --type` writes it and `check_skill.py` reads it: the tool-name ban applies only to method, tips-list and lecture; a tool-tutorial must have an "Other options" section.
- The agent does the work: every stage of a generated skill has "Agent does:", "Person does:" and "If no tool is available:" lines; `check_skill.py` requires "Agent does:" in each "### Stage" block.
- Claude Cowork: generated READMEs list Claude Cowork and add "Option D: Claude desktop app / Cowork" (the menu path may change); `check_skill.py` requires "Cowork" in the README. The README states that the forge itself needs a terminal with git, gh, python and the claude CLI.
- Dedup and improve: new step 0 checks `lukeware-hub` for the video id and for a skill of the same concept; a known URL stops, a known concept is improved. New `scripts/add_source.py` adds a source to `source.json` and the Sources sections, bumps the minor version in plugin.json, marketplace.json and the CHANGELOG, and refuses a duplicate URL.
- Fidelity: Method bullets that are not from the video end with "(forge advice)"; new `templates/fidelity-review.md` (a separate subagent lists lost, distorted and invented items, required before publishing); Sources sections state that the method is summarised in own words and the video belongs to its author.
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
