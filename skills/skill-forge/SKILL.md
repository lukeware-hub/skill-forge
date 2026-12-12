---
name: skill-forge
description: Use when the user gives YouTube link(s) and wants a new skill learned from the video, turned into its own plugin repo with a release ("cria uma skill a partir desse vídeo", "transforma esse vídeo em skill", "aprende isso desse vídeo e cria uma skill", "make a skill from this video"). Reads the video through skill-video-notes, classifies it, writes the skill in its own words (or improves an existing one), validates it and publishes lukeware-hub/skill-<concept> with a release and tag.
argument-hint: "<link(s) do YouTube> [pasta de destino]"
---

# skill-forge

Each YouTube link makes a NEW skill, or IMPROVES an existing one, so Claude Code and Claude Cowork agents can DO what the video teaches or tips: the video's way, with the video's tools or other options. The concept comes first; tools are dated suggestions the user chooses at run time. A new skill lives in its own repo `lukeware-hub/skill-<concept>`, with a release and a tag. Scripts are in `scripts/` and templates in `templates/`, in this skill's base directory; call them by full path.

The forge itself runs in a terminal (Claude Code) with `git`, `gh`, `python` and the `claude` CLI. The skills it generates must NOT require those unless the method needs them, and must work in Claude Code and in Claude Cowork (the Claude desktop app).

## 0. Dedup: is the link already a skill?

Before anything else, with `gh` logged in, run:

```
python <skill dir>/scripts/find_skill.py <url> [<url2> ...] [concept keywords]
```

It lists the `skill-*` repos of `lukeware-hub`, reads `.skill-forge/source.json`, `README.md` and `skills/*/SKILL.md` of each through `gh api` and looks for the video ids (ids that start with "-" work). It prints JSON `{url_hits, concept_hits, errors}`. Exit code 0: nothing found. 2: a URL is already a source. 3: only a concept match (a repo whose name or description has a keyword). 1: `gh` failed. An empty or failed search (exit 1, or `errors` not empty) means "unknown": say so and ask the user; never read it as "not found". Do not use `gh search code` (it breaks on ids that start with "-" and does not index these repos).

- Exit 2 (the video id is already in a skill) -> STOP and say which skill. Do nothing else.
- Exit 3, or no hit but a skill of the same concept exists -> offer to IMPROVE it instead of making a new one (recommended): clone it, read its `source.json`, then in step 3 merge the method from the new video, run `scripts/add_source.py <repo> --url <url> --channel <channel>` (adds the source to `source.json` and the Sources sections, bumps the minor version in `plugin.json` and `marketplace.json`, writes the CHANGELOG entry, refuses a duplicate URL), update `references/examples.md`, validate (step 5), then commit, push and `gh release create vX.Y.0`. Skip step 4 (scaffold).
- Improve an existing skill made before 0.2 (no `source.json`, no Cowork, no provenance line): first run `python <skill dir>/scripts/migrate.py <repo> [--type <type>] [--version X.Y.Z]`. It writes `.skill-forge/source.json` from the Sources section, adds Cowork to the README Requirements and Option D (EN and PT), adds the provenance line, bumps the minor version and writes a CHANGELOG entry; running it again changes nothing. It never invents "Agent does:" lines: it lists the stages that lack them, and you write those by hand.
- Exit 0 and nothing close -> a new skill; go on.

## 1. Precheck

- `claude plugin list` must show `skill-video-notes@skill-video-notes` enabled. `skill-video-offline` is optional.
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

## 3. Classify the source, then extract the concept

**Classify first**, from the note, and tell the user the type (they can correct it). Store it with `scaffold.py --type` (kept in `.skill-forge/source.json`):

| type | what the video is | what to make |
| --- | --- | --- |
| `method` | teaches a way of doing something | one concept skill, tool-neutral steps |
| `tool-tutorial` | teaches one tool | a skill whose steps MAY name the tool (it IS the subject), still with an "Other options" section |
| `tips-list` or `lecture` | many tips, or ideas and advice | one skill per coherent method, or one bundle skill with a tips index: ask the user, recommend one |
| `coding` | shows code | steps include code and commands; `references/examples.md` holds the code snippets |

**Principle: for `method`, `tips-list` and `lecture`, a generated skill teaches a CONCEPT, never a technology.** It is not tied to any tool, model, vendor or app. Those can change next month; the method does not. The technology is chosen at RUN TIME, with the user. `tool-tutorial` and `coding` skills may name their tool or language in the steps.

**The agent does the work.** In every stage, "Agent does:" says what the agent executes itself with the tools it has (files, commands, connectors, browser, MCP); "Person does:" only what it cannot (signing in, paying, approving); "If no tool is available:" gives the fallback. The agent executes every step it has tools for and hands over only the rest.

Write in your own words (never the transcript or long quotes):

- (a) **What the agent learns**: one sentence, "After this skill the agent can ...".
- (b) **The method as stages** (tool-neutral for `method`, `tips-list`, `lecture`). For each stage: goal, input, output, the capability needed, "Agent does:", "Person does:", "If no tool is available:" (for example "a text-to-video generator that accepts a start image", "a TTS engine with a pt-BR voice"), and its quality checks, with the reason the stage exists.
- (c) **Pitfalls**, in neutral terms.
- (d) **The run-time technology choice step**: the generated skill lists the capability each stage needs, detects what the user already has, reads `references/examples.md`, offers those paths as a multiple-choice question (recommended first, with the reason), flags examples that look outdated, and the USER decides. If the user picks a new path that works, it offers to add it to `examples.md` (a later version of the skill, with release and tag).
- (e) **The examples**: everything concrete from the video (tools, settings, code, commands, prompts) plus known alternatives, per stage, each with source and date, for `references/examples.md`.

Mark every sentence of the Method that the source does not support (advice, extra steps, numbers, claims the forge added) with "(forge advice)" at its end; a sentence with no mark is taken as said in the source, so advice added by the forge is never passed off as the video's.

Hard rule for `method`, `tips-list` and `lecture`: no product, vendor, model or app names in the steps of the generated `SKILL.md`. Concrete things (tools, settings, code, commands, prompt patterns) are welcome, but only in `skills/<skill>/references/examples.md`, never in the steps of `SKILL.md`. Write every tool name seen in the video, one per line, in `.skill-forge/tools.txt` of the new repo; `check_skill.py` fails if one appears in `SKILL.md` outside "Sources" (the ban applies only to `SKILL.md` and not to `tool-tutorial` or `coding`; `examples.md` may name tools).

If several videos disagree, say so and ask which wins.

Propose, as a multiple-choice question (recommended first, with the reason): the repo name `skill-<concept>` (kebab-case, prefix `skill-`, a concept name, never a tool name), the skill name, and the description (starts with "Use when", lists trigger phrases in the user's language). Do not go on until the user picks.

## 4. Scaffold and write

Default folder: `skill-<concept>` as a sibling of the folder you are working in (the parent of the current directory), or the folder the user names.

```
python <skill dir>/scripts/scaffold.py --repo skill-<concept> --skill <skill> --description "<description>" --summary "<short human summary>" --summary-pt "<resumo curto>" --type <type> --source "<url>|<channel name>" [--source "<url2>|<channel2>"] --out <folder>
```

Use `python3` where `python` is not available. `--source-url <url>` still works for a link with no channel name. `--type` is one of `method` (default), `tool-tutorial`, `tips-list`, `lecture`, `coding`. `--summary` is the short text used in `plugin.json`, `marketplace.json` and the READMEs; the full description stays only in the `SKILL.md` frontmatter.

Then replace the placeholder body of `skills/<skill>/SKILL.md` with the concept (headings: What the agent learns, When to use, Method, Choosing the technology (at run time), Quality checks, Pitfalls, Sources), fill `.skill-forge/tools.txt`, fill `skills/<skill>/references/examples.md` (the scaffold creates it from a template: one section per stage with "Seen in source" and "Alternatives", every entry with source and date, everything concrete from the video plus known alternatives), and fill the READMEs: what the agent learns, requirements, "Use it" with examples, "Limits" (the README section "Examples seen in the source" only points to `examples.md`). Language: `SKILL.md` and `README.md` in English, `README.pt-BR.md` in Portuguese; the description includes trigger phrases in the user's language. Keep the sources section ("Source video" for one link, "Source videos" for two or more) with every link and the line "Method summarised in own words; the video belongs to its author." The generated READMEs list Claude Code or Claude Cowork and an Option D install for the Claude desktop app (say plainly that the exact menu path may change). The scaffold never overwrites a non-empty folder without `--force`; do not use `--force` without asking.

## 5. Validate

- `python <skill dir>/scripts/check_skill.py <folder>` must print OK (it checks the concept headings, an "Agent does:" line in every stage, `.skill-forge/source.json`, the tool-name ban for the types that have it, `references/examples.md`, and "Cowork" in the README; `--skip-concept` turns the concept checks off).
- `claude plugin validate <folder>` must pass. Its info line about a marketplace and a plugin manifest living in the same repo is expected, not a problem.
- Fidelity review: follow `templates/fidelity-review.md`, run by a SEPARATE subagent that reads the note(s) and the skill and lists what was lost, distorted or invented. Fix every item and run it again with a fresh subagent until the three lists are empty. Do not publish before.
- Trigger test: follow `templates/trigger-test.md`. It must be run by a SEPARATE subagent, never by you as the author: it gets only the description and 3 requests (2 that should trigger, 1 that should not) and answers yes or no for each. Fix the description if an answer is wrong and test again with a fresh subagent.

## 6. Publish (needs the user's explicit yes)

Show the repo name, the visibility (public) and the file list, then ask for a yes in chat. Only then:

```
git init -b main            # if not yet a repo
git add -A
git commit -m "Add skill-<concept> 0.1.0"   # for an improvement: the version add_source.py set
gh repo create lukeware-hub/skill-<concept> --public --source . --push
gh release create v0.1.0 --title v0.1.0 --notes "<what the skill does and the source video>"
```

`gh release create` creates the tag. Never force-push.

## 7. Report

Give the repo URL, the release URL and the install commands (Option A and B from the generated README).

## Later versions

Every new version of a generated skill ends with a release and a tag too. A bump updates `plugin.json`, `marketplace.json` and `CHANGELOG.md` together, runs `check_skill.py` again, then commit, push and `gh release create vX.Y.Z`.
