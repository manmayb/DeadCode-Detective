from pathlib import Path

import os

from deadcode.core.cache import ScanCache
from deadcode.core.config import load_full_config, path_matches
from deadcode.core.models import Finding, FindingKind
from deadcode.core.scanner import Scanner


def test_path_matches_directory_prefix():
    assert path_matches("tests/foo.py", "tests/")
    assert path_matches("tests", "tests/")
    assert not path_matches("app/tests_utils.py", "tests/")


def test_path_matches_glob():
    assert path_matches("a/b/foo.generated.ts", "*.generated.ts")
    assert path_matches("migrations/001.sql", "migrations/")


def test_deadcodeignore_loaded(tmp_path: Path):
    (tmp_path / ".deadcodeignore").write_text("secret/\n*.tmp\n", encoding="utf-8")
    (tmp_path / "keep.py").write_text("x=1\n", encoding="utf-8")
    secret = tmp_path / "secret"
    secret.mkdir()
    (secret / "x.py").write_text("y=1\n", encoding="utf-8")

    config = load_full_config(tmp_path)
    assert "secret/" in config.ignore

    result = Scanner(tmp_path, ignore=config.ignore, use_cache=False).scan()
    paths = [f.path for f in result.findings]
    assert not any("secret" in p for p in paths)


def test_pyproject_ignore(tmp_path: Path):
    (tmp_path / "pyproject.toml").write_text(
        '[tool.deadcode-detective]\nignore = ["vendor/"]\n',
        encoding="utf-8",
    )
    config = load_full_config(tmp_path)
    assert "vendor/" in config.ignore


def test_cache_roundtrip(tmp_path: Path):
    (tmp_path / "a.py").write_text("def unused():\n    return 1\n", encoding="utf-8")
    cache = ScanCache(tmp_path)
    files = [tmp_path / "a.py"]
    findings = [
        Finding(
            kind=FindingKind.UNUSED_FUNCTION,
            name="unused()",
            path="a.py",
            reason="No references found.",
            line=1,
            plugin="python",
        )
    ]
    cache.set_plugin("python", files, findings)
    loaded = cache.get_plugin("python", files)
    assert loaded is not None
    assert loaded[0].name == "unused()"

    # CI checkouts rewrite mtimes; unchanged content should still hit cache.
    stat = (tmp_path / "a.py").stat()
    os.utime(
        tmp_path / "a.py",
        ns=(stat.st_atime_ns + 1_000_000_000, stat.st_mtime_ns + 1_000_000_000),
    )
    cache_with_new_mtime = ScanCache(tmp_path)
    assert cache_with_new_mtime.get_plugin("python", files) is not None

    # Fingerprint changes invalidate
    (tmp_path / "a.py").write_text("def unused():\n    return 2\n", encoding="utf-8")
    cache2 = ScanCache(tmp_path)
    assert cache2.get_plugin("python", files) is None


def test_parallel_scan_matches_serial():
    fixture = Path(__file__).parent / "fixtures" / "sample_project"
    a = Scanner(fixture, jobs=1, use_cache=False).scan()
    b = Scanner(fixture, jobs=4, use_cache=False).scan()
    assert { (f.kind, f.path, f.name, f.line) for f in a.findings } == {
        (f.kind, f.path, f.name, f.line) for f in b.findings
    }


def test_github_report_contains_annotations():
    from deadcode.reporters.github import render_github

    fixture = Path(__file__).parent / "fixtures" / "sample_project"
    result = Scanner(fixture, use_cache=False).scan()
    text = render_github(result)
    assert "DeadCode Detective" in text
    if result.findings:
        assert "::warning file=" in text
