---
name: skill-forge
description: Use when the user gives YouTube link(s) and wants a new skill learned from the video, turned into its own plugin repo with a release ("cria uma skill a partir desse vídeo", "transforma esse vídeo em skill", "aprende isso desse vídeo e cria uma skill", "make a skill from this video"). Reads the video through skill-video-notes, writes the skill in its own words, validates it and publishes lukeware-hub/skill-<topic> with a release and tag.
argument-hint: "<link(s) do YouTube> [pasta de destino]"
---

# skill-forge

Turn what one or more YouTube videos teach into a NEW Claude Code skill, in its own repo `lukeware-hub/skill-<topic>`, with a release and a tag. Scripts are in `scripts/` and templates in `templates/`, in this skill's base directory; call them by full path.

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

## 3. Extract the procedure

- Write the procedure in your own words: when to use it, the steps, the exact commands, the pitfalls. Never copy the transcript or long quotes.
- If several videos disagree, say so and ask which wins.
- Propose, as a multiple-choice question (recommended first, with the reason): the repo name `skill-<topic>` (kebab-case, prefix `skill-`), the skill name, and the description (starts with "Use when", lists trigger phrases in the user's language).
- Do not go on until the user picks.

## 4. Scaffold and write

Default folder: `C:\Users\Administrator\workspace\lukewera-hub\skill-<topic>` (the sibling of the current lukeware-hub folder), or the folder the user names.

```
python <skill dir>/scripts/scaffold.py --repo skill-<topic> --skill <skill> --description "<description>" --source-url <link> [--source-url <link2>] --out <folder>
```

Then replace the placeholder body of `skills/<skill>/SKILL.md` with the procedure, and fill `README.md` and `README.pt-BR.md` (what it does, requirements, use examples, limits). Keep the "Source video" section with every link. The scaffold never overwrites a non-empty folder without `--force`; do not use `--force` without asking.

## 5. Validate

- `python <skill dir>/scripts/check_skill.py <folder>` must print OK.
- `claude plugin validate <folder>` must pass.
- Quick trigger test: a subagent gets only the description and 3 sample user requests (2 that should trigger, 1 that should not) and says which would use the skill. Fix the description if it is wrong.

## 6. Publish (needs the user's explicit yes)

Show the repo name, the visibility (public) and the file list, then ask for a yes in chat. Only then:

```
git init -b main            # if not yet a repo
git add -A
git commit -m "Add skill-<topic> 0.1.0"
gh repo create lukeware-hub/skill-<topic> --public --source . --push
gh release create v0.1.0 --title v0.1.0 --notes "<what the skill does and the source video>"
```

`gh release create` creates the tag. Never force-push.

## 7. Report

Give the repo URL, the release URL and the install commands (Option A and B from the generated README).

## Later versions

Every new version of a generated skill ends with a release and a tag too. A bump updates `plugin.json`, `marketplace.json` and `CHANGELOG.md` together, runs `check_skill.py` again, then commit, push and `gh release create vX.Y.Z`.
