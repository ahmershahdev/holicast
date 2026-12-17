"""Download a versioned OPSD data release without committing the raw data."""

import argparse
import hashlib
import os
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

from filelock import FileLock

from benchmarks.paths import generated_path

OPSD_URL = (
    "https://data.open-power-system-data.org/time_series/2020-10-06/"
    "time_series_60min_singleindex.csv"
)
OPSD_SHA256 = "6a7f2bc571314cbf9c321cc03437691cd4be95c3a6f075e60ff99e8035c704c8"
TURKEY_URL = (
    "https://data.mendeley.com/public-files/datasets/7z3fndwnjv/files/"
    "12bdd5ef-66ec-4c46-82e6-fa4a076f6185/file_downloaded"
)
TURKEY_SHA256 = "6547764b76561faccd9a6297344d5fbfe4807cbfe1565adc0eee1c34babf3c7d"


def _download(url, target, sha256=None):
    temporary = tempfile.NamedTemporaryFile(dir=target.parent, delete=False)
    path = Path(temporary.name)
    try:
        digest = hashlib.sha256()
        request = Request(url, headers={"User-Agent": "HoliCast/0.1 (https://ahmershah.dev)"})
        with temporary:
            with urlopen(request, timeout=90) as response:
                while chunk := response.read(1024 * 1024):
                    temporary.write(chunk)
                    digest.update(chunk)
        if sha256 is not None and digest.hexdigest() != sha256:
            raise ValueError("Downloaded file checksum mismatch")
        os.replace(path, target)
    finally:
        path.unlink(missing_ok=True)


def download(url, target, sha256=None):
    target.parent.mkdir(parents=True, exist_ok=True)
    with FileLock(str(target.parent / f".{target.name}.download.lock"), timeout=180):
        _download(url, target, sha256)


def ensure_download(url, target, sha256=None):
    target.parent.mkdir(parents=True, exist_ok=True)
    with FileLock(str(target.parent / f".{target.name}.download.lock"), timeout=180):
        if target.is_file():
            if sha256 is None:
                return
            with target.open("rb") as cached:
                if hashlib.file_digest(cached, "sha256").hexdigest() == sha256:
                    return
        _download(url, target, sha256)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=["germany", "turkey"], default="germany")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    filename = "turkey-v1.csv" if args.source == "turkey" else "opsd-2020-10-06.csv"
    try:
        target = generated_path(args.output or Path("data") / filename, "data", file=True)
    except ValueError as error:
        parser.error(str(error))
    if args.source == "turkey":
        download(TURKEY_URL, target, TURKEY_SHA256)
    else:
        download(OPSD_URL, target, OPSD_SHA256)


if __name__ == "__main__":
    main()
