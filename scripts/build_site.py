"""Build the static site and generate security headers and machine-readable docs."""

import argparse
import base64
import gzip
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from filelock import FileLock


def fingerprint_assets(site):
    assets = site / "assets"
    versioned = assets / "versioned"
    versioned.mkdir(exist_ok=True)
    replacements = {}
    for filename in ("site.css", "mark.svg", "scenario.svg"):
        source = assets / filename
        content = source.read_bytes()
        digest = hashlib.sha256(content).hexdigest()[:16]
        target = versioned / f"{source.stem}.{digest}{source.suffix}"
        target.write_bytes(content)
        replacements[f"assets/{filename}"] = f"assets/versioned/{target.name}"

    for document in site.rglob("*.html"):
        html = document.read_text(encoding="utf-8")
        for old, new in replacements.items():
            html = html.replace(old, new)
        document.write_text(html, encoding="utf-8")


def build(site):
    subprocess.run(
        [sys.executable, "-m", "mkdocs", "build", "--strict", "--site-dir", str(site)], check=True
    )
    fingerprint_assets(site)
    sitemap = site / "sitemap.xml"
    xml = re.sub(r"(?m)^\s*<lastmod>[^<]+</lastmod>\s*\n", "\n", sitemap.read_text(encoding="utf-8"))
    sitemap.write_bytes(xml.encode())
    (site / "sitemap.xml.gz").write_bytes(gzip.compress(xml.encode(), mtime=0))
    offline = (site / "offline.html").read_text(encoding="utf-8")
    offline_assets = ["/offline.html", *sorted(set(re.findall(r'(/assets/versioned/[^"]+)', offline)))]
    worker = (site / "sw.js").read_text(encoding="utf-8")
    digest = hashlib.sha256((worker + offline + json.dumps(offline_assets)).encode()).hexdigest()[:16]
    (site / "sw.js").write_text(
        worker.replace("__CACHE_NAME__", f"holicast-offline-{digest}").replace(
            "__CACHE_ASSETS__", json.dumps(offline_assets)
        ),
        encoding="utf-8",
    )
    scripts = set()
    for document in site.rglob("*.html"):
        html = document.read_text(encoding="utf-8")
        for schema in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
            json.loads(schema)
        scripts.update(re.findall(r"<script(?: type=\"application/ld\+json\")?>(.*?)</script>", html, re.S))
    hashes = " ".join(
        "'sha256-" + base64.b64encode(hashlib.sha256(script.encode()).digest()).decode() + "'"
        for script in sorted(scripts)
    )
    headers = f"""/*
  Content-Security-Policy: default-src 'none'; script-src {hashes}; script-src-attr 'none'; worker-src 'self'; style-src 'self'; style-src-attr 'none'; img-src 'self'; media-src 'self'; font-src 'self'; connect-src 'none'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  Strict-Transport-Security: max-age=31536000
  X-Frame-Options: DENY
/assets/versioned/*
  Cache-Control: public, max-age=31536000, immutable
/sw.js
  Cache-Control: no-cache, must-revalidate
  Content-Security-Policy: default-src 'none'; connect-src 'self'
/offline.html
  Cache-Control: no-cache, must-revalidate
  X-Robots-Tag: noindex, follow
/404.html
  Cache-Control: no-store
  X-Robots-Tag: noindex, follow
"""
    stable_paths = [
        f"/assets/{asset.name}" for asset in sorted((site / "assets").iterdir()) if asset.is_file()
    ]
    stable_paths.extend(
        f"/{name}"
        for name in ("robots.txt", "sitemap.xml", "sitemap.xml.gz", "llms.txt", "llms-full.txt")
    )
    headers += "".join(
        f"{path}\n  Cache-Control: public, max-age=0, must-revalidate\n" for path in stable_paths
    )
    (site / "_headers").write_text(headers, encoding="utf-8")
    documents = [Path("README.md")] + [
        Path("docs") / name
        for name in (
            "guide.md",
            "api.md",
            "benchmarks.md",
            "data.md",
            "security.md",
            "roadmap.md",
            "portfolio.md",
            "upstream-proposal.md",
        )
    ]
    (site / "llms-full.txt").write_text(
        "\n\n".join(path.read_text(encoding="utf-8") for path in documents),
        encoding="utf-8",
    )


def publish_site(site):
    scratch = Path(tempfile.mkdtemp(prefix=".holicast-site-", dir=site.parent))
    staged = scratch / "next"
    previous = scratch / "previous"
    published = False
    try:
        build(staged)
        if site.exists():
            if not site.is_dir():
                raise ValueError(f"Expected a site directory: {site}")
            site.rename(previous)
        try:
            staged.rename(site)
        except OSError:
            if previous.exists():
                previous.rename(site)
            raise
        published = True
    finally:
        if published or not previous.exists():
            shutil.rmtree(scratch)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("site"))
    site = parser.parse_args().output.resolve()
    root = Path(__file__).resolve().parents[1]
    if (
        site == root
        or site in root.parents
        or any(site.is_relative_to(root / name) for name in ("docs", "theme"))
    ):
        parser.error(
            "The output directory must be separate from the documentation sources and repository root"
        )
    site.parent.mkdir(parents=True, exist_ok=True)
    with FileLock(str(site.parent / f".site-build-{site.name}.lock"), timeout=60):
        markers = ("index.html", "sitemap.xml", "assets/site.css")
        if (
            site.is_dir()
            and any(site.iterdir())
            and not all((site / marker).is_file() for marker in markers)
        ):
            parser.error(
                "The output directory must be empty or contain a previous HoliCast site build"
            )
        publish_site(site)


if __name__ == "__main__":
    main()
