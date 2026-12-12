# skill-forge

English | [Português](README.pt-BR.md)

A Claude Code plugin with one skill, `skill-forge`: give it YouTube link(s) and it turns what the video teaches into a
**new Claude Code skill**, published as its own repo `lukeware-hub/skill-<topic>` with a release and a tag.

```
Você: cria uma skill a partir desse vídeo: https://www.youtube.com/watch?v=<id>
Claude: Nome do repo? [x] skill-<tema> (Recomendado)  [ ] outro
Claude: Publicado: https://github.com/lukeware-hub/skill-<tema> (release v0.1.0)
```

## Contents

- [How it works](#how-it-works)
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

1. **Prechecks** that `skill-video-notes` is installed and `gh` is logged in. If not, it shows the install commands and stops.
2. **Reads each video** through `skill-video-notes` (Markdown note). It offers `skill-video-offline` only when the video depends on what is on screen.
3. **Extracts the procedure** (when to use, steps, commands, pitfalls) in its own words, never copying the transcript, and proposes the repo name `skill-<topic>`, the skill name and the description. You choose from a multiple-choice question.
4. **Scaffolds the repo** with `scripts/scaffold.py` and writes the `SKILL.md` and both READMEs, with a "Source video" section.
5. **Validates** with `scripts/check_skill.py`, `claude plugin validate .` and a quick trigger test in a subagent.
6. **Publishes only after your explicit yes**: commit, `gh repo create lukeware-hub/skill-<topic> --public --source . --push`, then `gh release create v0.1.0` (which creates the tag).
7. **Reports** the repo URL, the release URL and the install commands.

Every generated skill, and every later version of it, ends with a release and a tag. A version bump updates `plugin.json`, `marketplace.json` and `CHANGELOG.md` together.

## Requirements

| Tool | Needed for | Required? |
| --- | --- | --- |
| [Claude Code](https://docs.claude.com/en/docs/claude-code) | runs the plugin | Yes |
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

Then **start a new Claude Code session** (or restart the app) so the skill is loaded. Check it with
`claude plugin list`: you should see `skill-forge@skill-forge`, status enabled.

## Use it

| you ask | what happens |
| --- | --- |
| "cria uma skill a partir desse vídeo: https://www.youtube.com/watch?v=<id>" | one video becomes a skill |
| "transforma esses vídeos em uma skill: https://www.youtube.com/watch?v=<id> https://www.youtube.com/watch?v=<id>" | two videos feed one skill |
| "make a skill from this video and save it in `C:\work\skill-x`" | the repo is created in the folder you name |
| `/skill-forge:skill-forge <link>` | calls the skill by name |

## Where generated skills go

By default in a new folder `skill-<topic>`, next to the current `lukeware-hub` folder (for example
`C:\Users\<you>\workspace\lukewera-hub\skill-<topic>`), or in the folder you name. The scaffold refuses a non-empty folder.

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
- **`gh repo create` says the repo exists**: pick another `skill-<topic>` name.

## Develop and test

```bash
pip install pytest
python -m pytest -q
python skills/skill-forge/scripts/check_skill.py .
claude plugin validate .
```

The tests cover the scaffold (happy path, bad repo name, existing folder) and every check of `check_skill.py`, which also
passes on this repo.

## License

[MIT](LICENSE)
