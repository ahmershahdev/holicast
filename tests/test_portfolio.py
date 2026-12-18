import re
import struct
from pathlib import Path


def test_portfolio_media():
    assets = Path("docs/assets")
    for name in (
        "desktop-preview.png", "mobile-preview.png", "404-preview.png",
        "offline-preview.png", "social-card.png", "walkthrough.mp4",
    ):
        assert (assets / name).stat().st_size > 0
    assert struct.unpack(">II", (assets / "social-card.png").read_bytes()[16:24]) == (1200, 630)


def test_readme_visuals_and_links():
    readme = Path("README.md").read_text(encoding="utf-8")
    assert '<div align="center">' in readme
    assert 'src="docs/assets/mark.svg"' in readme
    assert "support@ahmershah.dev" in readme
    gallery = re.search(r'<table align="center">(.*?)</table>', readme, re.S).group(1)
    rows = re.findall(r"<tr>(.*?)</tr>", gallery, re.S)
    assert len(rows) == 2
    assert all(len(re.findall(r"<td\b", row)) == 2 for row in rows)
    assert len(re.findall(r'<img src="docs/assets/[^"]+-preview\.png"', gallery)) == 4
    for url in (
        "https://ahmershah.dev/projects/holicast",
        "https://ahmershah.dev/projects/holicast/walkthrough-720.mp4",
        "https://ahmershah.dev/blogs/holicast-case-study-calendar-aware-forecasting",
        "https://ahmershah.dev/blogs/a-holiday-date-is-not-enough-for-a-forecast",
    ):
        assert url in readme
        assert url in Path("docs/portfolio.md").read_text(encoding="utf-8")
    for url in (
        "https://gitlab.com/ahmershahdev/holicast",
        "https://codeberg.org/ahmershahdev/holicast",
        "https://bitbucket.org/ahmershahdev/holicast",
    ):
        assert url in readme
        assert url in Path("docs/portfolio.md").read_text(encoding="utf-8")
    for diagram in ("flowchart LR", "sequenceDiagram", "erDiagram"):
        assert diagram in readme
    local_links = re.findall(r'(?:(?:href|src)="|\]\()((?:docs/|LICENSE|AGENTS\.md|CITATION\.cff)[^"\s)]*)', readme)
    assert local_links
    assert all(Path(path).is_file() for path in local_links)
