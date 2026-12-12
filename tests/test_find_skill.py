import base64
import json

import find_skill


def b64(text):
    return json.dumps({"content": base64.b64encode(text.encode()).decode()})


class FakeGh:
    def __init__(self, repos, files, dirs=None, fail=()):
        self.repos, self.files, self.dirs, self.fail = repos, files, dirs or {}, fail

    def __call__(self, args):
        if args[0] == "repo":
            if "list" in self.fail:
                return 1, "", "boom"
            return 0, json.dumps(self.repos), ""
        path = args[1].replace("repos/lukeware-hub/", "").replace("/contents/", "|")
        if path in self.fail:
            return 1, "", "HTTP 500"
        if path in self.dirs:
            return 0, json.dumps([{"name": n, "type": "dir"} for n in self.dirs[path]]), ""
        if path in self.files:
            return 0, b64(self.files[path]), ""
        return 1, "", "gh: Not Found (HTTP 404)"


REPOS = [{"name": "skill-stick", "description": "stickman shorts"}, {"name": "other", "description": "x"},
         {"name": "skill-zzz", "description": None}]


def test_extract_id_forms():
    for u in ["https://www.youtube.com/watch?v=-abcDEF1234&t=3", "https://youtu.be/-abcDEF1234",
              "https://youtube.com/shorts/-abcDEF1234", "https://youtube.com/live/-abcDEF1234?x=1",
              "https://youtube.com/embed/-abcDEF1234", "-abcDEF1234"]:
        assert find_skill.extract_id(u) == "-abcDEF1234"
    assert find_skill.extract_id("stickman") is None
    assert find_skill.extract_id("programming") is None


def test_url_hit_in_skill_md_with_dash_id(capsys):
    gh = FakeGh(REPOS, {"skill-stick|skills/s/SKILL.md": "legacy: <https://youtu.be/-abcDEF1234> (C)"},
                {"skill-stick|skills": ["s"]})
    code = find_skill.main(["https://www.youtube.com/watch?v=-abcDEF1234", "stickman"], gh=gh)
    out = json.loads(capsys.readouterr().out)
    assert code == 2
    assert out["url_hits"] == [{"id": "-abcDEF1234", "repo": "skill-stick", "file": "skills/s/SKILL.md"}]
    assert out["concept_hits"] == ["skill-stick"] and out["errors"] == []


def test_nothing_found_exit_0(capsys):
    gh = FakeGh(REPOS, {"skill-stick|README.md": "nothing"})
    assert find_skill.main(["https://www.youtube.com/watch?v=q1w2e3r4t5y"], gh=gh) == 0
    assert json.loads(capsys.readouterr().out) == {"url_hits": [], "concept_hits": [], "errors": []}


def test_concept_hit_only_exit_3(capsys):
    gh = FakeGh(REPOS, {})
    assert find_skill.main(["https://youtu.be/q1w2e3r4t5y", "stickman"], gh=gh) == 3
    assert json.loads(capsys.readouterr().out)["concept_hits"] == ["skill-stick"]


def test_repo_list_failure_exit_1(capsys):
    assert find_skill.main(["https://youtu.be/q1w2e3r4t5y"], gh=FakeGh([], {}, fail=("list",))) == 1
    assert json.loads(capsys.readouterr().out)["errors"]


def test_file_failure_is_error_not_not_found(capsys):
    gh = FakeGh(REPOS, {}, fail=("skill-stick|README.md",))
    assert find_skill.main(["https://youtu.be/q1w2e3r4t5y"], gh=gh) == 1
    assert "README.md" in json.loads(capsys.readouterr().out)["errors"][0]


def test_hit_wins_over_error(capsys):
    gh = FakeGh(REPOS, {"skill-stick|README.md": "q1w2e3r4t5y"}, fail=("skill-zzz|README.md",))
    assert find_skill.main(["https://youtu.be/q1w2e3r4t5y"], gh=gh) == 2


def test_unreadable_answers(capsys):
    def gh(args):
        return (0, "not json", "")
    assert find_skill.main(["https://youtu.be/q1w2e3r4t5y"], gh=gh) == 1
    calls = iter([(0, json.dumps([{"name": "skill-a", "description": ""}]), "")])

    def gh2(args):
        return next(calls, (0, "{{", ""))
    assert find_skill.main(["https://youtu.be/q1w2e3r4t5y"], gh=gh2) == 1


def test_run_gh_missing_binary(monkeypatch):
    def boom(*a, **k):
        raise OSError("no gh")
    monkeypatch.setattr(find_skill.subprocess, "run", boom)
    assert find_skill.run_gh(["x"])[0] == 127


def test_skill_forge_repo_itself_is_skipped(capsys):
    gh = FakeGh([{"name": "skill-forge", "description": "stickman"}], {"skill-forge|README.md": "q1w2e3r4t5y"})
    assert find_skill.main(["https://youtu.be/q1w2e3r4t5y", "stickman"], gh=gh) == 0


def test_fingerprint_in_source_json_is_a_hit(capsys):
    import hashlib
    fp = hashlib.sha256(b"yt:-abcDEF1234").hexdigest()
    gh = FakeGh(REPOS, {"skill-stick|.skill-forge/source.json": json.dumps({"source_fingerprints": [fp]})})
    assert find_skill.main(["https://youtu.be/-abcDEF1234"], gh=gh) == 2
    out = json.loads(capsys.readouterr().out)
    assert out["url_hits"] == [{"id": "-abcDEF1234", "repo": "skill-stick", "file": ".skill-forge/source.json"}]


def test_other_fingerprint_is_not_a_hit(capsys):
    import hashlib
    fp = hashlib.sha256(b"yt:zzzQQQ12345").hexdigest()
    gh = FakeGh(REPOS, {"skill-stick|.skill-forge/source.json": json.dumps({"source_fingerprints": [fp]})})
    assert find_skill.main(["https://youtu.be/-abcDEF1234"], gh=gh) == 0
