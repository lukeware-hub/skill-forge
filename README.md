# skill-forge

English | [Português](README.pt-BR.md)

A Claude Code plugin with one skill, `skill-forge`: give it YouTube link(s) and it turns what the video teaches into a
**new Claude Code skill**, published as its own repo `lukeware-hub/skill-<concept>` with a release and a tag.

```
Você: cria uma skill a partir desse vídeo: https://www.youtube.com/watch?v=<id>
Claude: Nome do repo? [x] skill-<tema> (Recomendado)  [ ] outro
Claude: Publicado: https://github.com/lukeware-hub/skill-<tema> (release v0.1.0)
```

## Contents

- [How it works](#how-it-works)
- [Technology-agnostic by design](#technology-agnostic-by-design)
- [Any subject](#any-subject-finance-apis-code-anything)
- [Requirements](#requirements)
- [Install](#install)
- [Use it](#use-it)
- [Where generated skills go](#where-generated-skills-go)
- [Update and uninstall](#update-and-uninstall)
- [Limits](#limits)
- [Troubleshooting](#troubleshooting)
- [Develop and test](#develop-and-test)
- [License](#license)

## How it works

0. **Dedup** (step 0): `scripts/find_skill.py` looks in `lukeware-hub` for the private fingerprint of each video (in `source.json`; the raw id is still matched in older repos) and for a skill of the same concept; a failed search means "unknown", never "not found". Older skills are upgraded first with `scripts/migrate.py`. A known link stops with the name of the skill that has it; a known concept is **improved** (`scripts/add_source.py` records the video as a fingerprint in `source.json`, bumps the minor version, writes a CHANGELOG entry that names nothing and refuses a duplicate; then examples, validation, release and tag) instead of making a new skill.
1. **Prechecks** that `skill-video-notes` is installed and `gh` is logged in. If not, it shows the install commands and stops.
2. **Reads each video** through `skill-video-notes` (Markdown note). It offers `skill-video-offline` only when the video depends on what is on screen.
3. **Classifies the source** (`method`, `tool-tutorial`, `tips-list`, `lecture` or `coding`; stored in `.skill-forge/source.json`) and **extracts the concept** (what the agent learns, the method in tool-neutral stages, quality checks, pitfalls) in its own words, never copying the transcript, and proposes the repo name `skill-<concept>`, the skill name and the description. You choose from a multiple-choice question.
4. **Scaffolds the repo** with `scripts/scaffold.py` and writes the `SKILL.md` and both READMEs, with no section about the video. `SKILL.md` and `README.md` are in English, `README.pt-BR.md` in Portuguese.
5. **Validates** with `scripts/check_skill.py`, `claude plugin validate .`, a **fidelity review** by a separate subagent (`templates/fidelity-review.md`: lists what the skill lost, distorted or invented versus the video note; fixed before publishing) and a trigger test run by a separate subagent (`templates/trigger-test.md`).
6. **Publishes only after your explicit yes in chat**, and then always with a release and a tag: commit, `gh repo create lukeware-hub/skill-<concept> --public --source . --push`, then `gh release create v0.1.0` (which creates the tag).
7. **Reports** the repo URL, the release URL and the install commands.

Every generated skill, and every later version of it, ends with a release and a tag. A version bump updates `plugin.json`, `marketplace.json` and `CHANGELOG.md` together.

## Source types, and the agent does the work

The goal: each link makes a new skill, or improves one, so that Claude Code and Claude Cowork agents can **do** what the video teaches, the video's way, with its tools or other options.

| type | result |
| --- | --- |
| `method` | one concept skill with tool-neutral steps |
| `tool-tutorial` | the steps may name the tool (it is the subject), plus an "Other options" section |
| `tips-list` / `lecture` | one skill per coherent method, or one bundle skill with a tips index (you choose, recommended first) |
| `coding` | steps with code and commands; snippets in `references/examples.md` |

Every stage of a generated skill says what the **agent does** (files, commands, connectors, browser, MCP), what the **person does** (only what the agent cannot: signing in, paying, approving) and what to do **if no tool is available**. Method bullets that do not come from the video end with "(forge advice)". No file of a generated skill names the video, its channel, its author or its title (see the copyright rule below).

## Technology-agnostic by design

A generated skill is never tied to a tool, model, vendor or app. It captures the **concept**: what the agent learns to do, the method in stages, why each stage exists, the quality checks and the pitfalls. Each stage names the *capability* it needs (for example "a text-to-video generator that accepts a start image"). **At run time** the generated skill lists those capabilities, detects what you already have, reads `references/examples.md` and offers those concrete paths as a multiple-choice question (recommended first, with the reason, outdated examples flagged) and **you decide**. A new path that works can be added to `examples.md` in a later version. Concrete things from the method (tools, settings, code, commands, prompt patterns) and known alternatives live only in `references/examples.md`, labelled "(example, as of YYYY-MM)" and non-binding; the README section "Examples (may be outdated)" just points to it. `scripts/check_skill.py` enforces it for `method`, `tips-list` and `lecture`: the names listed in `.skill-forge/tools.txt` must not appear in `SKILL.md` (not enforced for `tool-tutorial` and `coding`); it also requires `references/examples.md`, an "Agent does:" line in every stage and "Cowork" in the README.

## Any subject: finance, APIs, code, anything

The forge works for any topic a source teaches, not only video making. Beyond the source type it also classifies the **domain** (`general`, `finance`, `health`, `legal` or `safety-critical`, stored as `domain` in `.skill-forge/source.json`; `scaffold.py --domain`) and decides whether the skill needs **integrations** (`scaffold.py --with-scripts`).

- **Sensitive domains.** Any domain other than `general` gets a `## Safety` section: not professional advice; no personalised buy, sell, treatment or legal recommendation framed as advice (it presents information, criteria and scenarios and the user decides); a data source and a date for every number; uncertainty flagged; a qualified professional suggested when the stakes are high. `check_skill.py` requires the section.
- **Integrations.** A skill may ship `scripts/` (standard library first) with tests under `tests/`, and an `## Integrations` section: for each external API or service, the capability, how the provider is chosen at run time (options in `references/examples.md`, the user decides), authentication through **environment variables only** (the variable is named, never a value), rate limits and failure handling. `check_skill.py` fails on anything that looks like a secret (`sk-` keys, AWS `AKIA` ids, `ghp_` and `xox` tokens, a literal value in `api_key = "..."`, a committed `.env` file) and requires a `tests/` folder with at least one test when `scripts/` exists. `--with-scripts` creates `scripts/`, `tests/` with a pytest example and the `.env` entries of `.gitignore`.
- **Real-world actions.** A stage with an external effect (orders, money, messages, publishing, deleting, writing to an account) carries a "Confirm with the person before:" line; the generated rule is that nothing runs without an explicit yes in chat for that action, with read-only, sandbox or paper modes as the default. The check is a simple heuristic: a stage that uses the words order, trade, buy, sell, pay, transfer, send, publish or delete must contain that line.

Example 1, a finance skill (domain `finance`): from a source about reading a company's quarterly results, the forge makes a skill whose stages fetch the filings and compute the ratios, an Integrations section for the market-data provider (chosen at run time, the key in an environment variable), a Safety section, and a "Confirm with the person before:" line on any stage that would place an order (paper mode by default).

Example 2, an API skill (domain `general`, with scripts): from a source about syncing orders between two services, the forge makes a skill with tested scripts, one Integrations entry per service (capability, provider options, the environment variable that holds the credential, rate limits, what to do when a call fails) and a confirmation line before any write.

## Copyright rule: no reference to the source video

A generated skill teaches the method in its own words and holds **no reference to the source video**: no video url or id, no channel name, no video title, no author or creator name, no quotes, in any file (`SKILL.md`, `references/examples.md`, READMEs, CHANGELOG, `plugin.json`, `marketplace.json`) and none in the release notes, the repo description or the commit messages. To still avoid duplicates, `.skill-forge/source.json` keeps only a one-way hash of each video id (`source_fingerprints`), which is not a reference. `scripts/check_skill.py` fails on any youtube.com or youtu.be url, a legacy video id, a "Sources" / "Source video(s)" heading, or a term whose hash is in `.skill-forge/banned.txt` (add one with `check_skill.py <repo> --ban "term"`); `scripts/migrate.py` cleans repos made before 0.3.0. Releases, tags and git history made before 0.3.0 are not rewritten.

## Requirements

| Tool | Needed for | Required? |
| --- | --- | --- |
| [Claude Code](https://docs.claude.com/en/docs/claude-code) (a terminal) | runs the forge itself | Yes |
| Claude Cowork (Claude desktop app) | can use the skills the forge makes; the forge itself needs the terminal | Optional |
| `git` and `claude` CLI | commits, `claude plugin validate` | Yes |
| [GitHub CLI](https://cli.github.com) (`gh`), logged in with rights on `lukeware-hub` | creates the repo and the release | Yes |
| Python 3.10+ | runs the scripts (standard library only) | Yes |
| `skill-video-notes` plugin | transcript and notes of the video | Yes |
| `skill-video-offline` plugin | downloads the MP4 to look at frames | Optional |

Install the two companion plugins:

```
claude plugin marketplace add lukeware-hub/skill-video-notes
claude plugin install skill-video-notes@skill-video-notes
claude plugin marketplace add lukeware-hub/skill-video-offline
claude plugin install skill-video-offline@skill-video-offline
```

Log in to GitHub with `gh auth login`.

## Install

**Option A: inside Claude Code** (type these in the chat box):

```
/plugin marketplace add lukeware-hub/skill-forge
/plugin install skill-forge@skill-forge
```

**Option B: from a terminal:**

```
claude plugin marketplace add lukeware-hub/skill-forge
claude plugin install skill-forge@skill-forge
```

**Option C: ask Claude.** Say: "install the skill-forge plugin from the lukeware-hub/skill-forge marketplace".
Claude runs the commands of option B.

**Option D: Claude desktop app / Cowork.** In the app's plugin settings, add the marketplace `lukeware-hub/skill-forge` and install `skill-forge`, or ask Claude there to install it. The exact menu path may change between app versions. Note that the forge needs a terminal with `git`, `gh`, `python` and the `claude` CLI, so run it in Claude Code; the skills it generates do not require those unless their method needs them, and install in Cowork the same way.

Then **start a new Claude Code session** (or restart the app) so the skill is loaded. Check it with
`claude plugin list`: you should see `skill-forge@skill-forge`, status enabled.

## Use it

| you ask | what happens |
| --- | --- |
| "cria uma skill a partir desse vídeo: https://www.youtube.com/watch?v=<id>" | one video becomes a skill |
| "transforma esses vídeos em uma skill: https://www.youtube.com/watch?v=<id1> https://www.youtube.com/watch?v=<id2>" | two videos feed one skill |
| "make a skill from this video and save it in `C:\work\skill-x`" | the repo is created in the folder you name |
| "add this video to the skill-x skill" (a link whose concept already has a skill) | the existing skill is improved: new source, merged method, minor version, release |
| `/skill-forge:skill-forge <link>` | calls the skill by name |

## Where generated skills go

By default in a new folder `skill-<concept>` next to the folder you are working in (the parent of the current
directory), or in the folder you name. The scaffold refuses a non-empty folder.

## Update and uninstall

Update (then start a new session):

```
claude plugin marketplace update skill-forge
claude plugin update skill-forge@skill-forge
```

Uninstall:

```
claude plugin uninstall skill-forge@skill-forge
claude plugin marketplace remove skill-forge
```

## Limits

- Quality depends on the video: a video with no clear procedure gives a thin skill. Claude says so.
- Private, members-only and age-restricted videos are not supported (same as `skill-video-notes`).
- It publishes under `lukeware-hub` and needs rights there.
- Nothing is published without your yes in chat.

## Troubleshooting

- **"skill-video-notes not installed"**: run its install commands above and start a new session.
- **`gh auth status` fails**: run `gh auth login`.
- **"exists and is not empty"**: pick another folder, or ask Claude to use it with `--force` after you confirm.
- **`claude plugin validate` prints an info line about a marketplace and a plugin manifest in one repo**: expected, not a problem.
- **`gh repo create` says the repo exists**: pick another `skill-<concept>` name.

## Develop and test

```bash
pip install pytest
python -m pytest -q
python skills/skill-forge/scripts/check_skill.py .
claude plugin validate .
```

The tests cover the scaffold (every `--type`, `source.json`, bad repo name, existing folder), `add_source.py`, `find_skill.py`, `migrate.py` and every check of `check_skill.py`, which also
passes on this repo.

## License

[MIT](LICENSE)
