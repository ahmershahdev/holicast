import tomllib
from pathlib import Path

import holicast


def test_package_imports():
    assert holicast.__doc__


def test_release_metadata():
    project = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["name"] == "holicast"
    assert project["maintainers"][0]["email"] == "support@ahmershah.dreaas"
    assert project["urls"]["Homepage"] == "https://holicast.ahmershah.dev"
    assert "version: " + project["version"] in Path("CITATION.cff").read_text(encoding="utf-8")
