import hashlib
import json

import check_skill
import migrate

ID1, ID2 = "-abcDEF1234", "xyz98765432"


def fp(i):
    return hashlib.sha256(f"yt:{i}".encode()).hexdigest()


def w(path, text):
    path.write_text(text, encoding="utf-8", newline="\n")


def jload(p):
    return json.loads(p.read_text(encoding="utf-8"))


def make_old(tmp_path, source_json=True):
    r = tmp_path / "skill-old"
    (r / ".claude-plugin").mkdir(parents=True)
    (r / "skills/old/references").mkdir(parents=True)
    w(r / ".claude-plugin/plugin.json", json.dumps({"name": "skill-old", "version": "0.2.2"}))
    w(r / ".claude-plugin/marketplace.json", json.dumps({"plugins": [{"name": "skill-old", "version": "0.2.2"}]}))
    w(r / "skills/old/SKILL.md",
      "---\nname: old\ndescription: Use when old.\n---\n\n# old\n\n## Method\n\n### Stage 1: a\n\n- Goal: x\n\n"
      "### Stage 2: b\n\n- Agent does: y\n\n"
      f"## Sources\n\n- <https://www.youtube.com/watch?v={ID1}> (Cool Chan)\n- <https://youtu.be/{ID2}>\n\n"
      "Method summarised in own words; the videos belong to their authors.\n")
    w(r / "skills/old/references/examples.md",
      "# Examples for old\n\n## Stage a\n\n### Seen in source\n\n"
      f"- Tool X (source: https://youtu.be/{ID2}, seen 2026-12-01)\n- Tool Y (source: own knowledge, seen 2026-11-05)\n\n"
      "### Alternatives\n\n- Tool Z (source: own knowledge, checked 2026-12-02)\n")
    w(r / "README.md",
      "# skill-old\n\n## Source videos\n\nThis skill was learned from:\n\n"
      f"- <https://youtu.be/{ID2}>\n- <https://youtu.be/{ID1}> (Cool Chan)\n\nMethod summarised in own words; "
      "the videos belong to their authors.\n\n## Requirements\n\n- [Claude Code](https://x)\n\n## Install\n\n"
      "**Option C: ask Claude.** hi\n\nThen **start a new Claude Code session**.\n\n## Use it\n\n"
      "## Examples seen in the source (may be outdated)\n\nSee examples.\n")
    w(r / "README.pt-BR.md",
      "# skill-old\n\n## Vídeos de origem\n\n"
      f"- <https://youtu.be/{ID2}>\n\nMétodo resumido com palavras próprias; os vídeos pertencem aos seus autores.\n\n"
      "## Requisitos\n\n- [Claude Code](https://x)\n\n## Instalação\n\nDepois **abra uma nova sessão**.\n\n"
      "## Como usar\n\n## Exemplos vistos na fonte (podem estar desatualizados)\n\nVeja.\n")
    w(r / "CHANGELOG.md",
      "# Changelog\n\n## 0.2.0\n\n- Added source video: <https://youtu.be/" + ID2 + "> (Cool Chan). Method merged.\n\n"
      f"## 0.1.0\n\n- First version, generated from the source video(s):\n- <https://youtu.be/{ID1}> (Cool Chan)\n"
      f"- <https://youtu.be/{ID2}>\n")
    if source_json:
        (r / ".skill-forge").mkdir()
        w(r / ".skill-forge/source.json", json.dumps({
            "type": "coding", "forge_version": "0.2.2",
            "sources": [{"url": f"https://www.youtube.com/watch?v={ID1}", "channel": "Cool Chan", "date": "2026-01-01"},
                        {"url": f"https://youtu.be/{ID2}", "channel": "", "date": "2026-01-02"}]}))
    return r


def snapshot(r):
    return {p: p.read_bytes() for p in r.rglob("*") if p.is_file()}


def test_migrate_removes_every_reference(tmp_path, capsys):
    r = make_old(tmp_path)
    assert migrate.main([str(r), "--date", "2026-12-12"]) == 0
    src = jload(r / ".skill-forge/source.json")
    assert src == {"type": "coding", "source_fingerprints": sorted([fp(ID1), fp(ID2)]), "date": "2026-01-01",
                   "forge_version": migrate.FORGE_VERSION}
    for f in r.rglob("*"):
        if f.is_file() and f.suffix == ".md":
            t = f.read_text(encoding="utf-8")
            for needle in ["youtu", ID1, ID2, "Cool Chan", "Sources", "Source video", "Vídeos de origem",
                           "belong", "pertencem", "Seen in source", "seen in the source", "vistos na fonte"]:
                assert needle not in t, (f.name, needle)
    ex = (r / "skills/old/references/examples.md").read_text(encoding="utf-8")
    assert "- Tool X (example, as of 2026-12)" in ex
    assert "- Tool Y (example, as of 2026-11)" in ex and "- Tool Z (example, as of 2026-12)" in ex
    assert "### Examples" in ex
    en = (r / "README.md").read_text(encoding="utf-8")
    pt = (r / "README.pt-BR.md").read_text(encoding="utf-8")
    assert "Claude Cowork" in en and "Option D" in en and en.index("Option D") < en.index("Then **start")
    assert "Claude Cowork" in pt and "Opção D" in pt
    assert "## Examples (may be outdated)" in en and "## Exemplos (podem estar desatualizados)" in pt
    assert "## Install" in en and "## Requirements" in en
    ch = (r / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "- Improved from a new source." in ch and "- First version, generated." in ch
    assert jload(r / ".claude-plugin/plugin.json")["version"] == "0.3.0"
    assert jload(r / ".claude-plugin/marketplace.json")["plugins"][0]["version"] == "0.3.0"
    assert ch.index("## 0.3.0") < ch.index("## 0.2.0")
    banned = (r / ".skill-forge/banned.txt").read_text(encoding="utf-8").split()
    assert banned == [check_skill.term_hash("Cool Chan")]
    out = capsys.readouterr().out
    assert "Stage 1: a" in out and "Cool Chan" not in out and ID1 not in out
    assert "\r" not in en
    assert check_skill.scan_refs(r.resolve()) == []


def test_migrated_repo_catches_the_name_again(tmp_path):
    r = make_old(tmp_path)
    migrate.main([str(r)])
    with open(r / "README.md", "a", encoding="utf-8") as f:
        f.write("\nvia cool chan\n")
    assert any("banned.txt" in p for p in check_skill.scan_refs(r.resolve()))


def test_migrate_idempotent_and_version(tmp_path, capsys):
    r = make_old(tmp_path)
    assert migrate.main([str(r), "--version", "0.9.0", "--type", "coding"]) == 0
    before = snapshot(r)
    assert jload(r / ".claude-plugin/plugin.json")["version"] == "0.9.0"
    capsys.readouterr()
    assert migrate.main([str(r)]) == 0
    assert "Nothing to migrate" in capsys.readouterr().out
    assert snapshot(r) == before


def test_migrate_rejects_non_repo(tmp_path):
    assert migrate.main([str(tmp_path)]) == 1


def test_no_source_json_ids_taken_from_the_files(tmp_path):
    r = make_old(tmp_path, source_json=False)
    assert migrate.main([str(r), "--type", "method", "--date", "2026-12-12"]) == 0
    src = jload(r / ".skill-forge/source.json")
    assert src["source_fingerprints"] == sorted([fp(ID1), fp(ID2)])
    assert src["type"] == "method" and src["date"] == "2026-12-12"
    assert "Cool Chan" not in (r / "README.md").read_text(encoding="utf-8")
    assert (r / ".skill-forge/banned.txt").read_text(encoding="utf-8").split() == [check_skill.term_hash("Cool Chan")]


def test_existing_fingerprints_are_kept(tmp_path):
    r = make_old(tmp_path)
    old = jload(r / ".skill-forge/source.json")
    old["source_fingerprints"] = [fp("keep1234567")]
    w(r / ".skill-forge/source.json", json.dumps(old))
    migrate.main([str(r)])
    assert jload(r / ".skill-forge/source.json")["source_fingerprints"][0] == fp("keep1234567")
    assert len(jload(r / ".skill-forge/source.json")["source_fingerprints"]) == 3


def test_bare_id_line_and_prose_with_channel_are_removed(tmp_path):
    r = make_old(tmp_path)
    s = r / "skills/old/SKILL.md"
    w(s, s.read_text(encoding="utf-8").replace(
        "## Sources", f"See video {ID2} for more.\nAs Cool Chan says, go.\nKeep this line.\n\n## Sources"))
    migrate.main([str(r)])
    t = s.read_text(encoding="utf-8")
    assert "Keep this line." in t and ID2 not in t and "Cool Chan" not in t


def test_url_inside_prose_is_stripped_keeping_the_line(tmp_path):
    r = make_old(tmp_path)
    s = r / "skills/old/SKILL.md"
    w(s, s.read_text(encoding="utf-8").replace(
        "## Sources", f"Read more at https://youtu.be/{ID2} before starting.\n\n## Sources"))
    migrate.main([str(r)])
    assert "Read more at before starting." in s.read_text(encoding="utf-8")


def test_dry_run_writes_nothing_and_lists_removals(tmp_path, capsys):
    r = make_old(tmp_path)
    before = snapshot(r)
    assert migrate.main([str(r), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "Would migrate" in out and "source.json" in out
    assert "README.md: sources section" in out and "CHANGELOG.md: youtube url" in out
    assert "Cool Chan" not in out and ID1 not in out and ID2 not in out
    assert snapshot(r) == before


def test_dry_run_on_clean_repo_says_nothing(tmp_path, capsys):
    r = make_old(tmp_path)
    migrate.main([str(r)])
    before = snapshot(r)
    capsys.readouterr()
    assert migrate.main([str(r), "--dry-run"]) == 0
    assert "Nothing to migrate" in capsys.readouterr().out
    assert snapshot(r) == before
