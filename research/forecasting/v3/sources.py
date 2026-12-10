"""Acquire only Siniestros and retain an immutable, verifiable source copy."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from ingestion.cnbs import METADATA_URL, RESOURCES, checksum, fetch, read_csv_bytes, require_columns, resource_url, write_json
from preprocessing.prepare import prepare_rows
from research.forecasting.audit import ROOT

RESOURCE = "siniestros"
RESOURCE_ID = RESOURCES[RESOURCE]
SOURCE_URL = resource_url(RESOURCE_ID)
SNAPSHOTS = ROOT / ".local/forecasting/v3/snapshots"


def validate_package(raw):
    package = json.loads(raw)
    if not package.get("success") or not any(
        item["id"] == RESOURCE_ID and item.get("datastore_active")
        for item in package["result"]["resources"]
    ):
        raise ValueError("Siniestros is missing or inactive in official CNBS metadata")


def read_snapshot(raw_path, receipt_path, metadata_path):
    raw = raw_path.read_bytes()
    metadata = metadata_path.read_bytes()
    receipt = json.loads(receipt_path.read_bytes())
    validate_package(metadata)
    if (receipt["source_url"], receipt["resource_id"], receipt["http_status"]) != (SOURCE_URL, RESOURCE_ID, 200):
        raise ValueError("Unexpected official resource or unsuccessful receipt")
    if receipt["sha256"] != checksum(raw) or receipt["file_size"] != len(raw):
        raise ValueError("Source bytes differ from receipt")
    if receipt.get("metadata_sha256", checksum(metadata)) != checksum(metadata):
        raise ValueError("Package metadata differs from receipt")
    acquired = datetime.fromisoformat(receipt["download_timestamp"])
    if acquired.utcoffset() is None or acquired > datetime.now(timezone.utc):
        raise ValueError("Invalid acquisition date")
    columns, rows, encoding = read_csv_bytes(raw)
    schema = require_columns(columns)
    if receipt.get("rows", len(rows)) != len(rows):
        raise ValueError("CSV record count differs from receipt")
    prepared = prepare_rows(rows, RESOURCE)
    dates = [row["report_date"] for row in prepared if row["report_date"]]
    if not dates or max(dates) > acquired.date().isoformat():
        raise ValueError("Reporting date absent or later than acquisition")
    return prepared, {
        **receipt, "metadata_sha256": checksum(metadata), "encoding": encoding,
        "rows": len(rows), "schema": schema, "first_report_date": min(dates),
        "last_report_date": max(dates), "october_2026_rows": dates.count("2026-10-31"),
    }


def acquire(snapshot_root=SNAPSHOTS):
    metadata, metadata_http = fetch(METADATA_URL)
    validate_package(metadata)
    raw, headers = fetch(SOURCE_URL)
    acquired = datetime.now(timezone.utc)
    snapshot_id = f"cnbs-{acquired:%Y%m%dT%H%M%S%fZ}-{checksum(raw)[:12]}"
    snapshot_root.mkdir(parents=True, exist_ok=True)
    target = snapshot_root / snapshot_id
    with TemporaryDirectory(dir=snapshot_root) as temporary:
        staging = Path(temporary) / "snapshot"
        staging.mkdir()
        raw_path = staging / "siniestros.csv"
        receipt_path = staging / "receipt.json"
        metadata_path = staging / "dataset.metadata.json"
        raw_path.write_bytes(raw)
        metadata_path.write_bytes(metadata)
        write_json(receipt_path, {
            **headers, "snapshot_id": snapshot_id, "resource_id": RESOURCE_ID, "source_url": SOURCE_URL,
            "download_timestamp": acquired.isoformat(), "sha256": checksum(raw), "file_size": len(raw),
            "metadata_url": METADATA_URL, "metadata_sha256": checksum(metadata),
            "metadata_http": metadata_http, "retrieval_method": "official-datastore-http",
        })
        _, info = read_snapshot(raw_path, receipt_path, metadata_path)
        write_json(receipt_path, info)
        if target.exists():
            raise FileExistsError(target)
        staging.rename(target)
    print(json.dumps(info, ensure_ascii=False, indent=2))
    print(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    acquire()
