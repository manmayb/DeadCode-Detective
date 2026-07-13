from pathlib import Path

import pytest

from deadcode.core.scanner import Scanner
from deadcode.core.models import FindingKind

FIXTURE = Path(__file__).parent / "fixtures" / "sample_project"


@pytest.fixture
def result():
    return Scanner(FIXTURE).scan()


def test_finds_unused_python_file(result):
    paths = {f.path for f in result.findings if f.kind == FindingKind.UNUSED_PYTHON_FILE}
    assert any("old_helper.py" in p for p in paths)


def test_finds_unused_function(result):
    names = {f.name for f in result.findings if f.kind == FindingKind.UNUSED_FUNCTION}
    assert "unused_fn()" in names
    assert "used_fn()" not in names


def test_finds_unused_class(result):
    names = {f.name for f in result.findings if f.kind == FindingKind.UNUSED_CLASS}
    assert "OldManager" in names
    assert "UsedService" not in names


def test_finds_dead_fastapi_route(result):
    routes = [f for f in result.findings if f.kind == FindingKind.UNUSED_FASTAPI_ROUTE]
    assert any("old" in f.name.lower() or "/old" in f.name for f in routes)


def test_live_route_not_reported(result):
    routes = [f for f in result.findings if f.kind == FindingKind.UNUSED_FASTAPI_ROUTE]
    assert not any("/health" in f.name for f in routes)


def test_finds_unused_react_component(result):
    comps = [f for f in result.findings if f.kind == FindingKind.UNUSED_REACT_COMPONENT]
    assert any("OldButton" in f.name or "OldButton" in f.path for f in comps)


def test_used_frontend_not_reported_as_unused_file(result):
    unused_js = {f.path for f in result.findings if f.kind in {
        FindingKind.UNUSED_JS_FILE,
        FindingKind.UNUSED_REACT_COMPONENT,
    }}
    assert not any(p.endswith("utils.ts") for p in unused_js)
    assert not any(p.endswith("App.tsx") for p in unused_js)


def test_package_json_main_is_js_entrypoint(tmp_path: Path):
    package = tmp_path / "vscode-extension"
    package.mkdir()
    (package / "package.json").write_text('{"main": "./extension.js"}\n', encoding="utf-8")
    (package / "extension.js").write_text(
        "exports.activate = function activate() {};\n",
        encoding="utf-8",
    )

    result = Scanner(tmp_path, use_cache=False).scan()
    unused_js = {
        f.path
        for f in result.findings
        if f.kind in {FindingKind.UNUSED_JS_FILE, FindingKind.UNUSED_REACT_COMPONENT}
    }
    assert "vscode-extension/extension.js" not in unused_js


def test_finds_unused_images(result):
    images = {f.name for f in result.findings if f.kind == FindingKind.UNUSED_IMAGE}
    assert "logo_old.png" in images
    assert "banner2.jpg" in images
    assert "logo.svg" not in images


def test_finds_unused_sql(result):
    sql = {f.path for f in result.findings if f.kind == FindingKind.UNUSED_SQL_FILE}
    assert any("legacy.sql" in p for p in sql)
    assert not any("active_users.sql" in p for p in sql)


def test_finds_unused_config(result):
    configs = {f.path for f in result.findings if f.kind == FindingKind.UNUSED_CONFIG_FILE}
    assert any("config_old.json" in p for p in configs)
    assert not any("settings.yaml" in p for p in configs)


def test_finds_unused_env_var(result):
    keys = {f.name for f in result.findings if f.kind == FindingKind.UNUSED_ENV_VAR}
    assert "UNUSED_SECRET" in keys
    assert "API_KEY" not in keys
    assert "DB_HOST" not in keys


def test_finds_duplicate_env_vars(result):
    dups = [f for f in result.findings if f.kind == FindingKind.DUPLICATE_ENV_VAR]
    assert any("DB_HOST" in f.name and "DATABASE_HOST" in f.name for f in dups)


def test_risk_score_populated(result):
    assert result.risk_score in {"LOW", "MEDIUM", "HIGH", "NONE"}
    assert result.estimated_cleanup_minutes >= 0


def test_json_report_roundtrip(result):
    from deadcode.reporters import render_json
    import json

    payload = json.loads(render_json(result))
    assert "findings" in payload
    assert payload["stats"]["unused_python_files"] >= 1
    assert payload["stats"]["unused_images"] >= 1
    assert "assets" in payload["plugins_run"]
    assert "env" in payload["plugins_run"]
    assert "health" in payload
    assert 0 <= payload["health"]["score"] <= 100
