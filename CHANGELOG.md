# Changelog

## 0.1.1

- Tech-agnostic principle: generated skills capture the concept (method in tool-neutral stages, capability needed per stage, quality checks, pitfalls); the technology is chosen at run time with the user. SKILL.md step 3 is now "Extract the concept".
- `check_skill.py`: checks the concept headings in the generated `SKILL.md` and fails if a name listed in `.skill-forge/tools.txt` appears outside "Sources"; skill-forge itself is exempt, `--skip-concept` turns it off elsewhere.
- `scaffold.py`: `--summary` and `--summary-pt` (short texts for the manifests and READMEs), `--source "url|channel"` (repeatable; `--source-url` still works), singular or plural source heading, creates `.skill-forge/tools.txt`, no stray blank lines.
- Templates: `SKILL.md.tmpl` has the concept headings; READMEs have "What the agent learns", "Use it", "Limits" and "Examples seen in the source (may be outdated)"; new `trigger-test.md` for an independent subagent.
- Generated skills carry `references/examples.md` (new template `examples.md.tmpl`, created by `scaffold.py`): concrete tools, settings, code, commands and prompt patterns seen in the source plus known alternatives, per stage, each with source and date. The run-time choice step reads it, offers those paths, flags outdated ones and offers to add a new working path in a later version. The README "Examples seen" section now points to it. `check_skill.py` requires the file for concept skills; the tool-name ban still applies only to `SKILL.md`.
- Removed the hardcoded user path from the default folder; LF line endings everywhere; README guidance on languages and the expected `claude plugin validate` info line.

## 0.1.0

- First version: the `skill-forge` skill, `scaffold.py`, `check_skill.py` and the templates for generated skills.
