from pathlib import Path

from deadcode.core.project import Project


def test_project_discovers_py_and_skips_venv(tmp_path: Path):
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "x.py").write_text("x = 1\n")
    venv = tmp_path / ".venv" / "lib"
    venv.mkdir(parents=True)
    (venv / "y.py").write_text("y = 1\n")

    project = Project.discover(tmp_path)
    rels = {project.relative(p) for p in project.files}
    assert "app/x.py" in rels
    assert not any(".venv" in r for r in rels)


def test_ignore_option(tmp_path: Path):
    (tmp_path / "keep.py").write_text("a=1\n")
    ignored = tmp_path / "ignored"
    ignored.mkdir()
    (ignored / "nope.py").write_text("b=1\n")

    project = Project.discover(tmp_path, ignore=["ignored"])
    rels = {project.relative(p) for p in project.files}
    assert "keep.py" in rels
    assert "ignored/nope.py" not in rels
