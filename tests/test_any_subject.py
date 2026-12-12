import json

import pytest

import check_skill
import scaffold
from test_check_skill import fill


def make(tmp_path, *extra):
    out = tmp_path / "skill-demo"
    assert scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description", "Use when demo.",
                          "--out", str(out), *extra]) == 0
    fill(out)
    return out


def fill_integrations(out):
    import re
    f = out / "skills/demo/SKILL.md"
    t = re.sub(r"<(?![^<>\n]*(?:://|@))[A-Za-z][^<>\n]*>", "Real text", f.read_text(encoding="utf-8"))
    f.write_text(t, encoding="utf-8")


def set_stage(out, body):
    f = out / "skills/demo/SKILL.md"
    t = f.read_text(encoding="utf-8")
    t = t.replace("### Stage 1: Real text", "### Stage 1: Real text\n\n" + body, 1)
    f.write_text(t, encoding="utf-8")


# --- scripts and integrations

def test_with_scripts_scaffold_is_complete_and_passes(tmp_path):
    out = make(tmp_path, "--with-scripts")
    fill_integrations(out)
    assert (out / "skills/demo/scripts/example.py").is_file()
    assert (out / "tests/test_example.py").is_file()
    gi = (out / ".gitignore").read_text(encoding="utf-8")
    assert ".env" in gi.splitlines() and ".env.*" in gi.splitlines()
    assert "## Integrations" in (out / "skills/demo/SKILL.md").read_text(encoding="utf-8")
    assert check_skill.check(out) == []


def test_without_scripts_has_no_scripts_folder(tmp_path):
    out = make(tmp_path)
    assert not (out / "skills/demo/scripts").exists()
    assert ".env" not in (out / ".gitignore").read_text(encoding="utf-8")


def test_unfilled_integration_placeholder_fails(tmp_path):
    out = make(tmp_path, "--with-scripts")
    f = out / "skills/demo/SKILL.md"
    f.write_text(f.read_text(encoding="utf-8").replace("Auth: environment variable Real text", "Auth: environment variable <NAME_OF_VARIABLE>"), encoding="utf-8")
    assert any("placeholder" in p for p in check_skill.check(out))


def test_scripts_without_tests_fail(tmp_path):
    out = make(tmp_path, "--with-scripts")
    fill_integrations(out)
    (out / "tests/test_example.py").unlink()
    assert any("tests/" in p for p in check_skill.check(out))


def test_scripts_without_integrations_section_fail(tmp_path):
    out = make(tmp_path, "--with-scripts")
    f = out / "skills/demo/SKILL.md"
    t = f.read_text(encoding="utf-8")
    f.write_text(t[:t.index("## Integrations")], encoding="utf-8")
    assert any("Integrations" in p for p in check_skill.check(out))


def test_integrations_must_mention_environment_variable(tmp_path):
    out = make(tmp_path, "--with-scripts")
    fill_integrations(out)
    f = out / "skills/demo/SKILL.md"
    f.write_text(f.read_text(encoding="utf-8").replace("environment variables", "settings")
                 .replace("environment variable", "setting"), encoding="utf-8")
    assert any("environment variable" in p for p in check_skill.check(out))


# --- secrets

@pytest.mark.parametrize("text", [
    "key = sk-" + "a1B2c3D4e5F6g7H8i9J0k1",
    "id AKIA" + "ABCDEFGHIJKLMNOP",
    "token ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2",
    "slack xoxb-" + "123456789012-abcdef",
    "api_key = 'abcd1234efgh'",
    'API_KEY: "abcd1234efgh"',
    'password = "hunter22x"',
])
def test_secret_patterns_fail(tmp_path, text):
    out = make(tmp_path)
    (out / "skills/demo/references/leak.txt").write_text(text + "\n", encoding="utf-8")
    assert any("secret" in p for p in check_skill.check(out))


def test_env_var_reads_are_not_secrets(tmp_path):
    out = make(tmp_path)
    (out / "skills/demo/references/ok.py").write_text(
        'api_key = os.environ["SERVICE_API_KEY"]\ntoken = os.getenv("T")\nx = "sk-short"\n', encoding="utf-8")
    assert check_skill.check(out) == []


def test_committed_env_file_fails_but_example_and_ignored_pass(tmp_path):
    out = make(tmp_path)
    (out / ".env").write_text("A=1\n", encoding="utf-8")
    assert any(".env" in p for p in check_skill.check(out))
    (out / ".gitignore").write_text(".env\n", encoding="utf-8")
    assert check_skill.check(out) == []
    (out / ".env.example").write_text("SERVICE_API_KEY=\n", encoding="utf-8")
    assert check_skill.check(out) == []
    (out / ".env.local").write_text("A=1\n", encoding="utf-8")
    assert any(".env.local" in p for p in check_skill.check(out))


# --- domain and safety

def test_domain_default_general_no_safety(tmp_path):
    out = make(tmp_path)
    assert json.loads((out / ".skill-forge/source.json").read_text(encoding="utf-8"))["domain"] == "general"
    assert "## Safety" not in (out / "skills/demo/SKILL.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("domain", ["finance", "health", "legal", "safety-critical"])
def test_sensitive_domain_adds_safety_and_passes(tmp_path, domain):
    out = make(tmp_path, "--domain", domain)
    assert json.loads((out / ".skill-forge/source.json").read_text(encoding="utf-8"))["domain"] == domain
    text = (out / "skills/demo/SKILL.md").read_text(encoding="utf-8")
    assert "## Safety" in text and "not professional advice" in text and "data source" in text
    assert check_skill.check(out) == []


def test_missing_safety_fails_for_sensitive_domain(tmp_path):
    out = make(tmp_path, "--domain", "finance")
    f = out / "skills/demo/SKILL.md"
    t = f.read_text(encoding="utf-8")
    f.write_text(t[:t.index("## Safety")], encoding="utf-8")
    assert any("Safety" in p for p in check_skill.check(out))


def test_invalid_domain_in_source_json_fails(tmp_path):
    out = make(tmp_path)
    (out / ".skill-forge/source.json").write_text(json.dumps({"type": "method", "domain": "crypto",
                                                             "source_fingerprints": []}), encoding="utf-8")
    assert any("domain" in p for p in check_skill.check(out))


def test_scaffold_rejects_unknown_domain(tmp_path):
    with pytest.raises(SystemExit):
        scaffold.main(["--repo", "skill-demo", "--skill", "demo", "--description", "d", "--domain", "crypto",
                       "--out", str(tmp_path / "x")])


# --- real-world actions

def test_scaffold_carries_the_action_rule(tmp_path):
    out = make(tmp_path)
    assert "explicit yes in chat for that action" in (out / "skills/demo/SKILL.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("line", ["Agent does: sends the order to the broker.", "Agent does: publishes the post.",
                                  "Agent does: will delete the old files.", "Agent does: pay the invoice.",
                                  "Agent does: sell the position."])
def test_effect_without_confirm_line_fails(tmp_path, line):
    out = make(tmp_path)
    set_stage(out, line)
    assert any("Confirm with the person before:" in p for p in check_skill.check(out))


def test_effect_with_confirm_line_passes(tmp_path):
    out = make(tmp_path)
    set_stage(out, "Agent does: sends the order.\n- Confirm with the person before: sending any order.")
    assert check_skill.check(out) == []


def test_in_order_to_is_not_an_effect(tmp_path):
    out = make(tmp_path)
    set_stage(out, "Agent does: reads the file in order to count lines.")
    assert check_skill.check(out) == []
