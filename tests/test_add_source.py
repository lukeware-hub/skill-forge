import json

import pytest

import add_source
import scaffold


@pytest.fixture
def repo(tmp_path):
    out = tmp_path / "skill-demo"
    scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description", "Use when demo.",
                   "--source", "https://www.youtube.com/watch?v=abc123|Chan A", "--out", str(out)])
    return out


def jload(p):
    return json.loads(p.read_text(encoding="utf-8"))


def test_adds_source_and_bumps_minor(repo):
    assert add_source.main([str(repo), "--url", "https://youtu.be/def456", "--channel", "Chan B"]) == 0
    src = jload(repo / ".skill-forge/source.json")
    assert [s["url"] for s in src["sources"]] == ["https://www.youtube.com/watch?v=abc123",
                                                  "https://youtu.be/def456"]
    assert src["sources"][1]["channel"] == "Chan B" and src["sources"][1]["date"]
    assert jload(repo / ".claude-plugin/plugin.json")["version"] == "0.2.0"
    assert jload(repo / ".claude-plugin/marketplace.json")["plugins"][0]["version"] == "0.2.0"
    changelog = (repo / "CHANGELOG.md").read_text(encoding="utf-8")
    assert changelog.index("## 0.2.0") < changelog.index("## 0.1.0")
    assert "https://youtu.be/def456" in changelog
    en = (repo / "README.md").read_text(encoding="utf-8")
    pt = (repo / "README.pt-BR.md").read_text(encoding="utf-8")
    assert "## Source videos" in en and "## Vídeos de origem" in pt
    assert "- <https://youtu.be/def456> (Chan B)" in en and "- <https://youtu.be/def456> (Chan B)" in pt
    skill = (repo / "skills/demo/SKILL.md").read_text(encoding="utf-8")
    assert "- <https://youtu.be/def456> (Chan B)" in skill
    assert skill.index("def456") < skill.index("Method summarised in own words")
    assert "\r" not in en


def test_refuses_duplicate_by_video_id(repo, capsys):
    before = (repo / "README.md").read_text(encoding="utf-8")
    assert add_source.main([str(repo), "--url", "https://youtu.be/abc123"]) == 1
    assert "already" in capsys.readouterr().err
    assert (repo / "README.md").read_text(encoding="utf-8") == before
    assert jload(repo / ".claude-plugin/plugin.json")["version"] == "0.1.0"


def test_missing_source_json_is_an_error(repo, capsys):
    (repo / ".skill-forge/source.json").unlink()
    assert add_source.main([str(repo), "--url", "https://youtu.be/zzz"]) == 1


def test_video_id():
    assert add_source.video_id("https://www.youtube.com/watch?v=abc_1-2&t=3") == "abc_1-2"
    assert add_source.video_id("https://youtu.be/abc?si=1") == "abc"
    assert add_source.video_id("https://www.youtube.com/shorts/xyz") == "xyz"
    assert add_source.video_id("https://example.com/a") is None


def test_bump_minor():
    assert add_source.bump_minor("0.1.1") == "0.2.0"
    assert add_source.bump_minor("1.4.9") == "1.5.0"
