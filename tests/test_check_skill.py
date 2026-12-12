import json
from pathlib import Path

import pytest

import check_skill
import scaffold

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def repo(tmp_path):
    out = tmp_path / "skill-demo"
    scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description", "Use when demo.",
                   "--source-url", "https://youtu.be/x", "--out", str(out)])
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
