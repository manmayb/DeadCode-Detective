from pathlib import Path

from deadcode.core.fixer import SAFE_FILE_KINDS, apply_safe_fixes, safe_findings
from deadcode.core.health import compute_health
from deadcode.core.models import Finding, FindingKind, ScanResult, ScanStats
from deadcode.core.scanner import Scanner


def test_health_perfect_when_clean():
    result = ScanResult(root=Path("."))
    result.finalize(file_count=10)
    assert result.health_score == 100
    assert result.health_grade == "A+"


def test_health_drops_with_findings():
    result = ScanResult(root=Path("."))
    for _ in range(5):
        result.add(
            Finding(
                kind=FindingKind.UNUSED_PYTHON_FILE,
                name="x.py",
                path="x.py",
                reason="unused",
            ),
            loc=20,
        )
    result.finalize(file_count=50)
    assert result.health_score < 100
    assert result.health_grade != "A+"


def test_safe_findings_only_files():
    result = ScanResult(root=Path("."))
    result.add(
        Finding(
            kind=FindingKind.UNUSED_FUNCTION,
            name="f()",
            path="a.py",
            reason="x",
            line=1,
        )
    )
    result.add(
        Finding(
            kind=FindingKind.UNUSED_PYTHON_FILE,
            name="b.py",
            path="b.py",
            reason="x",
        )
    )
    safe = safe_findings(result)
    assert len(safe) == 1
    assert safe[0].kind == FindingKind.UNUSED_PYTHON_FILE


def test_dry_run_does_not_delete(tmp_path: Path):
    victim = tmp_path / "orphan.py"
    victim.write_text("def orphan():\n    pass\n", encoding="utf-8")
    result = ScanResult(root=tmp_path)
    result.add(
        Finding(
            kind=FindingKind.UNUSED_PYTHON_FILE,
            name="orphan.py",
            path="orphan.py",
            reason="No imports",
        ),
        loc=2,
    )
    report = apply_safe_fixes(result, dry_run=True)
    assert victim.is_file()
    assert report.actions[0].dry_run is True
    assert report.applied_count == 0


def test_fix_deletes_file(tmp_path: Path):
    victim = tmp_path / "orphan.py"
    victim.write_text("def orphan():\n    pass\n", encoding="utf-8")
    result = ScanResult(root=tmp_path)
    result.add(
        Finding(
            kind=FindingKind.UNUSED_PYTHON_FILE,
            name="orphan.py",
            path="orphan.py",
            reason="No imports",
        ),
        loc=2,
    )
    report = apply_safe_fixes(result, dry_run=False)
    assert not victim.exists()
    assert report.applied_count == 1


def test_fix_skips_functions(tmp_path: Path):
    src = tmp_path / "mod.py"
    src.write_text("def keep():\n    return 1\n\ndef dead():\n    return 2\n", encoding="utf-8")
    result = ScanResult(root=tmp_path)
    result.add(
        Finding(
            kind=FindingKind.UNUSED_FUNCTION,
            name="dead()",
            path="mod.py",
            reason="No refs",
            line=4,
        )
    )
    report = apply_safe_fixes(result, dry_run=False)
    assert src.is_file()
    assert len(report.actions) == 0
    assert len(report.skipped) == 1


def test_fix_refuses_path_escape(tmp_path: Path):
    result = ScanResult(root=tmp_path)
    result.add(
        Finding(
            kind=FindingKind.UNUSED_PYTHON_FILE,
            name="evil",
            path="../outside.py",
            reason="x",
        )
    )
    report = apply_safe_fixes(result, dry_run=False)
    assert report.actions[0].deleted is False
    assert "escapes" in report.actions[0].message.lower()


def test_fixture_scan_has_health():
    fixture = Path(__file__).parent / "fixtures" / "sample_project"
    result = Scanner(fixture, use_cache=False).scan()
    assert 0 <= result.health_score <= 100
    assert result.health_grade
    assert result.health_summary


def test_compute_health_dict():
    result = ScanResult(root=Path("."))
    health = compute_health(result)
    assert health.as_dict()["score"] == 100
