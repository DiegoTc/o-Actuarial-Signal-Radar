"""Offline, snapshot-pinned V3 monitoring tests. Fixtures never touch live data."""
import csv
import hashlib
import json
import shutil
import threading
from decimal import Decimal
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from dashboard.deployment import settings
from dashboard.forecast import ROOT, V3, release
from dashboard.forecast_executive import executive_summary
from dashboard.forecast_monitoring import ForecastMonitoring
from dashboard.server import create_handler
from test_forecast_dashboard import get

import sys
sys.path.insert(0, str(ROOT))
from research.forecasting.v3.monitoring import update as monitor
from research.forecasting.v3.sources import RESOURCE_ID, SOURCE_URL


def write_capture(root, name, timestamp, rows):
    folder = root / name
    folder.mkdir(parents=True)
    raw_path = folder / "siniestros.csv"
    with raw_path.open("w", newline="", encoding="utf-8") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(["_id", "Fecha Reporte", "CodInstitucion", "Institucion", "RamoPadre", "Ramo", "CodMoneda", "Moneda", "Saldo"])
        for i, (dt, code, currency, amount) in enumerate(rows):
            w.writerow([i, dt, code, "Seguro " + code, "Seguros Generales", "Vehículos Automotores", currency,
                        "Nacional" if currency == "1" else "Extranjera", amount])
    raw = raw_path.read_bytes()
    meta = json.dumps({"success":True, "result":{"resources":[{"id":RESOURCE_ID, "datastore_active":True}]}}).encode()
    (folder / "dataset.metadata.json").write_bytes(meta)
    receipt = dict(snapshot_id=name, resource_id=RESOURCE_ID, source_url=SOURCE_URL, http_status=200,
                   download_timestamp=timestamp, file_size=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                   metadata_sha256=hashlib.sha256(meta).hexdigest(), rows=len(rows))
    (folder / "receipt.json").write_text(json.dumps(receipt))
    return folder, receipt


def from_folder(folder):
    def acquire(private):
        target = private / folder.name
        shutil.copytree(folder, target)
        return target
    return acquire


@pytest.fixture
def series(tmp_path, monkeypatch):
    rows = [
        ("2026-08-31", "0601", "1", "10"), ("2026-09-30", "0601", "1", "17"),
        ("2026-08-31", "0613", "1", "50"), ("2026-09-30", "0613", "1", "72"),
        ("2026-08-31", "0613", "2", "1"), ("2026-09-30", "0613", "2", "6"),
    ]
    base, pin = write_capture(tmp_path, "cnbs-baseline", "2026-11-18T02:47:23.051050+00:00", rows)
    manifest, frozen = release(ROOT, V3)
    # Use the actual frozen forecast rows. Only substitute the test source receipt.
    monkeypatch.setattr(monitor, "release", lambda *_: (dict(manifest, phase1_snapshot=pin), frozen))
    return tmp_path / ".local/forecast-v3-monitoring", base, rows


def rows_of(store, token, **filters):
    return ForecastMonitoring(store.parents[1]).get({k: [v] for k, v in dict(version=token, **filters).items()})


def test_identical_receipts_replays_and_reordered_bytes(series, tmp_path):
    store, base, rows = series
    same, _ = write_capture(tmp_path, "cnbs-same", "2026-11-18T03:30:00+00:00", rows)
    one = monitor.update(store, base, from_folder(same))
    assert one["status"] == "IDENTICAL_BYTES" and not one["new_periods"]
    assert len(list((store / "versions").iterdir())) == 1
    before = (store / "state.json").read_bytes()
    assert monitor.update(store, downloader=from_folder(same)) == one
    assert (store / "state.json").read_bytes() == before
    reorder, _ = write_capture(tmp_path, "cnbs-reordered", "2026-11-18T04:30:00+00:00", rows[::-1])
    second = monitor.update(store, downloader=from_folder(reorder))
    assert second["status"] == "DIFFERENT_BYTES_WITHOUT_FORECAST_CHANGES"
    assert len(list((store / "snapshots").iterdir())) == 2
    assert len(list((store / "versions").iterdir())) == 1
    assert len(list((store / "checks").iterdir())) == 2


def test_new_period_and_revisions_keep_prior_evaluations(series, tmp_path):
    store, base, rows = series
    new_rows = rows + [("2026-10-31", "0601", "1", "20"), ("2026-10-31", "0613", "1", "73"), ("2026-10-31", "0613", "2", "5")]
    new, _ = write_capture(tmp_path, "cnbs-new", "2026-11-18T03:30:00+00:00", new_rows)
    one = monitor.update(store, base, from_folder(new))
    assert one["new_periods"] == ["2026-10-31"] and one["raw_changes"] == 3
    assert one["new_usable_observations"] > 0
    old_bytes = (store / "versions/cnbs-new.json").read_bytes()
    national = rows_of(store, "cnbs-new", code="0601")
    assert national["rows"][0]["observed"] == 3
    assert national["rows"][0]["status"] == "EVALUATED"
    assert national["rows"][1]["status"] == "PENDING_PUBLICATION"
    assert national["rows"][1]["observed"] is None
    assert not national["rows"][0]["eligible_under_simulated_lag"]
    assert national["rows"][0]["point"] != rows_of(store, "cnbs-new", code="0601", scenario="lag_aware")["rows"][0]["point"]
    paired = rows_of(store, "cnbs-new", code="0613", series="Combinado")["rows"][0]
    assert (paired["national"], paired["foreign"], paired["observed"]) == (1, -1, 0)
    assert paired["error_pct"] is None
    market = rows_of(store, "cnbs-new")["rows"][0]
    assert market["status"] == "NONCOMPARABLE_COHORT"
    assert market["observed"] == 4 and market["absolute_error"] is None

    summary = executive_summary({"month": ["2026-10"]}, ForecastMonitoring(tmp_path))
    executive = {row["codigo"]: row for row in summary["rows"]}
    assert summary["published"]
    assert executive["0601"]["nacional_observado"] == "3.00"
    assert executive["0601"]["nacional_diferencia_absoluta"] == "21974795.05"
    assert executive["0613"]["combinado_observado"] == "0.00"
    assert executive["0613"]["combinado_error_porcentual"] == ""
    assert executive["MERCADO"]["nacional_observado"] == "4.00"
    assert executive["MERCADO"]["nacional_diferencia_absoluta"] == ""
    assert executive["MERCADO"]["combinado_pronostico"] == "173778055.27"

    revised_rows = [(d, c, m, "18" if (d,c,m) == ("2026-09-30","0601","1") else a) for d,c,m,a in new_rows]
    revised, _ = write_capture(tmp_path, "cnbs-revised", "2026-11-18T04:30:00+00:00", revised_rows)
    two = monitor.update(store, downloader=from_folder(revised))
    assert two["new_periods"] == [] and two["historical_revisions"] > 0
    current = rows_of(store, "cnbs-revised", code="0601")
    assert current["rows"][0]["observed"] == 2
    assert current["rows"][0]["point"] == national["rows"][0]["point"]
    assert current["raw_revisions"][0]["balance_delta"] == "1"
    changed = {(r["date"], r["difference"]) for r in current["revisions"] if r["code"] == "0601"}
    assert changed == {("2026-09-30", 1), ("2026-10-31", -1)}
    assert (store / "versions/cnbs-new.json").read_bytes() == old_bytes
    assert rows_of(store, "cnbs-new", code="0601")["rows"][0]["observed"] == 3
    assert len(list((store / "snapshots").iterdir())) == 3


def test_invalid_raw_leaves_previous_state_intact(series, tmp_path):
    store, base, rows = series
    same, _ = write_capture(tmp_path, "cnbs-same", "2026-11-18T03:30:00+00:00", rows)
    monitor.update(store, base, from_folder(same))
    before = (store / "state.json").read_bytes()
    invalid, _ = write_capture(tmp_path, "cnbs-invalid", "2026-11-18T04:30:00+00:00", rows)
    (invalid / "siniestros.csv").write_text("corrupted")
    with pytest.raises(ValueError, match="bytes differ"):
        monitor.update(store, downloader=from_folder(invalid))
    assert (store / "state.json").read_bytes() == before


def test_outcome_arithmetic_intervals_negative_and_no_publication():
    frozen = dict(target="2026-10-31", code="0601", series="Nacional", point="-5", institution_name="A",
                  scenario="reporting_cutoff", model="sarima", execution_target_relation="RETROSPECTIVE_COMPLETED_AT_EXECUTION",
                  unit="HNL", lower_80="-8", upper_80="-6", lower_95="-10", upper_95="-3")
    observed = dict(value=Decimal("-5"), national=Decimal("-5"), foreign=None, quality_flags=[])
    row = monitor.outcome(frozen, observed, {"2026-10-31"}, "2026-12-01")
    assert row["absolute_error"] == 0 and row["error_pct"] == 0 and row["signed_error"] == 0
    assert row["inside_80"] is False and row["inside_95"] is True
    early = monitor.outcome(dict(frozen, point="-4", lower_80="", upper_80=""),
                            observed, {"2026-10-31"}, "2026-12-31")
    assert early["signed_error"] == 1 and early["error_pct"] == 20 and early["inside_80"] is None
    assert not early["eligible_under_simulated_lag"]
    assert monitor.outcome(frozen, None, set(), "2026-11-18")["status"] == "PENDING_PUBLICATION"
    assert monitor.outcome(frozen, None, {"2026-10-31"}, "2026-11-18")["status"] == "OBSERVATION_MISSING_OR_BLOCKED"
    assert monitor.outcome(dict(frozen, point=""), observed, {"2026-10-31"}, "2026-11-18")["status"] == "NO_FROZEN_FORECAST"


def test_api_is_read_only_local_and_controls_artifact_errors(series, tmp_path):
    store, base, rows = series
    snapshot, _ = write_capture(tmp_path, "cnbs-same", "2026-11-18T03:30:00+00:00", rows)
    service = ForecastMonitoring(tmp_path)
    token = "x" * 64
    servers = []
    path = "/api/forecast/v3/monitoring"
    for production in (False, True):
        config = settings({"DASHBOARD_ENV":"production","DASHBOARD_BACKEND_TOKEN":token} if production else {})
        server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(config=config, monitoring=service))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
    try:
        host = f"http://127.0.0.1:{servers[0].server_port}"
        deployed = f"http://127.0.0.1:{servers[1].server_port}"
        assert get(host, path)[1]["status"] == "NOT_INITIALIZED"
        monitor.update(store, base, from_folder(snapshot))
        status, result = get(host, path + "?code=0601&scenario=lag_aware")
        assert status == 200 and result["query"]["last_official"] == "2026-09-30"
        assert result["rows"][0]["observed"] is None
        assert get(host, path, method="POST")[0] == 405
        assert get(host, path + "?version=../../snapshot")[0] == 400
        assert get(deployed, path, token=token)[0] == 404
        assert get(deployed, "/api/forecast/v3/metadata", token=token)[1]["local_monitoring"] is False
        f = store / "versions/baseline-september-2026.json"
        f.write_bytes(f.read_bytes() + b" ")
        assert get(host, path)[0] == 503
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()


def test_currency_revision_does_not_change_independent_national_series(series, tmp_path):
    store, base, rows = series
    changed = [(d,c,m,"7" if (d,c,m) == ("2026-09-30","0613","2") else a) for d,c,m,a in rows]
    snapshot, _ = write_capture(tmp_path, "cnbs-extranjera", "2026-11-18T03:30:00+00:00", changed)
    monitor.update(store, base, from_folder(snapshot))
    for code in ("0613", "MERCADO"):
        assert not rows_of(store, "cnbs-extranjera", code=code)["revisions"]
        combined = rows_of(store, "cnbs-extranjera", code=code, series="Combinado")
        assert any(r["code"] == code and r["difference"] == 1 for r in combined["revisions"])
