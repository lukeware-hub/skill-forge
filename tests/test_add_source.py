import hashlib
import json

import pytest

import add_source
import scaffold

ID1, ID2 = "abc123def45", "ghi678jkl90"


def fp(i):
    return hashlib.sha256(f"yt:{i}".encode()).hexdigest()


@pytest.fixture
def repo(tmp_path):
    out = tmp_path / "skill-demo"
    scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description", "Use when demo.",
                   "--video", f"https://www.youtube.com/watch?v={ID1}", "--out", str(out)])
    return out


def jload(p):
    return json.loads(p.read_text(encoding="utf-8"))


def snapshot(r):
    return {p: p.read_bytes() for p in r.rglob("*") if p.is_file()}


def test_adds_fingerprint_and_bumps_minor(repo):
    assert add_source.main([str(repo), "--url", f"https://youtu.be/{ID2}"]) == 0
    assert jload(repo / ".skill-forge/source.json")["source_fingerprints"] == [fp(ID1), fp(ID2)]
    assert jload(repo / ".claude-plugin/plugin.json")["version"] == "0.2.0"
    assert jload(repo / ".claude-plugin/marketplace.json")["plugins"][0]["version"] == "0.2.0"
    changelog = (repo / "CHANGELOG.md").read_text(encoding="utf-8")
    assert changelog.index("## 0.2.0") < changelog.index("## 0.1.0")
    assert "Improved from a new source." in changelog
    for f in repo.rglob("*"):
        if f.is_file():
            text = f.read_text(encoding="utf-8")
            assert ID2 not in text and "youtu.be" not in text, f.name
    assert "\r" not in changelog


def test_refuses_duplicate_by_video_id(repo, capsys):
    before = snapshot(repo)
    assert add_source.main([str(repo), "--url", f"https://youtu.be/{ID1}"]) == 1
    assert "already" in capsys.readouterr().err
    assert snapshot(repo) == before


def test_refuses_url_without_id(repo, capsys):
    assert add_source.main([str(repo), "--url", "https://example.com/a"]) == 1
    assert "no YouTube video id" in capsys.readouterr().err


def test_refuses_legacy_source_json(repo, capsys):
    (repo / ".skill-forge/source.json").write_text(json.dumps({"type": "method", "sources": []}), encoding="utf-8")
    assert add_source.main([str(repo), "--url", f"https://youtu.be/{ID2}"]) == 1
    assert "migrate" in capsys.readouterr().err


def test_missing_source_json_is_an_error(repo, capsys):
    (repo / ".skill-forge/source.json").unlink()
    assert add_source.main([str(repo), "--url", f"https://youtu.be/{ID2}"]) == 1


def test_bump_minor():
    assert add_source.bump_minor("0.1.1") == "0.2.0"
    assert add_source.bump_minor("1.4.9") == "1.5.0"
