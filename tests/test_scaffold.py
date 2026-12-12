import json

import pytest

import scaffold


def run(out, **kw):
    args = ["--repo", kw.get("repo", "skill-demo"), "--skill", kw.get("skill", "demo"),
            "--description", kw.get("description", 'Use when the user says "demo".'),
            "--video", "https://www.youtube.com/watch?v=abc123def45",
            "--video", "https://youtu.be/ghi678jkl90", "--out", str(out)]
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
    assert "youtu.be" not in readme and "abc123def45" not in readme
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


def test_summary_and_tools_file(tmp_path):
    out = tmp_path / "skill-demo"
    assert scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description", "Use when demo.",
                          "--summary", "Short human summary.", "--summary-pt", "Resumo curto.",
                          "--video", "https://youtu.be/abc123def45", "--out", str(out)]) == 0
    plugin = json.loads((out / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    market = json.loads((out / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    assert plugin["description"] == "Short human summary."
    assert "Short human summary." in market["metadata"]["description"]
    assert "Use when demo." in (out / "skills/demo/SKILL.md").read_text(encoding="utf-8")
    en = (out / "README.md").read_text(encoding="utf-8")
    pt = (out / "README.pt-BR.md").read_text(encoding="utf-8")
    assert "Short human summary." in en and "Resumo curto." in pt
    for heading in ["## What the agent learns", "## Use it", "## Limits", "## Examples (may be outdated)"]:
        assert heading in en
    assert "## Exemplos (podem estar desatualizados)" in pt
    assert "{{" not in en and "{{" not in pt
    tools = (out / ".skill-forge/tools.txt").read_text(encoding="utf-8")
    assert tools.startswith("#")


def test_no_source_reference_anywhere_in_a_scaffold(tmp_path):
    out = tmp_path / "skill-demo"
    assert run(out) == 0
    for f in out.rglob("*"):
        if f.is_file():
            text = f.read_text(encoding="utf-8")
            for needle in ["youtu.be", "youtube.com", "abc123def45", "ghi678jkl90", "Source video", "Vídeo de origem", "## Sources",
                           "Seen in source", "belongs to its author", "pertence ao seu autor", "seen in the source"]:
                assert needle not in text, (f.name, needle)


def test_fingerprints_stored_not_urls(tmp_path):
    import hashlib
    out = tmp_path / "skill-demo"
    assert run(out) == 0
    data = json.loads((out / ".skill-forge/source.json").read_text(encoding="utf-8"))
    assert data["source_fingerprints"] == [hashlib.sha256(b"yt:abc123def45").hexdigest(),
                                           hashlib.sha256(b"yt:ghi678jkl90").hexdigest()]
    assert set(data) == {"type", "source_fingerprints", "date", "forge_version", "domain"}


def test_video_without_id_refused(tmp_path, capsys):
    out = tmp_path / "skill-demo"
    base = ["--repo", "skill-demo", "--skill", "demo", "--description", "d", "--out", str(out)]
    assert scaffold.main(base + ["--video", "https://example.com/x"]) == 1
    assert "--video" in capsys.readouterr().err and not out.exists()


def test_single_video_dedupes(tmp_path):
    out = tmp_path / "skill-demo"
    assert scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description", "d", "--out", str(out),
                          "--video", "https://youtu.be/abc123def45",
                          "--video", "https://www.youtube.com/watch?v=abc123def45"]) == 0
    assert len(json.loads((out / ".skill-forge/source.json").read_text(encoding="utf-8"))["source_fingerprints"]) == 1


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
    assert "### Examples" in text and "Alternatives" in text and "(example, as of " in text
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
                          "--video", "https://youtu.be/abc123def45", "--out", str(out)]) == 0
    data = json.loads((out / ".skill-forge/source.json").read_text(encoding="utf-8"))
    assert data["type"] == typ
    assert len(data["source_fingerprints"]) == 1 and data["date"]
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
    for needle in ["Agent does:", "Person does:", "If no tool is available", "(forge advice)"]:
        assert needle in skill, needle
    for rel in ["README.md", "README.pt-BR.md"]:
        text = (out / rel).read_text(encoding="utf-8")
        assert "Cowork" in text and "Option D" in text or "Opção D" in text
    assert (scaffold.TEMPLATES / "fidelity-review.md").is_file()


def test_date_arg_sets_source_date_and_example_month(tmp_path):
    out = tmp_path / "skill-d"
    assert scaffold.main(["--repo", "skill-d", "--skill", "d", "--description", "Use when d.",
                          "--video", "https://youtu.be/abc123def45", "--date", "2026-01-02", "--out", str(out)]) == 0
    assert json.loads((out / ".skill-forge/source.json").read_text())["date"] == "2026-01-02"
    assert "(example, as of 2026-01)" in (out / "skills/d/references/examples.md").read_text(encoding="utf-8")


def test_text_files_carry_non_ascii(tmp_path):
    d = tmp_path / "d.txt"
    d.write_text("Use quando o usuário disser “ação”.", encoding="utf-8")
    s = tmp_path / "s.txt"
    s.write_text("Resumo curto: coração", encoding="utf-8")
    out = tmp_path / "skill-demo"
    assert scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description-file", str(d),
                          "--summary-file", str(s), "--summary-pt-file", str(s), "--out", str(out)]) == 0
    plugin = json.loads((out / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    assert plugin["description"] == "Resumo curto: coração"
    assert "ação" in (out / "skills/demo/SKILL.md").read_text(encoding="utf-8")


def test_description_is_required_and_file_must_exist(tmp_path):
    with pytest.raises(SystemExit):
        scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--out", str(tmp_path / "x")])
    with pytest.raises(SystemExit):
        scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description-file",
                       str(tmp_path / "missing.txt"), "--out", str(tmp_path / "x")])


def test_keywords_come_from_the_subject_and_not_youtube(tmp_path):
    out = tmp_path / "skill-budget-planning"
    assert run(out, repo="skill-budget-planning") == 0
    plugin = json.loads((out / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    assert plugin["keywords"] == ["skill", "budget", "planning"]


def test_scripts_force_utf8_stdout(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path
    script = Path(scaffold.__file__)
    d = tmp_path / "d.txt"
    d.write_text("Use ação", encoding="utf-8")
    out = tmp_path / "saída→"
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    env.pop("PYTHONUTF8", None)
    r = subprocess.run([sys.executable, str(script), "--repo", "skill-x", "--skill", "x", "--description-file", str(d),
                        "--out", str(out)], capture_output=True, env=env)
    assert r.returncode == 0, r.stderr
    assert "saída→".encode("utf-8") in r.stdout


def test_generated_skill_has_reader_sentences_only_and_label(tmp_path):
    out = tmp_path / "skill-demo"
    run(out)
    skill = (out / "skills/demo/SKILL.md").read_text(encoding="utf-8")
    assert "Lines ending in (forge advice) are guidance added beyond the original method." in skill
    assert "only hands the rest to the person." in skill
    for phrase in ['Mark with "(forge advice)"', "an unmarked claim", "Structural lines (", "need no mark"]:
        assert phrase not in skill, phrase
    assert "- Quality checks (forge advice unless stated):" in skill


def test_scaffold_writes_gitattributes(tmp_path):
    out = tmp_path / "skill-demo"
    run(out)
    assert (out / ".gitattributes").read_bytes() == b"* text=auto eol=lf\n"
