import json

import pytest

import scaffold


def run(out, **kw):
    args = ["--repo", kw.get("repo", "skill-demo"), "--skill", kw.get("skill", "demo"),
            "--description", kw.get("description", 'Use when the user says "demo".'),
            "--source-url", "https://www.youtube.com/watch?v=abc",
            "--source-url", "https://youtu.be/def", "--out", str(out)]
    if kw.get("force"):
        args.append("--force")
    return scaffold.main(args)


def test_happy_path(tmp_path):
    out = tmp_path / "skill-demo"
    assert run(out) == 0
    for rel in [".claude-plugin/plugin.json", ".claude-plugin/marketplace.json",
                "skills/demo/SKILL.md", "README.md", "README.pt-BR.md",
                "CHANGELOG.md", "LICENSE", ".gitignore"]:
        assert (out / rel).is_file(), rel
    plugin = json.loads((out / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    market = json.loads((out / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    assert plugin["name"] == market["name"] == "skill-demo"
    assert plugin["version"] == market["plugins"][0]["version"] == "0.1.0"
    assert 'Use when the user says "demo".' == plugin["description"]
    readme = (out / "README.md").read_text(encoding="utf-8")
    assert "/plugin marketplace add lukeware-hub/skill-demo" in readme
    assert "https://youtu.be/def" in readme
    assert "{{" not in readme
    assert "{{" not in (out / "skills/demo/SKILL.md").read_text(encoding="utf-8")


def test_custom_version(tmp_path):
    out = tmp_path / "skill-demo"
    assert scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description", "d",
                          "--out", str(out), "--version", "0.2.0"]) == 0
    plugin = json.loads((out / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    assert plugin["version"] == "0.2.0"


@pytest.mark.parametrize("bad", ["demo", "skill-", "Skill-Demo", "skill-de mo", "skill-demo_x"])
def test_bad_repo_name(tmp_path, bad):
    with pytest.raises(SystemExit) as e:
        run(tmp_path / "x", repo=bad)
    assert e.value.code != 0
    assert not (tmp_path / "x").exists()


def test_existing_nonempty_refused(tmp_path):
    out = tmp_path / "skill-demo"
    out.mkdir()
    (out / "keep.txt").write_text("x", encoding="utf-8")
    assert run(out) == 1
    assert not (out / "README.md").exists()


def test_existing_empty_ok_and_force(tmp_path):
    out = tmp_path / "skill-demo"
    out.mkdir()
    assert run(out) == 0
    assert run(out) == 1
    assert run(out, force=True) == 0


def test_summary_sources_and_tools_file(tmp_path):
    out = tmp_path / "skill-demo"
    assert scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description", "Use when demo.",
                          "--summary", "Short human summary.", "--summary-pt", "Resumo curto.",
                          "--source", "https://youtu.be/a|Channel A", "--source", "https://youtu.be/b|Channel B",
                          "--source-url", "https://youtu.be/c", "--out", str(out)]) == 0
    plugin = json.loads((out / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    market = json.loads((out / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    assert plugin["description"] == "Short human summary."
    assert "Short human summary." in market["metadata"]["description"]
    assert "Use when demo." in (out / "skills/demo/SKILL.md").read_text(encoding="utf-8")
    en = (out / "README.md").read_text(encoding="utf-8")
    pt = (out / "README.pt-BR.md").read_text(encoding="utf-8")
    assert "Short human summary." in en and "Resumo curto." in pt
    assert "## Source videos" in en and "## Vídeos de origem" in pt
    assert "- <https://youtu.be/a> (Channel A)" in en
    assert "- <https://youtu.be/c>" in en
    for heading in ["## What the agent learns", "## Use it", "## Limits",
                    "## Examples seen in the source (may be outdated)"]:
        assert heading in en
    assert "{{" not in en and "{{" not in pt
    tools = (out / ".skill-forge/tools.txt").read_text(encoding="utf-8")
    assert tools.startswith("#")


def test_single_source_is_singular(tmp_path):
    out = tmp_path / "skill-demo"
    run_args = ["--repo", "skill-demo", "--skill", "demo", "--description", "d",
                "--source", "https://youtu.be/a|Chan", "--out", str(out)]
    assert scaffold.main(run_args) == 0
    assert "## Source video\n" in (out / "README.md").read_text(encoding="utf-8")


def test_no_hardcoded_user_path_and_lf_no_stray_blank():
    for f in scaffold.TEMPLATES.iterdir():
        raw = f.read_bytes()
        assert b"C:\\Users\\Administrator" not in raw, f.name
        assert b"\r" not in raw, f.name
    skill_md = (scaffold.TEMPLATES.parent / "SKILL.md").read_bytes()
    assert b"C:\\Users\\Administrator" not in skill_md
    assert b"\r" not in skill_md


def test_generated_files_end_with_single_newline(tmp_path):
    out = tmp_path / "skill-demo"
    run(out)
    for rel in ["README.md", "README.pt-BR.md", "CHANGELOG.md", "skills/demo/SKILL.md"]:
        text = (out / rel).read_text(encoding="utf-8")
        assert text.endswith("\n") and not text.endswith("\n\n"), rel


def test_examples_reference_file_created(tmp_path):
    out = tmp_path / "skill-demo"
    assert run(out) == 0
    text = (out / "skills/demo/references/examples.md").read_text(encoding="utf-8")
    assert "suggestions" in text and "outdated" in text
    assert "Seen in source" in text and "Alternatives" in text
    assert "{{" not in text
    assert text.endswith("\n") and not text.endswith("\n\n")


def test_skill_template_points_to_examples():
    text = (scaffold.TEMPLATES / "SKILL.md.tmpl").read_text(encoding="utf-8")
    assert "references/examples.md" in text


TYPES = ["method", "tool-tutorial", "tips-list", "lecture", "coding"]


@pytest.mark.parametrize("typ", TYPES)
def test_type_written_to_source_json(tmp_path, typ):
    out = tmp_path / "skill-demo"
    assert scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description", "d", "--type", typ,
                          "--source", "https://youtu.be/a|Chan", "--out", str(out)]) == 0
    data = json.loads((out / ".skill-forge/source.json").read_text(encoding="utf-8"))
    assert data["type"] == typ
    assert data["sources"][0]["url"] == "https://youtu.be/a"
    assert data["sources"][0]["channel"] == "Chan"
    assert data["sources"][0]["date"]
    plugin = json.loads((scaffold.TEMPLATES.parent.parent.parent / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    assert data["forge_version"] == plugin["version"]
    skill = (out / "skills/demo/SKILL.md").read_text(encoding="utf-8")
    assert "{{" not in skill
    assert ("## Other options" in skill) == (typ == "tool-tutorial")


def test_default_type_is_method_and_bad_type_refused(tmp_path):
    out = tmp_path / "skill-demo"
    assert run(out) == 0
    assert json.loads((out / ".skill-forge/source.json").read_text(encoding="utf-8"))["type"] == "method"
    with pytest.raises(SystemExit):
        scaffold.main(["--repo", "skill-x", "--skill", "x", "--description", "d", "--type", "nope",
                       "--out", str(tmp_path / "y")])


def test_templates_carry_agent_does_cowork_fidelity(tmp_path):
    out = tmp_path / "skill-demo"
    run(out)
    skill = (out / "skills/demo/SKILL.md").read_text(encoding="utf-8")
    for needle in ["Agent does:", "Person does:", "If no tool is available", "(forge advice)",
                   "Method summarised in own words; the video belongs to its author."]:
        assert needle in skill, needle
    for rel in ["README.md", "README.pt-BR.md"]:
        text = (out / rel).read_text(encoding="utf-8")
        assert "Cowork" in text and "Option D" in text or "Opção D" in text
        assert "Method summarised in own words" in text or "Método resumido" in text
    assert (scaffold.TEMPLATES / "fidelity-review.md").is_file()


def test_date_arg_sets_source_date(tmp_path):
    out = tmp_path / "skill-d"
    assert scaffold.main(["--repo", "skill-d", "--skill", "d", "--description", "Use when d.",
                          "--source", "https://youtu.be/abc123|C", "--date", "2026-01-02", "--out", str(out)]) == 0
    assert json.loads((out / ".skill-forge/source.json").read_text())["sources"][0]["date"] == "2026-01-02"
    assert "Método resumido com palavras próprias" in (out / "README.pt-BR.md").read_text(encoding="utf-8")
