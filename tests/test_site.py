import base64
import gzip
import hashlib
import json
import re
import struct
import subprocess
import sys
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

import pytest

from scripts.build_site import fingerprint_assets, publish_site

DOMAIN = "https://holicast.ahmershah.dev/"


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.headings = 0
        self.forms = 0
        self.canonical = None
        self.meta = {}
        self.scrollable = []
        self.scrollable_elements = 0

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "h1":
            self.headings += 1
        if tag == "form":
            self.forms += 1
        if tag in ("table", "pre"):
            self.scrollable_elements += 1
        if "scroll-region" in attributes.get("class", "").split():
            self.scrollable.append((attributes.get("tabindex"), attributes.get("role"), attributes.get("aria-label")))
        if tag == "link" and attributes.get("rel") == "canonical":
            self.canonical = attributes.get("href")
        if tag == "meta" and ("name" in attributes or "property" in attributes):
            self.meta[attributes.get("name", attributes.get("property"))] = attributes.get("content")
        for name in ("src", "href"):
            if attributes.get(name):
                self.links.append(attributes[name])


def test_site_metadata(tmp_path):
    site = tmp_path / "site"
    subprocess.run([sys.executable, "scripts/build_site.py", "--output", str(site)], check=True)
    index = (site / "index.html").read_text(encoding="utf-8")
    headers = (site / "_headers").read_text(encoding="utf-8")
    for name in ["robots.txt", "sitemap.xml", "llms.txt", "llms-full.txt", "assets/mark.svg", "sw.js"]:
        assert (site / name).is_file()
    assert "holicast.ahmershah.dev/sitemap.xml" in (site / "robots.txt").read_text()
    assert "software" in index.lower()
    assert "form-action 'none'" in headers and "frame-ancestors 'none'" in headers
    assert "Cache-Control: public, max-age=31536000, immutable" in headers
    assert "/robots.txt\n  Cache-Control: public, max-age=0, must-revalidate" in headers
    assert "unsafe-inline" not in headers and "unsafe-eval" not in headers
    css = (site / "assets/site.css").read_text(encoding="utf-8")
    assert "::selection" in css and "scrollbar-width:thin" in css
    assert re.search(r"h1,h2\s*\{\s*user-select:none", css)
    assert "support@ahmershah.dev" in index and "https://ahmershah.dev" in index
    assert f"{DOMAIN}assets/social-card.png" in index
    image_header = (site / "assets/social-card.png").read_bytes()[:24]
    assert struct.unpack(">II", image_header[16:24]) == (1200, 630)

    sitemap = ElementTree.parse(site / "sitemap.xml")
    urls = {element.text for element in sitemap.findall(".//{*}loc")}
    assert gzip.decompress((site / "sitemap.xml.gz").read_bytes()) == (site / "sitemap.xml").read_bytes()
    assert not sitemap.findall(".//{*}lastmod")
    canonical_urls = set()
    descriptions = set()
    for page in site.rglob("*.html"):
        html = page.read_text(encoding="utf-8")
        assert not re.search(r"\sstyle\s*=", html)
        document = Document()
        document.feed(html)
        assert document.headings == 1 and document.forms == 0
        assert len(document.scrollable) == document.scrollable_elements, page
        assert all(index == "0" and role == "group" and label for index, role, label in document.scrollable)
        if page.name in ("404.html", "offline.html"):
            assert 'content="noindex, follow"' in html
            assert "<script" not in html
        else:
            assert document.canonical in urls
            assert document.canonical.startswith(DOMAIN)
            assert document.canonical == DOMAIN + page.relative_to(site).as_posix().removesuffix("index.html")
            assert document.canonical not in canonical_urls
            canonical_urls.add(document.canonical)
            meta = document.meta
            assert meta["description"] and meta["description"] not in descriptions
            descriptions.add(meta["description"])
            assert meta["robots"] == "index, follow"
            assert meta["og:url"] == document.canonical
            assert meta["og:title"] and meta["og:description"] == meta["description"]
            assert meta["og:site_name"] == "HoliCast"
            assert meta["twitter:card"] == "summary_large_image"
            assert meta["twitter:image"] == meta["og:image"]
            assert meta["twitter:description"] == meta["og:description"]
            assert meta["twitter:image:alt"] and meta["og:image:alt"]
            schemas = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
            assert schemas
            assert any(json.loads(schema)["@type"] == "SoftwareSourceCode" for schema in schemas)
            for schema in schemas:
                digest = base64.b64encode(hashlib.sha256(schema.encode()).digest()).decode()
                assert f"'sha256-{digest}'" in headers
            if page.parent != site:
                breadcrumb = next(
                    json.loads(schema)
                    for schema in schemas
                    if json.loads(schema)["@type"] == "BreadcrumbList"
                )
                assert breadcrumb["itemListElement"][-1]["item"] == document.canonical
        for link in document.links:
            parsed = urlsplit(link)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            target = (
                site / parsed.path.lstrip("/")
                if parsed.path.startswith("/")
                else page.parent / unquote(parsed.path)
            )
            if target.is_dir():
                target /= "index.html"
            assert target.is_file(), (page, link)

    for asset in (site / "assets/versioned").iterdir():
        assert hashlib.sha256(asset.read_bytes()).hexdigest()[:16] in asset.name
    assert "assets/versioned/site." in index
    assert "assets/versioned/mark." in index
    assert all(not url.endswith("/404.html") for url in urls)
    assert all(not url.endswith("/offline.html") for url in urls)
    assert canonical_urls == urls
    llms = (site / "llms.txt").read_text(encoding="utf-8")
    assert set(re.findall(r"\]\((https://holicast\.ahmershah\.dev/[^)]+)\)", llms)) <= urls
    assert "HoliCast" in (site / "llms-full.txt").read_text(encoding="utf-8")
    registration = re.search(r"<script>(.*?)</script>", index, re.S).group(1)
    digest = base64.b64encode(hashlib.sha256(registration.encode()).digest()).decode()
    assert f"'sha256-{digest}'" in headers
    assert "worker-src 'self'" in headers
    assert "/sw.js\n  Cache-Control: no-cache, must-revalidate" in headers
    worker = (site / "sw.js").read_text(encoding="utf-8")
    assert "__CACHE_" not in worker
    cache_paths = json.loads(re.search(r"const ASSETS = (.*?);", worker).group(1))
    assert "/offline.html" in cache_paths
    assert len(cache_paths) == 3
    assert all((site / path.lstrip("/")).is_file() for path in cache_paths)
    assert "You're offline." in (site / "offline.html").read_text(encoding="utf-8")


def test_asset_change_generates_a_new_url(tmp_path):
    assets = tmp_path / "assets"
    assets.mkdir()
    for name in ("site.css", "mark.svg", "scenario.svg"):
        (assets / name).write_text("first", encoding="utf-8")
    page = tmp_path / "index.html"
    page.write_text('<link href="assets/site.css">', encoding="utf-8")
    fingerprint_assets(tmp_path)
    first = page.read_text(encoding="utf-8")
    (assets / "site.css").write_text("second", encoding="utf-8")
    page.write_text('<link href="assets/site.css">', encoding="utf-8")
    fingerprint_assets(tmp_path)
    assert page.read_text(encoding="utf-8") != first


def test_concurrent_builds_serialize_same_output(tmp_path):
    site = tmp_path / "site"
    command = [sys.executable, "scripts/build_site.py", "--output", str(site)]
    first, second = subprocess.Popen(command), subprocess.Popen(command)
    assert first.wait(timeout=60) == second.wait(timeout=60) == 0
    assert (site / "index.html").is_file()
    assert (site / "_headers").read_text(encoding="utf-8").count("/assets/versioned/*") == 1
    assert len(list((site / "assets/versioned").iterdir())) == 3


def test_failed_build_preserves_previous_site(tmp_path, monkeypatch):
    site = tmp_path / "site"
    site.mkdir()
    existing = site / "index.html"
    existing.write_text("previous", encoding="utf-8")

    def fail(staged):
        staged.mkdir()
        (staged / "index.html").write_text("partial", encoding="utf-8")
        raise RuntimeError("build failure")

    monkeypatch.setattr("scripts.build_site.build", fail)
    with pytest.raises(RuntimeError, match="build failure"):
        publish_site(site)
    assert existing.read_text(encoding="utf-8") == "previous"


def test_build_rejects_unrelated_nonempty_directory(tmp_path):
    path = tmp_path / "unrelated"
    path.mkdir()
    preserved = path / "keep.txt"
    preserved.write_text("keep", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "scripts/build_site.py", "--output", str(path)], capture_output=True
    )
    assert result.returncode != 0
    assert preserved.read_text(encoding="utf-8") == "keep"
