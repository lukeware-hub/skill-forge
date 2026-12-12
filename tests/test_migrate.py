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


REAL_EN = "Method summarised in own words; the videos belong to their authors."
REAL_PT = "Método resumido com palavras próprias; os vídeos pertencem aos seus autores."


def make_current(tmp_path):
    """Shape of a repo already in the current format (plural provenance, Cowork present, source.json present)."""
    r = make_old(tmp_path)
    s = r / "skills/old/SKILL.md"
    w(s, s.read_text(encoding="utf-8") + "\n" + REAL_EN + " Extra sentence.\n")
    e, p = r / "README.md", r / "README.pt-BR.md"
    w(e, e.read_text(encoding="utf-8").replace("## Requirements", REAL_EN + "\n\n## Requirements"))
    w(p, p.read_text(encoding="utf-8").replace("## Requisitos", REAL_PT + "\n\n## Requisitos"))
    migrate.main([str(r), "--version", "0.2.0"])
    return r


def snapshot(r):
    return {p: p.read_bytes() for p in r.rglob("*") if p.is_file()}


def test_plural_provenance_is_recognised(tmp_path, capsys):
    r = make_current(tmp_path)
    before = snapshot(r)
    capsys.readouterr()
    assert migrate.main([str(r)]) == 0
    assert "Nothing to migrate" in capsys.readouterr().out
    assert snapshot(r) == before
    assert (r / "README.md").read_text(encoding="utf-8").count("belong") == 1


def test_provenance_variants():
    for v in ["the video belongs to its author", "The Videos Belong To Their Authors", "os vídeos pertencem aos seus autores",
              "o vídeo pertence ao seu autor", "O VIDEO PERTENCE AO SEU AUTOR"]:
        assert migrate.has_provenance(f"x; {v}.")
    assert not migrate.has_provenance("Method summarised in own words.")


def test_dry_run_writes_nothing(tmp_path, capsys):
    r = make_old(tmp_path)
    before = snapshot(r)
    assert migrate.main([str(r), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "Would migrate" in out and "provenance line in SKILL.md" in out and "source.json" in out
    assert snapshot(r) == before
    assert not (r / ".skill-forge").exists()


def test_dry_run_on_current_repo_says_nothing(tmp_path, capsys):
    r = make_current(tmp_path)
    before = snapshot(r)
    capsys.readouterr()
    assert migrate.main([str(r), "--dry-run"]) == 0
    assert "Nothing to migrate" in capsys.readouterr().out
    assert snapshot(r) == before
