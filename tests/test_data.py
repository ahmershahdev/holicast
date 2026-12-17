import hashlib
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import pytest

from benchmarks.download import download, ensure_download
from benchmarks.prepare import daily_load
from benchmarks.run import read_records, turkey_data


def test_atomic_download(tmp_path):
    source = tmp_path / "source.csv"
    target = tmp_path / "data" / "download.csv"
    source.write_text("load\n42\n", encoding="utf-8")
    download(source.as_uri(), target)
    assert target.read_bytes() == source.read_bytes()


def test_failed_checksum_keeps_previous_download(tmp_path):
    source = tmp_path / "source.csv"
    target = tmp_path / "download.csv"
    source.write_text("new", encoding="utf-8")
    target.write_text("old", encoding="utf-8")
    with pytest.raises(ValueError, match="checksum mismatch"):
        download(source.as_uri(), target, sha256="invalid")
    assert target.read_text(encoding="utf-8") == "old"
    assert set(tmp_path.iterdir()) <= {source, target, tmp_path / ".download.csv.download.lock"}


def test_daily_missing_values():
    timestamp = pd.date_range("2024-01-01", periods=48, freq="h", tz="UTC")
    frame = pd.DataFrame({"timestamp": timestamp, "load": 1.0})
    frame.loc[25, "load"] = None
    series = daily_load(frame, "timestamp", "load", "UTC")
    assert series.iloc[0] == 1
    assert pd.isna(series.iloc[1])


def test_turkey_supply_loader(tmp_path, monkeypatch):
    path = tmp_path / "turkey.csv"
    timestamp = pd.date_range("2018-01-01", periods=48, freq="h")
    pd.DataFrame({"Datetime": timestamp, "total": 200, "est_demand": 999}).to_csv(path, index=False)
    monkeypatch.setattr("benchmarks.run.ensure_download", lambda *args: None)
    series, records = turkey_data(path)
    assert len(series) == 2
    assert series.eq(200).all()
    assert all(record.known_at.isoformat() == "2017-12-31" for record in records)


def test_corrupt_cached_download_is_repaired(tmp_path):
    source = tmp_path / "source.csv"
    target = tmp_path / "cached.csv"
    source.write_bytes(b"valid")
    target.write_bytes(b"corrupt")
    digest = hashlib.sha256(b"valid").hexdigest()
    ensure_download(source.as_uri(), target, digest)
    assert target.read_bytes() == b"valid"
    source.unlink()
    ensure_download(source.as_uri(), target, digest)
    assert target.read_bytes() == b"valid"


def test_concurrent_downloads_publish_complete_file(tmp_path):
    source = tmp_path / "source.csv"
    target = tmp_path / "cached.csv"
    source.write_bytes(b"valid" * 10000)
    sha256 = hashlib.sha256(source.read_bytes()).hexdigest()
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [
            executor.submit(ensure_download, source.as_uri(), target, sha256) for _ in range(8)
        ]
        for future in futures:
            future.result()
    assert target.read_bytes() == source.read_bytes()


def test_calendar_csv_preserves_event_identity(tmp_path):
    path = tmp_path / "calendar.csv"
    path.write_text(
        "day,name,status,known_at,event_id\n2025-01-01,Event,confirmed,2024-12-30,event-1\n",
        encoding="utf-8",
    )
    assert read_records(path)[0].event_id == "event-1"


def test_download_cli_rejects_output_outside_data(tmp_path, monkeypatch):
    from benchmarks.download import main

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["download", "--output", "../outside.csv"])
    monkeypatch.setattr(
        "benchmarks.download.download", lambda *args: pytest.fail("Network access attempted")
    )
    with pytest.raises(SystemExit, match="2"):
        main()
    assert not (tmp_path.parent / "outside.csv").exists()


def test_generated_paths_reject_traversal(tmp_path, monkeypatch):
    from pathlib import Path

    from benchmarks.paths import generated_path

    monkeypatch.chdir(tmp_path)
    assert (
        generated_path(Path("data/result.csv"), "data", file=True) == tmp_path / "data/result.csv"
    )
    with pytest.raises(ValueError, match="Output must be inside"):
        generated_path(Path("data/../outside.csv"), "data", file=True)
