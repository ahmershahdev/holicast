from pathlib import Path
from xml.etree import ElementTree


def test_report_figures_exist():
    report = Path("docs/benchmarks.md").read_text(encoding="utf-8")
    for name in ("germany-mae.svg", "turkey-mae.svg"):
        assert f"assets/{name}" in report
        assert ElementTree.parse(Path("docs/assets") / name).getroot().tag.endswith("svg")
