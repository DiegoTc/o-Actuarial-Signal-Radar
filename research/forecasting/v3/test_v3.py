import csv
import json
from decimal import Decimal
from pathlib import Path

import pytest

from ingestion.cnbs import METADATA_URL, checksum
from preprocessing.prepare import prepare_rows
from research.forecasting.v3 import sources
from research.forecasting.v3.build import POLICY, reconciliation, validate
from research.forecasting.v3.series import coverage_rows, detail_rows, institution_rows, market_rows

POLICY_DATA = json.loads(POLICY.read_text())
DATA = Path(__file__).parent / "data"


def record(date, code="0601", currency="2", saldo="100", name="A", line="Vehículos Automotores"):
    return {
        "Fecha Reporte": date, "CodInstitucion": code, "Institucion": name,
        "RamoPadre": "Seguros Generales", "Ramo": line,
        "CodMoneda": currency, "Moneda": {"1": "Nacional", "2": "Extranjera"}[currency], "Saldo": saldo,
    }


def details(records):
    return detail_rows(prepare_rows(records, "siniestros"), POLICY_DATA)


def test_exact_deltas_by_currency_and_same_code_name_changes():
    records = [
        record("2025-12-31", saldo="999.99"),
        record("2026-01-31", saldo="11.00"), record("2026-01-31", currency="1", saldo="200.01"),
        record("2026-02-28", saldo="9.55", name="A Nueva"),
        record("2026-02-28", currency="1", saldo="233.15", name="A Nueva"),
        record("2026-02-28", code="0602", saldo="999"), record("2026-02-28", line="Incendio"),
    ]
    rows = institution_rows(details(records), "fixture")
    january, february, second = [next(r for r in rows if r["report_date"] == month and r["institution_code"] == code)
                                 for month, code in [("2026-01-31", "0601"), ("2026-02-28", "0601"), ("2026-02-28", "0602")]]
    assert january["foreign_monthly"] == Decimal("11.00")
    assert february["national_monthly"] == Decimal("33.14")
    assert february["foreign_monthly"] == Decimal("-1.45")
    assert february["combined_monthly_HNL"] is None
    assert february["institution_name"] == "A Nueva"
    assert "institution_label_change_same_code" in february["quality_flags"]
    assert "negative_increment_review" in february["quality_flags"]
    assert second["foreign_monthly"] is None
    assert second["foreign_status"] == "blocked_missing_prior_month"


def test_missing_month_duplicate_and_invalid_predecessor_remain_visible():
    records = [
        record("2026-01-31"), record("2026-03-31"), record("2026-03-31", saldo="105"),
        record("2026-04-30"), record("2026-05-31", saldo="invalid"), record("2026-06-30"),
    ]
    rows = institution_rows(details(records), "fixture")
    assert [row["foreign_status"] for row in rows] == [
        "derived_january", "missing_report", "blocked_duplicate_key", "blocked_ambiguous_prior_month",
        "blocked_invalid_reported_saldo", "blocked_invalid_prior_saldo_or_currency_label",
    ]
    assert all(row["foreign_monthly"] is None for row in rows[1:])
    coverage = next(row for row in coverage_rows(rows, "2026-06-30") if row["currency"] == "Extranjera")
    assert coverage["internal_missing_dates"] == "2026-02-28"
    assert coverage["usable_months"] == 1
    assert coverage["blocked_months"] == 4


def test_october_derives_only_from_same_key_and_market_sums_eligible_values():
    records = [
        record("2026-09-30", currency="1", saldo="100"), record("2026-10-31", currency="1", saldo="112.35"),
        record("2026-09-30", code="0602", currency="1", saldo="300"),
        record("2026-10-31", code="0602", currency="1", saldo="297"),
        record("2026-10-31", code="0603", currency="1", saldo="350"),
        record("2026-09-30", saldo="25"), record("2026-10-31", saldo="29.10"),
    ]
    rows = institution_rows(details(records), "fixture")
    market = market_rows(rows, "2026-09-30", "2026-10-31", "fixture")
    assert market[1]["national_monthly"] == Decimal("9.35")
    assert market[1]["foreign_monthly"] == Decimal("4.10")
    assert market[1]["national_contributing_codes"] == "0601;0602"
    assert market[1]["national_blocked_codes"] == "0603"
    assert market[0]["national_monthly"] is None
    assert market[1]["combined_monthly_HNL"] is None
    validate(rows, market)
    with pytest.raises(ValueError, match="Duplicate output key"):
        validate(rows + [rows[0]], market)
    with pytest.raises(ValueError, match="Unverified combined"):
        validate(rows, [dict(market[0], combined_monthly_HNL=Decimal("13.45"))])


def test_acquisition_uses_only_claims_and_detects_raw_and_metadata_tampering(monkeypatch, tmp_path):
    data = b"Fecha Reporte,CodInstitucion,Institucion,RamoPadre,Ramo,CodMoneda,Moneda,Saldo\n2018-01-31,0601,A,B,C,2,Extranjera,100.01\n"
    meta = json.dumps({"success": True, "result": {"resources": [{"id": sources.RESOURCE_ID, "datastore_active": True}]}}).encode()
    requests = []

    def fetch(url):
        requests.append(url)
        return {METADATA_URL: meta, sources.SOURCE_URL: data}[url], {"http_status": 200, "final_url": url}

    monkeypatch.setattr(sources, "fetch", fetch)
    folder = sources.acquire(tmp_path)
    assert requests == [METADATA_URL, sources.SOURCE_URL]
    raw, receipt, package = (folder / name for name in ("siniestros.csv", "receipt.json", "dataset.metadata.json"))
    _, info = sources.read_snapshot(raw, receipt, package)
    assert info["sha256"] == checksum(data)
    package.write_bytes(meta + b" ")
    with pytest.raises(ValueError, match="metadata differs"):
        sources.read_snapshot(raw, receipt, package)
    package.write_bytes(meta)
    raw.write_bytes(data.replace(b"100.01", b"100.02"))
    with pytest.raises(ValueError, match="bytes differ"):
        sources.read_snapshot(raw, receipt, package)


def test_published_datasets_reconcile_every_month_and_september_reference():
    def read_csv(filename):
        with (DATA / filename).open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            for field in ("national_monthly", "foreign_monthly", "combined_monthly_HNL"):
                row[field] = Decimal(row[field]) if row[field] else None
        return rows

    institutions, market = read_csv("institution_monthly.csv"), read_csv("market_monthly.csv")
    validate(institutions, market)
    provenance = json.loads((DATA / "provenance.json").read_text())
    for filename, digest in provenance["output_sha256"].items():
        assert checksum((DATA / filename).read_bytes()) == digest
    published = json.loads((DATA / "september_reconciliation.json").read_text())
    original = published["retained-2026-10-03"]
    assert original["Nacional"]["september_increment_raw_units"] is None
    reference = published["cnbs-2026-09-observed"]
    fields = ("september_increment_raw_units", "september_balance_raw_units")
    assert [Decimal(reference["arithmetic_sum_unverified_unit"][field]).quantize(Decimal("0.01")) for field in fields] == [
        Decimal("168727984.59"), Decimal("1452880999.74"),
    ]
    assert Decimal(reference["excel_minus_cnbs_arithmetic_sum"]).quantize(Decimal("0.01")) == Decimal("1041838.00")
    assert not json.loads((DATA / "quality.json").read_text())["duplicate_source_keys"]


def test_arithmetic_check_is_absent_if_either_classification_is_missing():
    rows = details([record("2026-08-31", currency="1"), record("2026-09-30", currency="1", saldo="104.20")])
    result = reconciliation(rows)
    assert result["Nacional"]["september_increment_raw_units"] == Decimal("4.20")
    assert result["arithmetic_sum_unverified_unit"]["september_increment_raw_units"] is None
