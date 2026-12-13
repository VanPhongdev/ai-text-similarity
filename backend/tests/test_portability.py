"""Offline portability checks, no database or model download."""
import csv
import hashlib
import json
from pathlib import Path
import unicodedata

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_operational_release():
    data = ROOT / "datasets/references"
    manifest = json.loads((data / "manifest.json").read_bytes())
    metadata = data / "metadata.csv"
    assert hashlib.sha256(metadata.read_bytes()).hexdigest() == manifest["metadata_sha256"]
    with metadata.open(encoding="utf-8") as stream:
        records = list(csv.DictReader(stream))
    assert len(records) == len(manifest["files"]) == 750
    assert sum(int(r["chunks"]) for r in records) == 3543
    assert len(list((data / "documents").glob("*.txt"))) == 740
    for row in records:
        key = row["document_id"]
        path = data / "documents" / (key + ".txt")
        assert row["license_url"] and row["attribution"] and row["changes"]
        if row["distribution"] == "optional":
            assert not path.exists() and row["pdf_url"].startswith("https://jos.hueuni.edu.vn/")
            continue
        raw = path.read_bytes()
        assert b"\r" not in raw and unicodedata.is_normalized("NFC", raw.decode())
        assert hashlib.sha256(raw).hexdigest() == manifest["files"][key] == row["normalized_sha256"]


def test_offline_model_repair(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import download_model

    data = b"local fixture"
    monkeypatch.setattr(download_model, "E5_FILES", {"fixture": hashlib.sha256(data).hexdigest()})
    source, dest = tmp_path / "source", tmp_path / "model"
    source.mkdir()
    with pytest.raises(RuntimeError):
        download_model.prepare(dest, source=source, offline=True)
    (source / "fixture").write_bytes(data)
    download_model.prepare(dest, source=source)
    assert download_model.prepare(dest, offline=True) == dest
    (dest / "fixture").write_bytes(b"broken")
    download_model.prepare(dest, source=source, offline=True)
    assert (dest / "fixture").read_bytes() == data


def test_aggregate_only():
    metrics = json.loads((ROOT / "frontend/src/pages/ai05.json").read_bytes())
    assert metrics["tp"] + metrics["fn"] + metrics["fp"] + metrics["tn"] == metrics["n"]
    assert metrics["fpr"] == pytest.approx(metrics["fp"] / (metrics["fp"] + metrics["tn"]))
    assert all(isinstance(value, (int, float)) for k, value in metrics.items() if k != "version")
