"""scripts/env_audit.py: every environment variable the code reads is in an .env.example and classified
(production / preview / local, secret or not), so docs/DEPLOY.md's table can't drift from the code."""

from scripts import env_audit


def test_every_variable_the_code_reads_is_documented_and_classified():
    rows, problems, _notes = env_audit.audit()
    assert problems == [], "\n".join(problems)
    names = {r["name"] for r in rows}
    assert {"ANTHROPIC_API_KEY", "DEMO_TRIGGERS", "BACKEND_URL", "RATE_LIMIT_CLIENT_IP_HEADER"} <= names


def test_secrets_and_production_rules():
    rows = {r["name"]: r for r in env_audit.audit()[0]}
    assert rows["ANTHROPIC_API_KEY"]["secret"] is True
    assert rows["DEMO_TRIGGERS"]["production"] == "unset"
    assert rows["NEXT_PUBLIC_SHOW_STATES"]["production"] == "unset"
    assert not any(r["secret"] for r in rows.values() if r["name"].startswith("NEXT_PUBLIC_"))


def test_finds_variables_in_python_and_typescript(tmp_path, monkeypatch):
    (tmp_path / "backend").mkdir()
    (tmp_path / "backend" / "x.py").write_text('import os\nos.getenv("ALPHA")\nos.environ["BETA"]\n_flag("GAMMA")\n'
                                               'FLAG = "EPSILON"\nos.getenv(FLAG, "0")\n')
    (tmp_path / "frontend" / "lib").mkdir(parents=True)
    (tmp_path / "frontend" / "lib" / "y.ts").write_text("const d = process.env.NEXT_PUBLIC_DELTA;\n")
    monkeypatch.setattr(env_audit, "REPO", tmp_path)
    found = env_audit.read_by_code()
    assert {"ALPHA", "BETA", "GAMMA", "EPSILON", "NEXT_PUBLIC_DELTA"} <= set(found)
    assert found["NEXT_PUBLIC_DELTA"]["side"] == {"frontend"}
