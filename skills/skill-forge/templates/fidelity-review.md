# Fidelity review (run by a SEPARATE subagent, never by the author of the skill)

You compare a generated skill with the note(s) of the source video(s). You did not write the skill.

Read:

1. The note(s) of the video(s): `<note path(s)>`. The notes stay OUTSIDE the skill repo; never copy them or any reference to the video into it.
2. The skill: `skills/<skill>/SKILL.md` and `skills/<skill>/references/examples.md` in `<repo folder>`.

Report three lists, each item with a short quote or pointer to where you found it:

- **Lost**: something the video teaches (a step, a rule, a number, a warning, a tip) that is missing from the skill.
- **Distorted**: something the skill says that changes the meaning, order, limits or numbers of what the video says.
- **Invented**: a claim in a Goal, Output or Agent does line of a stage, or in the Method intro, that is not in the video and is not marked "(forge advice)" at its end. Those lines are the only invented scope; apply this the same way everywhere.

Tag every item **major** (changes what an agent would do or say: a lost step, a wrong number, an unmarked invented claim that adds scope) or **minor** (wording, small omissions, nuance that does not change what the agent does).

What NOT to report:

- Structural lines: "Input:", "Capability needed:", "Person does:", "If no tool is available:" and "Confirm with the person before:" lines are scaffolding the forge adds on purpose; do not flag them as invented or unmarked.
- The "Quality checks" and "Pitfalls" sections and each stage's "Quality checks (forge advice unless stated):" line: items are forge advice by default; do not flag them for lacking a mark. An item ending "(from the method)" claims the video says it: check that claim like any other.
- Reordering: a method skill may restructure a lecture or a list of tips into a workflow (gather, do, check, report). Flag only content that was lost, distorted or invented, never a different order or grouping.
- Intentional deviations: the author keeps a list of deliberate differences from the video (for example for safety, tool-neutrality or the copyright rule) in a file next to the note(s), named `<note>.deviations.md`, also outside the repo. Read it and ignore every deviation listed there.

Also say, for the Method as a whole: could an agent follow it and do what the video teaches, the video's way? Where it could not, say why.

Rules: judge only against the note(s); do not fix anything; do not praise. If a list is empty, write "none". Do not copy long passages from the note; the skill must stay in its own words.

The author fixes every major item (adds what was lost, corrects what was distorted, removes or marks what was invented) and runs this review again with a fresh subagent until no major item remains, except for listed deviations. At most 4 rounds: if major items remain after round 4, report them to the user before publishing and let the user decide. Minor items are always listed to the user before publishing; the user decides which to fix. Otherwise the skill may be published when no major item remains.
