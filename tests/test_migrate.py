import json
import migrate


def w(path, text):
    path.write_text(text, encoding="utf-8", newline="\n")


def make_old(tmp_path, with_stage_agent=False):
    r = tmp_path / "skill-old"
    (r / ".claude-plugin").mkdir(parents=True)
    (r / "skills/old").mkdir(parents=True)
    w(r / ".claude-plugin/plugin.json", json.dumps({"name": "skill-old", "version": "0.1.1"}))
    w(r / ".claude-plugin/marketplace.json", json.dumps({"plugins": [{"name": "skill-old",
                                                                               "version": "0.1.1"}]}))
    w(r / "skills/old/SKILL.md",
        "# old\n\n## Method\n\n### Stage 1: a\n\n- Goal: x\n\n### Stage 2: b\n\n- Agent does: y\n\n"
        "## Sources\n\n- <https://www.youtube.com/watch?v=-abcDEF1234> (Chan)\n- <https://youtu.be/xyz98765432>\n")
    w(r / "README.md",
        "# skill-old\n\n## Source video\n\n- <https://youtu.be/xyz98765432>\n\n## Requirements\n\n"
        "- [Claude Code](https://x)\n\n## Install\n\n**Option C: ask Claude.** hi\n\n"
        "Then **start a new Claude Code session**.\n\n## Use it\n")
    w(r / "README.pt-BR.md",
        "# skill-old\n\n## Vídeo de origem\n\n- <https://youtu.be/xyz98765432>\n\n## Requisitos\n\n"
        "- [Claude Code](https://x)\n\n## Instalação\n\nDepois **abra uma nova sessão**.\n\n## Como usar\n")
    w(r / "CHANGELOG.md", "# Changelog\n\n## 0.1.1\n\n- old\n")
    return r


def test_migrate_upgrades(tmp_path, capsys):
    r = make_old(tmp_path)
    assert migrate.main([str(r), "--date", "2026-12-12"]) == 0
    src = json.loads((r / ".skill-forge/source.json").read_text(encoding="utf-8"))
    assert src["type"] == "method" and src["sources"][0] == {"url": "https://www.youtube.com/watch?v=-abcDEF1234",
                                                              "channel": "Chan", "date": "2026-12-12"}
    assert len(src["sources"]) == 2
    en = (r / "README.md").read_text(encoding="utf-8")
    pt = (r / "README.pt-BR.md").read_text(encoding="utf-8")
    assert "Claude Cowork" in en and "Option D" in en and en.index("Option D") < en.index("Then **start")
    assert "Claude Cowork" in pt and "Opção D" in pt
    assert migrate.PROV_EN in en and migrate.PROV_PT in pt
    assert migrate.PROV_EN in (r / "skills/old/SKILL.md").read_text(encoding="utf-8")
    assert json.loads((r / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"] == "0.2.0"
    assert json.loads((r / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))["plugins"][0]["version"] == "0.2.0"
    assert (r / "CHANGELOG.md").read_text(encoding="utf-8").index("## 0.2.0") < (r / "CHANGELOG.md").read_text(encoding="utf-8").index("## 0.1.1")
    assert "Stage 1: a" in capsys.readouterr().out
    assert "\r" not in en


def test_migrate_idempotent_and_version(tmp_path, capsys):
    r = make_old(tmp_path)
    assert migrate.main([str(r), "--version", "0.3.0", "--type", "coding"]) == 0
    before = {p: p.read_text(encoding="utf-8") for p in r.rglob("*") if p.is_file()}
    assert json.loads((r / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"] == "0.3.0"
    capsys.readouterr()
    assert migrate.main([str(r)]) == 0
    assert "Nothing to migrate" in capsys.readouterr().out
    assert before == {p: p.read_text(encoding="utf-8") for p in r.rglob("*") if p.is_file()}


def test_migrate_rejects_non_repo(tmp_path):
    assert migrate.main([str(tmp_path)]) == 1


def test_sources_from_readme_when_skill_has_none(tmp_path):
    r = make_old(tmp_path)
    s = r / "skills/old/SKILL.md"
    w(s, s.read_text(encoding="utf-8").split("## Sources")[0] + "## Sources\n\nnone\n")
    migrate.main([str(r)])
    src = json.loads((r / ".skill-forge/source.json").read_text(encoding="utf-8"))
    assert [x["url"] for x in src["sources"]] == ["https://youtu.be/xyz98765432"]
