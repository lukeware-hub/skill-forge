import json
from pathlib import Path

import pytest

import check_skill
import scaffold

ROOT = Path(__file__).resolve().parent.parent


def fill(out):
    """Replace every template placeholder of a fresh scaffold with real text."""
    import re
    skill = out / "skills/demo/SKILL.md"
    for f in (skill, out / "README.md", out / "README.pt-BR.md", out / "skills/demo/references/examples.md"):
        t = f.read_text(encoding="utf-8")
        t = re.sub(r"<!--.*?-->\n?", "", t, flags=re.S)
        t = t.replace("After this skill the agent can ... (one sentence).", "After this skill the agent can do it.")
        t = t.replace("Stages. For each: goal, input, output, the capability needed, what the agent does, "
                      "what the person does, quality checks.", "Two stages.")
        t = re.sub(r"<(?![^<>\n]*(?:://|@))[A-Za-z][^<>\n]*>", "Real text", t)
        t = re.sub(r"(^- (?:Goal|Input|Output|Capability needed|Quality checks(?: \([^)]*\))?)):[ \t]*$", r"\1: real", t, flags=re.M)
        f.write_text(t, encoding="utf-8")


@pytest.fixture
def repo(tmp_path):
    out = tmp_path / "skill-demo"
    scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description", "Use when demo.",
                   "--video", "https://youtu.be/x1y2z3a4b5c", "--out", str(out)])
    fill(out)
    return out


def test_passes_on_scaffold(repo):
    assert check_skill.check(repo) == []
    assert check_skill.main([str(repo)]) == 0


def test_passes_on_skill_forge_itself():
    assert check_skill.check(ROOT) == []


def test_missing_concept_headings(repo):
    (repo / "skills/demo/SKILL.md").write_text(
        "---\nname: demo\ndescription: Use when demo.\n---\n\n## Method\n", encoding="utf-8")
    problems = check_skill.check(repo)
    assert any("What the agent learns" in p for p in problems)
    assert any("Quality checks" in p for p in problems)
    assert not any("heading 'Method'" in p for p in problems)
    assert check_skill.main([str(repo)]) == 1


def test_skip_concept_flag(repo):
    (repo / "skills/demo/SKILL.md").write_text(
        "---\nname: demo\ndescription: Use when demo.\n---\n", encoding="utf-8")
    assert check_skill.check(repo, concept=False) == []
    assert check_skill.main([str(repo), "--skip-concept"]) == 0


def test_tools_file_blocks_tool_names(repo):
    (repo / ".skill-forge/tools.txt").write_text("# names\nAcmeGen\n\nfoo-bar\n", encoding="utf-8")
    skill = repo / "skills/demo/SKILL.md"
    text = skill.read_text(encoding="utf-8")
    skill.write_text(text.replace("## Method", "## Method\n\nRun acmegen now.", 1), encoding="utf-8")
    problems = check_skill.check(repo)
    assert any("AcmeGen" in p for p in problems)
    skill.write_text(text + "\nfoo-bar\n", encoding="utf-8")
    assert any("foo-bar" in p for p in check_skill.check(repo))


def test_tools_file_absent_is_fine(repo):
    (repo / ".skill-forge/tools.txt").unlink()
    assert check_skill.check(repo) == []


def edit_json(path, fn):
    data = json.loads(path.read_text(encoding="utf-8"))
    fn(data)
    path.write_text(json.dumps(data), encoding="utf-8")


def test_bad_json(repo):
    (repo / ".claude-plugin/plugin.json").write_text("{nope", encoding="utf-8")
    assert any("plugin.json" in p for p in check_skill.check(repo))
    assert check_skill.main([str(repo)]) == 1


def test_name_mismatch(repo):
    edit_json(repo / ".claude-plugin/plugin.json", lambda d: d.update(name="other"))
    assert any("name" in p for p in check_skill.check(repo))


def test_version_mismatch(repo):
    edit_json(repo / ".claude-plugin/marketplace.json",
              lambda d: d["plugins"][0].update(version="9.9.9"))
    assert any("version" in p for p in check_skill.check(repo))


def test_skill_missing_frontmatter(repo):
    (repo / "skills/demo/SKILL.md").write_text("# no frontmatter\n", encoding="utf-8")
    assert any("SKILL.md" in p for p in check_skill.check(repo))


def test_skill_missing_description(repo):
    (repo / "skills/demo/SKILL.md").write_text("---\nname: demo\n---\nbody\n", encoding="utf-8")
    assert any("description" in p for p in check_skill.check(repo))


def test_no_skill(repo):
    (repo / "skills/demo/SKILL.md").unlink()
    assert any("SKILL.md" in p for p in check_skill.check(repo))


def test_readme_missing_install(repo):
    (repo / "README.md").write_text("# x\n", encoding="utf-8")
    problems = check_skill.check(repo)
    assert any("## Install" in p for p in problems)
    assert any("marketplace add" in p for p in problems)


def test_license_missing(repo):
    (repo / "LICENSE").unlink()
    assert any("LICENSE" in p for p in check_skill.check(repo))


def test_examples_file_required_for_concept(repo):
    (repo / "skills/demo/references/examples.md").unlink()
    problems = check_skill.check(repo)
    assert any("references/examples.md" in p for p in problems)
    assert check_skill.check(repo, concept=False) == []
    assert check_skill.main([str(repo), "--skip-concept"]) == 0


def test_tool_names_allowed_in_examples_file(repo):
    (repo / ".skill-forge/tools.txt").write_text("AcmeGen\n", encoding="utf-8")
    (repo / "skills/demo/references/examples.md").write_text("# Examples\n\nAcmeGen (2026-12-12)\n", encoding="utf-8")
    assert check_skill.check(repo) == []


def make(tmp_path, typ):
    out = tmp_path / "skill-demo"
    scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description", "Use when demo.",
                   "--type", typ, "--video", "https://youtu.be/x1y2z3a4b5c", "--out", str(out)])
    skill = out / "skills/demo/SKILL.md"
    fill(out)
    return out


@pytest.mark.parametrize("typ", ["method", "tool-tutorial", "tips-list", "lecture", "coding"])
def test_fresh_scaffold_of_each_type_passes(tmp_path, typ):
    out = make(tmp_path, typ)
    assert check_skill.check(out) == []
    assert check_skill.main([str(out)]) == 0


def test_stage_requires_agent_does(repo):
    skill = repo / "skills/demo/SKILL.md"
    text = skill.read_text(encoding="utf-8")
    skill.write_text(text.replace("Agent does:", "Agent:"), encoding="utf-8")
    assert any("Agent does:" in p for p in check_skill.check(repo))


def test_every_stage_block_checked(repo):
    skill = repo / "skills/demo/SKILL.md"
    text = skill.read_text(encoding="utf-8")
    skill.write_text(text.replace("## Choosing", "### Stage 2: more\n\n- Goal: x\n\n## Choosing", 1),
                     encoding="utf-8")
    probs = [p for p in check_skill.check(repo) if "Agent does:" in p]
    assert len(probs) == 1 and "Stage 2" in probs[0]


@pytest.mark.parametrize("typ,banned", [("method", True), ("tips-list", True), ("lecture", True),
                                        ("tool-tutorial", False), ("coding", False)])
def test_tool_ban_depends_on_type(tmp_path, typ, banned):
    out = make(tmp_path, typ)
    (out / ".skill-forge/tools.txt").write_text("AcmeGen\n", encoding="utf-8")
    skill = out / "skills/demo/SKILL.md"
    skill.write_text(skill.read_text(encoding="utf-8").replace("## Method", "## Method\n\nUse AcmeGen.", 1),
                     encoding="utf-8")
    assert any("AcmeGen" in p for p in check_skill.check(out)) == banned


def test_tool_tutorial_needs_other_options(tmp_path):
    out = make(tmp_path, "tool-tutorial")
    skill = out / "skills/demo/SKILL.md"
    skill.write_text(skill.read_text(encoding="utf-8").replace("## Other options", "## Misc"), encoding="utf-8")
    assert any("Other options" in p for p in check_skill.check(out))


def test_readme_needs_cowork(repo):
    readme = repo / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8").replace("Cowork", "x"), encoding="utf-8")
    assert any("Cowork" in p for p in check_skill.check(repo))


def test_bad_source_type(repo):
    (repo / ".skill-forge/source.json").write_text('{"type": "nope"}', encoding="utf-8")
    assert any("type" in p for p in check_skill.check(repo))
    (repo / ".skill-forge/source.json").write_text("{bad", encoding="utf-8")
    assert any("source.json" in p for p in check_skill.check(repo))


def test_missing_source_json_defaults_to_method(repo):
    (repo / ".skill-forge/source.json").unlink()
    assert check_skill.check(repo) == []


def test_fresh_unfilled_scaffold_fails(tmp_path):
    out = tmp_path / "skill-demo"
    scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description", "Use when demo.",
                   "--video", "https://youtu.be/x1y2z3a4b5c", "--out", str(out)])
    problems = check_skill.check(out)
    assert any("placeholder" in p or "empty" in p or "guidance" in p or "comment" in p for p in problems)
    assert check_skill.main([str(out)]) == 1


@pytest.mark.parametrize("old,new,needle", [
    ("Real text", "<name>", "placeholder"),
    ("Real text", "{{summary}}", "{{"),
    ("- Goal: real", "- Goal:", "empty 'Goal:'"),
    ("Two stages.", "Stages. For each: goal, input, output", "guidance"),
    ("After this skill the agent can do it.", "After this skill the agent can ... (one sentence).", "guidance"),
    ("Real text", "<!-- note -->", "comment"),
])
def test_each_placeholder_kind_fails_in_skill(repo, old, new, needle):
    skill = repo / "skills/demo/SKILL.md"
    text = skill.read_text(encoding="utf-8")
    assert old in text
    skill.write_text(text.replace(old, new, 1), encoding="utf-8")
    assert any(needle in p and "SKILL.md" in p for p in check_skill.check(repo))


def test_placeholder_in_readme_and_examples_fails(repo):
    for rel in ("README.md", "README.pt-BR.md", "skills/demo/references/examples.md"):
        f = repo / rel
        orig = f.read_text(encoding="utf-8")
        f.write_text(orig + "\n<tool, setting>\n", encoding="utf-8")
        assert any(rel in p and "placeholder" in p for p in check_skill.check(repo))
        f.write_text(orig, encoding="utf-8")
    assert check_skill.check(repo) == []


def test_autolinks_and_code_are_not_placeholders(repo):
    skill = repo / "skills/demo/SKILL.md"
    skill.write_text(skill.read_text(encoding="utf-8") + "\nSee <https://a.b/c> and `<name>` and {{x}} in\n"
                     "```\n<name>\n```\n".replace("{{x}} in", "in"), encoding="utf-8")
    assert check_skill.check(repo) == []


def test_skip_concept_skips_placeholders(tmp_path):
    out = tmp_path / "skill-demo"
    scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description", "Use when demo.",
                   "--video", "https://youtu.be/x1y2z3a4b5c", "--out", str(out)])
    assert check_skill.main([str(out), "--skip-concept"]) == 0


# ---- copyright rule: no reference to the source video anywhere ----

def add(repo, rel, text):
    f = repo / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text((f.read_text(encoding="utf-8") if f.is_file() else "") + text, encoding="utf-8")


@pytest.mark.parametrize("url", ["https://www.youtube.com/watch?v=abc123def45", "https://youtu.be/abc123def45",
                                 "https://youtube.com/shorts/abc123def45", "https://www.youtube.com/@somechannel",
                                 "https://www.youtube.com/watch?t=3&v=abc123def45"])
@pytest.mark.parametrize("rel", ["README.md", "CHANGELOG.md", "skills/demo/references/examples.md",
                                 ".claude-plugin/plugin.json", "notes.txt"])
def test_youtube_url_anywhere_fails(repo, url, rel):
    add(repo, rel, f"\nsee {url}\n")
    assert any(rel in p and "YouTube url" in p for p in check_skill.check(repo))


def test_placeholder_url_is_fine(repo):
    add(repo, "README.md", "\nlike https://www.youtube.com/watch?v=<id> or https://youtu.be/<id>\n")
    assert not any("YouTube" in p for p in check_skill.check(repo))


@pytest.mark.parametrize("heading", ["## Sources", "### Source video", "## Source videos", "## Vídeo de origem",
                                     "## Vídeos de origem", "# SOURCES:"])
def test_sources_heading_fails(repo, heading):
    add(repo, "skills/demo/SKILL.md", f"\n{heading}\n\nx\n")
    assert any("heading" in p for p in check_skill.check(repo))


def test_provenance_line_fails(repo):
    add(repo, "README.md", "\nMethod summarised in own words; the video belongs to its author.\n")
    assert any("provenance" in p for p in check_skill.check(repo))


def test_legacy_source_json_fails_with_ids_and_names(repo):
    (repo / ".skill-forge/source.json").write_text(json.dumps(
        {"type": "method", "sources": [{"url": "https://youtu.be/abc123def45", "channel": "Some Channel",
                                        "date": "2026-01-01"}], "forge_version": "0.2.2"}), encoding="utf-8")
    add(repo, "README.md", "\nid abc123def45 by some channel\n")
    problems = check_skill.check(repo)
    assert any("legacy" in p for p in problems)
    assert any("README.md" in p and "video id" in p for p in problems)
    assert any("README.md" in p and "channel" in p for p in problems)


def test_source_json_forbidden_fields_and_bad_fingerprints(repo):
    (repo / ".skill-forge/source.json").write_text(json.dumps(
        {"type": "method", "url": "x", "source_fingerprints": ["nothex"]}), encoding="utf-8")
    problems = check_skill.check(repo)
    assert any("'url'" in p for p in problems) and any("source_fingerprints" in p for p in problems)


def test_banned_terms_by_hash(repo, capsys):
    assert check_skill.main([str(repo), "--ban", "Cool Channel Name"]) == 0
    banned = (repo / ".skill-forge/banned.txt").read_text(encoding="utf-8")
    assert "cool" not in banned.lower() and len(banned.strip()) == 64
    assert check_skill.main([str(repo), "--ban", "cool  channel NAME"]) == 0
    assert len((repo / ".skill-forge/banned.txt").read_text(encoding="utf-8").split()) == 1
    assert check_skill.check(repo) == []
    add(repo, "skills/demo/references/examples.md", "\nI love the Cool Channel Name, really.\n")
    assert any("banned.txt" in p for p in check_skill.check(repo))
    # a part of the term alone is not the term
    f = repo / "skills/demo/references/examples.md"
    f.write_text(f.read_text(encoding="utf-8").replace("Cool Channel Name", "cool"), encoding="utf-8")
    assert check_skill.check(repo) == []


def test_banned_single_word_and_six_word_terms(repo):
    check_skill.main([str(repo), "--ban", "Zorblax"])
    check_skill.main([str(repo), "--ban", "one two three four five six"])
    add(repo, "README.md", "\nZorblax\n")
    assert any("README.md" in p and "banned" in p for p in check_skill.check(repo))
    (repo / "README.md").write_text((repo / "README.md").read_text(encoding="utf-8").replace("Zorblax", "ok") +
                                    "\nThe one two three four five six end\n", encoding="utf-8")
    assert any("README.md" in p and "banned" in p for p in check_skill.check(repo))


def test_banned_file_must_hold_hashes_and_is_not_scanned(repo):
    (repo / ".skill-forge/banned.txt").write_text("Plain Name\n", encoding="utf-8")
    assert any("sha256" in p for p in check_skill.check(repo))
    (repo / ".skill-forge/banned.txt").write_text("# note\n" + check_skill.term_hash("plain") + "\n", encoding="utf-8")
    assert check_skill.check(repo) == []


def test_ban_needs_a_term(repo, capsys):
    assert check_skill.main([str(repo), "--ban"]) == 1
    assert check_skill.main([str(repo), "--ban", "  "]) == 1


def test_git_folder_is_not_scanned(repo):
    add(repo, ".git/config", "https://youtu.be/abc123def45\n")
    assert check_skill.check(repo) == []


STAGE = "## Method\n\n### Stage 1: act\n\n- Agent does: {line}\n"


@pytest.mark.parametrize("line", [
    "no reading is an instruction to buy.",
    "never send anything without a yes.",
    "nunca publique sem confirmar.",
    "this stage has no external effect, it only reads files.",
    "does not delete anything.",
])
def test_effect_words_in_negations_are_ignored(line):
    assert check_skill.effect_word(STAGE.format(line=line)) is None


def test_effect_words_under_passive_labels_are_ignored():
    body = ("- Agent does: reads the file.\n- Quality checks:\n  - the report is ready to send.\n"
            "- Pitfalls: people buy too early.\n- Safety: delete nothing.\n")
    assert check_skill.effect_word(body) is None


@pytest.mark.parametrize("line,word", [
    ("sends the order to the broker.", "sends"),
    ("Never skip checks. Then publish the page.", "publish"),
    ("pays the invoice through the connector.", "pays"),
])
def test_effect_words_in_actions_are_found(line, word):
    assert check_skill.effect_word(STAGE.format(line=line)) == word


def test_effect_word_after_passive_label_resumes_at_next_field():
    body = "- Quality checks: fine.\n- Agent does: sends it.\n"
    assert check_skill.effect_word(body) == "sends"


def test_ban_title_hashes_every_window(repo, capsys):
    title = "One two three four five six seven"
    assert check_skill.main([str(repo), "--ban-title", title]) == 0
    hashes = (repo / ".skill-forge" / "banned.txt").read_text(encoding="utf-8").split()
    assert len(hashes) == 5 + 4 + 3 + 2
    skill = repo / "skills/demo/SKILL.md"
    skill.write_text(skill.read_text(encoding="utf-8") + "\nA note: two, three; four!\n", encoding="utf-8")
    assert any("banned.txt" in p for p in check_skill.check(repo))
    assert check_skill.main([str(repo), "--ban-title", title]) == 0  # idempotent
    assert (repo / ".skill-forge" / "banned.txt").read_text(encoding="utf-8").split() == hashes


def test_ban_title_ignores_short_windows_and_needs_three_words(repo, capsys):
    assert check_skill.main([str(repo), "--ban-title", "only two"]) == 1
    check_skill.main([str(repo), "--ban-title", "alpha beta gamma delta"])
    skill = repo / "skills/demo/SKILL.md"
    skill.write_text(skill.read_text(encoding="utf-8") + "\nalpha beta is fine\n", encoding="utf-8")
    assert not any("banned.txt" in p for p in check_skill.check(repo))


@pytest.mark.parametrize("phrase", ['Mark with "(forge advice)"', "An unmarked claim", "Structural lines (",
                                    "needs no mark", "need no mark"])
def test_writer_only_phrase_in_generated_skill_fails(repo, phrase):
    f = repo / "skills/demo/SKILL.md"
    f.write_text(f.read_text(encoding="utf-8") + f"\n{phrase} is a writer instruction.\n", encoding="utf-8")
    assert any("writer-only" in p for p in check_skill.check(repo))


@pytest.mark.parametrize("phrase", ["Mark with a flag", "Mark with care", "Structural lines of the plot",
                                    "a structural lines check"])
def test_ordinary_phrases_are_not_writer_only(repo, phrase):
    f = repo / "skills/demo/SKILL.md"
    f.write_text(f.read_text(encoding="utf-8") + f"\n{phrase} is ordinary text.\n", encoding="utf-8")
    assert not any("writer-only" in p for p in check_skill.check(repo))


def test_unfilled_stage_quality_checks_label_fails(repo):
    f = repo / "skills/demo/SKILL.md"
    t = f.read_text(encoding="utf-8").replace("- Quality checks (forge advice unless stated): real",
                                             "- Quality checks (forge advice unless stated):")
    f.write_text(t, encoding="utf-8")
    assert any("Quality checks" in p for p in check_skill.check(repo))
