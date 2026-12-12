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
        t = re.sub(r"(^- (?:Goal|Input|Output|Capability needed|Quality checks)):[ \t]*$", r"\1: real", t, flags=re.M)
        f.write_text(t, encoding="utf-8")


@pytest.fixture
def repo(tmp_path):
    out = tmp_path / "skill-demo"
    scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description", "Use when demo.",
                   "--source-url", "https://youtu.be/x", "--out", str(out)])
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
    # allowed inside Sources
    skill.write_text(text + "\nAcmeGen foo-bar\n", encoding="utf-8")
    assert not any("AcmeGen" in p for p in check_skill.check(repo))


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
                   "--type", typ, "--source", "https://youtu.be/x|Chan", "--out", str(out)])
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
                   "--source", "https://youtu.be/x|Chan", "--out", str(out)])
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
                   "--source", "https://youtu.be/x|Chan", "--out", str(out)])
    assert check_skill.main([str(out), "--skip-concept"]) == 0
