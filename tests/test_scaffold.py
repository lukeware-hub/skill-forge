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
