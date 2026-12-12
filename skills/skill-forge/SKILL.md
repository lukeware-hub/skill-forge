---
name: skill-forge
description: Use when the user gives YouTube link(s) and wants a new skill learned from the video, turned into its own plugin repo with a release ("cria uma skill a partir desse vídeo", "transforma esse vídeo em skill", "aprende isso desse vídeo e cria uma skill", "make a skill from this video"). Reads the video through skill-video-notes, classifies it, writes the skill in its own words (or improves an existing one), validates it and publishes lukeware-hub/skill-<concept> with a release and tag.
argument-hint: "<link(s) do YouTube> [pasta de destino]"
---

# skill-forge

skill-forge works for ANY subject (video making, investing, programming, API integrations, anything a source teaches). Each YouTube link makes a NEW skill, or IMPROVES an existing one, so Claude Code and Claude Cowork agents can DO what the video teaches or tips: the video's way, with the video's tools or other options. The concept comes first; tools are dated suggestions the user chooses at run time. A new skill lives in its own repo `lukeware-hub/skill-<concept>`, with a release and a tag. Scripts are in `scripts/` and templates in `templates/`, in this skill's base directory; call them by full path.

The forge itself runs in a terminal (Claude Code) with `git`, `gh`, `python` and the `claude` CLI. The skills it generates must NOT require those unless the method needs them, and must work in Claude Code and in Claude Cowork (the Claude desktop app).

## Copyright rule (owner rule, always)

A generated skill must contain NO reference to its source video: no video url or id, no channel name, no video title, no author or creator name, no quotes. Not in `SKILL.md`, `references/examples.md`, the READMEs, `CHANGELOG.md`, `plugin.json`, `marketplace.json`, and not in the release notes, the repo description or any commit message. The skill teaches the method in its own words only; there is no Sources section and no provenance line. Dedup uses a private one-way fingerprint (sha256 of "yt:" plus the video id) kept in `.skill-forge/source.json`, which is not a reference. Keep the video note(s) OUTSIDE the repo; the note's empty Summary and Conclusion placeholders and its Reference section are fine to ignore, and the note is never committed. Write release notes, the repo description and commit messages by describing what the skill does, never where it came from. `check_skill.py` fails on any youtube.com or youtu.be url, a legacy video id, a "Sources" / "Source video(s)" / "Vídeos de origem" heading, and any term hashed in `.skill-forge/banned.txt`: add the video's channel name, title and author there with `python <skill dir>/scripts/check_skill.py <folder> --ban "<term>"` (it stores only the hash) so a slip is caught. For a long title use `--ban-title "<full title>"`: it stores the hashes of every 3 to 6 word window of the title (lowercase, punctuation stripped), so a copied fragment of it is caught too.

## 0. Dedup: is the link already a skill?

Before anything else, with `gh` logged in, run:

```
python <skill dir>/scripts/find_skill.py <url> [<url2> ...] [concept keywords]
```

It lists the `skill-*` repos of `lukeware-hub`, reads `.skill-forge/source.json`, `README.md` and `skills/*/SKILL.md` of each through `gh api` and looks for the fingerprint of each video in `source_fingerprints` (a raw id still matches repos made before 0.3.0; ids that start with "-" work). It prints JSON `{url_hits, concept_hits, errors}`. Exit code 0: nothing found. 2: a URL is already a source. 3: only a concept match (a repo whose name or description has a keyword). 1: `gh` failed. An empty or failed search (exit 1, or `errors` not empty) means "unknown": say so and ask the user; never read it as "not found". Do not use `gh search code` (it breaks on ids that start with "-" and does not index these repos).

- Exit 2 (the video id is already in a skill) -> STOP and say which skill. Do nothing else.
- Exit 3, or no hit but a skill of the same concept exists -> offer to IMPROVE it instead of making a new one (recommended): clone it, read its `source.json`, then in step 3 merge the method from the new video, run `scripts/add_source.py <repo> --url <url>` (adds the fingerprint to `source.json`, bumps the minor version in `plugin.json` and `marketplace.json`, writes a CHANGELOG entry that names nothing, refuses a duplicate; the url is only hashed, never written), update `references/examples.md`, validate (step 5), then commit, push and `gh release create vX.Y.0`. Skip step 4 (scaffold).
- Improve or reuse an existing skill made before 0.3 (url, channel or Sources section in its files, or no Cowork): first run `python <skill dir>/scripts/migrate.py <repo> [--dry-run] [--type <type>] [--version X.Y.Z]`. It computes the fingerprints, rewrites `.skill-forge/source.json` without url, channel or title, REMOVES every YouTube url, Sources / Source video(s) / Vídeos de origem section, provenance line and channel or title mention it can detect (their hashes go to `banned.txt`), adds Cowork to the README Requirements and Option D (EN and PT), bumps the minor version and writes a CHANGELOG entry that names nothing; `--dry-run` lists what it would remove and writes nothing; running it again changes nothing. Old releases, tags and git history still hold the old references: tell the user, do not rewrite history. It never invents "Agent does:" lines: it lists the stages that lack them, and you write those by hand.
- Exit 0 and nothing close -> a new skill; go on.

## 1. Precheck

- Run `claude plugin list` and look for the entry `skill-video-notes@skill-video-notes` with the status "enabled" (no version is required). `skill-video-offline` is optional.
- `gh auth status` must be logged in.
- `python --version` must be 3.10+.

If something required is missing, show its install commands and STOP:

```
claude plugin marketplace add lukeware-hub/skill-video-notes
claude plugin install skill-video-notes@skill-video-notes
claude plugin marketplace add lukeware-hub/skill-video-offline
claude plugin install skill-video-offline@skill-video-offline
gh auth login
```

(the last two plugin lines are only for the optional offline plugin). Tell the user to start a new session after installing.

## 2. Read the video(s)

- For each link, call `skill-video-notes:video-notes` and ask for Markdown. Read the full note.
- Only if the video clearly depends on what is on screen (UI clicks, code shown but not spoken), offer `skill-video-offline:video-offline` to download the MP4 and look at frames. Never download without the user's yes.
- No captions or a failed read: if `video-notes` fails, or the transcript is empty, garbled or in another language than the one you can work in, tell the user plainly and offer two ways forward: `skill-video-offline:video-offline` to get the MP4 and look at frames (only with the user's yes), or a transcript or notes the user pastes. Never invent the method from the title or from what you know of the topic; with no usable material, stop.

## 3. Classify the source, then extract the concept

**Classify first**, from the note, the format AND the domain, and tell the user both (they can correct them). Store them with `scaffold.py --type` and `--domain` (kept in `.skill-forge/source.json`). The format:

| type | what the video is | what to make |
| --- | --- | --- |
| `method` | teaches a way of doing something | one concept skill, tool-neutral steps |
| `tool-tutorial` | teaches one tool | a skill whose steps MAY name the tool (it IS the subject), still with an "Other options" section |
| `tips-list` or `lecture` | many tips, or ideas and advice | one skill per coherent method, or one bundle skill with a tips index: ask the user, recommend one |
| `coding` | shows code | steps include code and commands; `references/examples.md` holds the code snippets |

**Domain**: `general` (default), `finance`, `health`, `legal` or `safety-critical`. For anything but `general`, pass `--domain <domain>`: the template adds a `## Safety` section (not professional advice; no personalised buy, sell, treatment or legal recommendation framed as advice, only information, criteria and scenarios, the user decides; data source and date for every number; uncertainty flagged; a qualified professional for high stakes) and `check_skill.py` requires it. Keep the section when you rewrite the SKILL.md body.

**Integration design** (when the method needs an external API or service): the generated skill may hold `skills/<skill>/scripts/` (standard library first) with tests under `tests/`; scaffold with `--with-scripts` (creates `scripts/`, `tests/` with a pytest example, the `## Integrations` section and the `.env` entries of `.gitignore`). For each external service the Integrations section gives: the capability needed, how the provider is chosen at run time (options in `references/examples.md`, the user decides, like tools), authentication through environment variables ONLY (name the variable, never a value, never a `.env` file in the repo), rate limits and failure handling. `check_skill.py` fails on anything that looks like a secret and on `scripts/` without a test. Run the tests before publishing.

**Real-world actions**: any stage or script with an external effect (sends orders, money, messages, publishes, deletes, writes to an account) gets a "Confirm with the person before:" line in that stage; nothing runs without an explicit yes in chat for that action, and read-only, sandbox or paper modes are the default. `check_skill.py` applies a simple heuristic: a stage that uses the words order, trade, buy, sell, pay, transfer, send, publish or delete in an imperative or agent-action sentence must contain that line. Sentences with a negation ("never", "no", "not", "cannot", "nunca", "não") and everything under a stage's "Quality checks", "Pitfalls" or "Safety" lines are ignored, so "no reading is an instruction to buy" does not trigger it. A stage that states it has "no external effect" needs no "Confirm" line.

**Principle: for `method`, `tips-list` and `lecture`, a generated skill teaches a CONCEPT, never a technology.** It is not tied to any tool, model, vendor or app. Those can change next month; the method does not. The technology is chosen at RUN TIME, with the user. `tool-tutorial` and `coding` skills may name their tool or language in the steps.

**The agent does the work.** In every stage, "Agent does:" says what the agent executes itself with the tools it has (files, commands, connectors, browser, MCP); "Person does:" only what it cannot (signing in, paying, approving); "If no tool is available:" gives the fallback. The agent executes every step it has tools for and hands over only the rest.

Write in your own words (never the transcript or long quotes):

- (a) **What the agent learns**: one sentence, "After this skill the agent can ...".
- (b) **The method as stages** (tool-neutral for `method`, `tips-list`, `lecture`). For each stage: goal, input, output, the capability needed, "Agent does:", "Person does:", "If no tool is available:" (for example "a text-to-video generator that accepts a start image", "a TTS engine with a pt-BR voice"), and its quality checks, with the reason the stage exists.
- (c) **Pitfalls**, in neutral terms.
- (d) **The run-time technology choice step**: the generated skill lists the capability each stage needs, detects what the user already has, reads `references/examples.md`, offers those paths as a multiple-choice question (recommended first, with the reason), flags examples that look outdated, and the USER decides. If the user picks a new path that works, it offers to add it to `examples.md` (a later version of the skill, with release and tag).
- (e) **The examples**: everything concrete from the video (tools, settings, code, commands, prompts) plus known alternatives, per stage, each labelled "(example, as of YYYY-MM)", for `references/examples.md`; never name the video, its channel, author or title there.

Marking rule (for you, the writer; it never goes into the generated `SKILL.md`, which holds only the reader sentence "Lines ending in (forge advice) are guidance added beyond the original method."): mark with "(forge advice)" at its end every claim in a stage's Goal, Output and Agent does lines, and in the Method intro, that the source does not support (advice, extra steps, numbers, claims the forge added); an unmarked claim there is taken as said in the source, so advice added by the forge is never passed off as the source's. Structural lines ("Input:", "Capability needed:", "Person does:", "If no tool is available:", "Confirm with the person before:") need no mark. A stage that has no external effect may say so and needs no "Confirm" line. `check_skill.py` fails a generated `SKILL.md` that keeps writer-only phrases such as these.

Quality checks convention: the Quality checks and Pitfalls sections carry ONE header note, "(forge advice unless stated)", and the scaffold pre-fills each stage's label as "Quality checks (forge advice unless stated):". An item the source really says ends with "(from the method)"; every other item is forge advice by default and needs no mark. A method skill may restructure a lecture into a workflow (gather, do, check, report): that is fine; only lost, distorted or invented content is a defect.

Hard rule for `method`, `tips-list` and `lecture`: no product, vendor, model or app names in the steps of the generated `SKILL.md`. Concrete things (tools, settings, code, commands, prompt patterns) are welcome, but only in `skills/<skill>/references/examples.md`, never in the steps of `SKILL.md`. Write every tool name seen in the video, one per line, in `.skill-forge/tools.txt` of the new repo; `check_skill.py` fails if one appears in `SKILL.md` (the ban applies only to `SKILL.md` and not to `tool-tutorial` or `coding`; `examples.md` may name tools).

Per type:

- `tool-tutorial`: besides the tool's steps, add an explicit run-time step "Other options": the generated skill lists other tools or ways to reach the same result, each with a month, and the user chooses at run time (the scaffold adds the "Other options" section).
- `coding`: before running any code the skill states the language, its version and the dependencies, and, when the tools exist (a shell, an interpreter), runs or tests the code instead of only showing it. If it cannot run it, it says so.
- `tips-list` (and `lecture`) as a bundle skill: the Method holds a "### Tips index" list, one line per tip: number, short name and kind, `stage` (it becomes a "### Stage N: ..." block with the usual fields, "Agent does:" included) or `advice only`. Tips that are only facts, opinions or warnings and have nothing to execute are marked "advice only", listed in the index and in a "### Advice only" bullet list, and get no stage.

If several videos disagree, say so and ask which wins.

Propose, as a multiple-choice question (recommended first, with the reason): the repo name `skill-<concept>` (kebab-case, prefix `skill-`, a concept name, never a tool name), the skill name, and the description (a description of what the skill does, never of where it came from; starts with "Use when", lists trigger phrases in the user's language). Do not go on until the user picks.

## 4. Scaffold and write

Default folder: `skill-<concept>` as a sibling of the folder you are working in (the parent of the current directory), or the folder the user names.

```
python <skill dir>/scripts/scaffold.py --repo skill-<concept> --skill <skill> --description "<description>" --summary "<short human summary>" --summary-pt "<resumo curto>" (or --description-file / --summary-file / --summary-pt-file with a UTF-8 file) --type <type> [--domain <domain>] [--with-scripts] --video "<url>" [--video "<url2>"] --out <folder>
```

Use `python3` where `python` is not available. On Windows, set `PYTHONUTF8=1` before running the scripts (non-ASCII text in arguments then arrives intact; the scripts also force UTF-8 on their own output), or pass the text through the `--*-file` options. `plugin.json` keywords come from the skill subject (the repo name), never a fixed list. `--video` is used only to compute the private fingerprints in `.skill-forge/source.json`; the url is never written to any file. `--domain` is `general` (default), `finance`, `health`, `legal` or `safety-critical`; `--with-scripts` is for skills with integrations. `--type` is one of `method` (default), `tool-tutorial`, `tips-list`, `lecture`, `coding`. `--summary` is the short text used in `plugin.json`, `marketplace.json` and the READMEs; the full description stays only in the `SKILL.md` frontmatter.

Then delete the template HTML comment at the top of the body and the guidance sentences ("After this skill the agent can ... (one sentence)." and the "Stages. For each: ..." line), and replace the placeholder body of `skills/<skill>/SKILL.md` with the concept (headings: What the agent learns, When to use, Method, Choosing the technology (at run time), Quality checks, Pitfalls; no Sources section), fill `.skill-forge/tools.txt`, fill `skills/<skill>/references/examples.md` (the scaffold creates it from a template: one section per stage with "Examples" and "Alternatives", every entry labelled "(example, as of YYYY-MM)", everything concrete from the method plus known alternatives, and a note that they may be outdated), and fill the READMEs: what the agent learns, requirements, "Use it" with examples, "Limits" (the README section "Examples (may be outdated)" only points to `examples.md`). Language: `SKILL.md` and `README.md` in English, `README.pt-BR.md` in Portuguese; the description includes trigger phrases in the user's language. Do not add any section, line or link that names the video, its channel, its author or its title. The generated READMEs list Claude Code or Claude Cowork and an Option D install for the Claude desktop app (say plainly that the exact menu path may change). The scaffold never overwrites a non-empty folder without `--force`; do not use `--force` without asking.

## 5. Validate

- `python <skill dir>/scripts/check_skill.py <folder>` must print OK (it checks the concept headings, the `## Safety` section for a non-general domain, the "Confirm with the person before:" line for stages with an external effect, secrets, `tests/` when `scripts/` exists, an "Agent does:" line in every stage, `.skill-forge/source.json`, the copyright rule (no url, id, Sources heading or banned term anywhere), the tool-name ban for the types that have it, `references/examples.md`, and "Cowork" in the README; `--skip-concept` turns the concept checks off).
- `claude plugin validate <folder>` must pass. Its info line about a marketplace and a plugin manifest living in the same repo is expected, not a problem.
- Fidelity review: follow `templates/fidelity-review.md`, run locally by a SEPARATE subagent that reads the note(s) (kept outside the repo, never committed) and the skill and lists what was lost, distorted or invented, each item tagged major or minor. It ignores structural lines, reordering into a workflow and the deviations listed in the local file `<note>.deviations.md` next to the note (outside the repo, never committed). Where the forge deliberately departs from the video (for safety, tool-neutrality or the copyright rule), write that departure there, never in the repo (no source references allowed). Fix every other item and run the review again with a fresh subagent until no major item remains, at most 4 rounds; if major items remain after round 4, report them to the user before publishing. Minor items are listed to the user before publishing. Do not publish before.
- Trigger test: follow `templates/trigger-test.md`. It must be run by a SEPARATE subagent, never by you as the author: it gets only the description and 3 requests (2 that should trigger, 1 that should not) and answers yes or no for each. Fix the description if an answer is wrong and test again with a fresh subagent.

## 6. Publish (needs the user's explicit yes)

Show the repo name, the repo description, the visibility (public), the file list and the commit message and release notes you will use (none of them may name the video, channel, author or title), then ask for a yes in chat. Nothing is published without it; after the yes, every publish ends with a release and a tag. Run `check_skill.py` once more right before. Then:

```
git init -b main            # if not yet a repo
git add -A
git commit -m "Add skill-<concept> 0.1.0"   # for an improvement: the version add_source.py set
gh repo create lukeware-hub/skill-<concept> --public --source . --push --description "<what the skill does>"
gh release create v0.1.0 --title v0.1.0 --notes "<what the skill does; no video, channel, author or title>"
```

`gh release create` creates the tag. Never force-push.

## 7. Report

Give the repo URL, the release URL and the install commands (Option A and B from the generated README).

## Later versions

Every new version of a generated skill ends with a release and a tag too. A bump updates `plugin.json`, `marketplace.json` and `CHANGELOG.md` together, runs `check_skill.py` again, then commit, push and `gh release create vX.Y.Z`.
