# Fidelity review (run by a SEPARATE subagent, never by the author of the skill)

You compare a generated skill with the note(s) of the source video(s). You did not write the skill.

Read:

1. The note(s) of the video(s): `<note path(s)>`. The notes stay OUTSIDE the skill repo; never copy them or any reference to the video into it.
2. The skill: `skills/<skill>/SKILL.md` and `skills/<skill>/references/examples.md` in `<repo folder>`.

Report three lists, each item with a short quote or pointer to where you found it:

- **Lost**: something the video teaches (a step, a rule, a number, a warning, a tip) that is missing from the skill.
- **Distorted**: something the skill says that changes the meaning, order, limits or numbers of what the video says.
- **Invented**: something in the skill that is not in the video and is not marked "(forge advice)" at the end of its Method bullet.

Also say, for the Method as a whole: could an agent follow it and do what the video teaches, the video's way? Where it could not, say why.

Rules: judge only against the note(s); do not fix anything; do not praise. If a list is empty, write "none". Do not copy long passages from the note; the skill must stay in its own words.

The author fixes every item (adds what was lost, corrects what was distorted, removes or marks what was invented) and runs this review again with a fresh subagent until the three lists are empty. Only then may the skill be published.
