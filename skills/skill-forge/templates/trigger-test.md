# Trigger test (run by an independent subagent)

The test must be run by a SEPARATE subagent, never by the author of the skill: the author knows what the skill is
meant to do and would answer from that knowledge, not from the description.

Give the subagent ONLY the prompt below, filled in. Do not give it the skill body, the README or the videos.

```
You decide whether a skill should be used for a request, from its description alone.

Skill description:
"<paste the description from the SKILL.md frontmatter>"

For each request below, answer only "yes" (the skill should be used) or "no", with one short reason:

1. "<request that should trigger, in the user's language>"
2. "<another request that should trigger, worded differently>"
3. "<request that should NOT trigger, on a nearby but different topic>"
```

For request 3 pick a nearby but different task in the same domain (for example, for a skill that builds a budget, a request to explain what inflation is), not something unrelated: an unrelated request proves nothing about the description.

Expected: yes, yes, no. If any answer differs, fix the description (add the missing trigger phrase or narrow it) and
run the test again with a fresh subagent.
