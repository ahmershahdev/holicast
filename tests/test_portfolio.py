import struct
from pathlib import Path


def test_portfolio_media():
    assets = Path("docs/assets")
    for name in ("desktop-preview.png", "mobile-preview.png", "social-card.png", "walkthrough.mp4"):
        assert (assets / name).stat().st_size > 0
    assert struct.unpack(">II", (assets / "social-card.png").read_bytes()[16:24]) == (1200, 630)
