from deadcode.parsers.python_parser import parse_python_module
from pathlib import Path


def test_parse_functions_and_imports(tmp_path: Path):
    src = '''
import os
from math import sqrt

def alive():
    return sqrt(4)

def dead():
    return 0

class Thing:
    pass
'''
    path = tmp_path / "mod.py"
    path.write_text(src)
    info = parse_python_module(tmp_path, path, src)
    assert "os" in info.imports or any(i.startswith("os") for i in info.imports)
    names = {f.name for f in info.functions}
    assert names == {"alive", "dead"}
    assert {c.name for c in info.classes} == {"Thing"}


def test_parse_counts_function_default_references(tmp_path: Path):
    src = '''
import typer

def version_callback(value: bool):
    return value

def main(
    version: bool = typer.Option(False, callback=version_callback),
):
    pass
'''
    path = tmp_path / "cli.py"
    path.write_text(src)
    info = parse_python_module(tmp_path, path, src)
    assert info.name_refs["version_callback"] == 1
