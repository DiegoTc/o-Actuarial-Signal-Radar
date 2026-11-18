"""Build an isolated, snapshot-pinned V3 dataset and September reconciliation."""
import argparse
import csv
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from ingestion.cnbs import checksum, write_json
from preprocessing.prepare import parse_saldo
from preprocessing.semantics import DERIVED_COLUMNS, compare_snapshots, exact_difference
from research.forecasting.v3.series import (
    CURRENCIES, OCTOBER, coverage_rows, detail_rows, exact_sum, in_scope,
    institution_rows, market_rows, quality_report,
)
from research.forecasting.v3.sources import ROOT, read_snapshot

V3 = Path(__file__).resolve().parent
POLICY = ROOT / "config/cnbs_semantics.json"
ORIGINAL_REGISTRY = ROOT / "research/forecasting/monitoring/snapshots/retained-2026-10-03.json"
SEPTEMBER_DATES = ("2026-08-31", "2026-09-30")
SEPTEMBER_REFERENCE_HASH = "aff0f5a280c116ce3562fe08037eaceceade3ef171fd15bd61087e24c07cc791"
EXCEL_CUMULATIVE = Decimal("1453922837.74")
MONEY_SCALE = Decimal("0.01")


def bundle(folder, snapshot_id=None):
    rows, info = read_snapshot(folder / "siniestros.csv", folder / "receipt.json", folder / "dataset.metadata.json")
    identifier = snapshot_id or info["snapshot_id"]
    return identifier, rows, {**info, "snapshot_id": identifier}


def money(value):
    return str(value.quantize(MONEY_SCALE)) if value is not None else None


def raw_amounts(rows, currency_code, date):
    records = [r for r in rows if r["currency_code"] == currency_code and r["report_date"] == date]
    usable = [r for r in records if r["saldo"]]
    return exact_sum(parse_saldo(r["saldo"]) for r in usable), sorted(r["institution_code"] for r in records)


def reconciliation(details):
    result = {}
    for code, (_, label) in CURRENCIES.items():
        august, august_codes = raw_amounts(details, code, SEPTEMBER_DATES[0])
        september, september_codes = raw_amounts(details, code, SEPTEMBER_DATES[1])
        september_rows = [r for r in details if r["currency_code"] == code and r["report_date"] == SEPTEMBER_DATES[1]]
        usable = [r for r in september_rows if r["saldo_monthly_derived"] is not None]
        result[label] = {
            "august_balance_raw_units": august, "september_balance_raw_units": september,
            "september_increment_raw_units": exact_sum(r["saldo_monthly_derived"] for r in usable),
            "august_reporter_codes": august_codes, "september_reporter_codes": september_codes,
            "september_contributing_codes": sorted(r["institution_code"] for r in usable),
        }
    combined = {}
    for field in ("august_balance_raw_units", "september_balance_raw_units", "september_increment_raw_units"):
        values = [r[field] for r in result.values()]
        combined[field] = exact_sum(values) if all(value is not None for value in values) else None
    september = combined["september_balance_raw_units"]
    result["arithmetic_sum_unverified_unit"] = combined
    result["excel_cumulative_as_supplied"] = EXCEL_CUMULATIVE
    result["excel_minus_cnbs_arithmetic_sum"] = exact_difference(EXCEL_CUMULATIVE, september) if september is not None else None
    return result


def write_csv(path, rows, fields=None):
    fields = fields or list(rows[0])
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def validate(institutions, market):
    keys = {(r["report_date"], r["institution_code"]) for r in institutions}
    if len(keys) != len(institutions) or len({r["report_date"] for r in market}) != len(market):
        raise ValueError("Duplicate output key")
    if any(r["combined_monthly_HNL"] is not None for rows in (institutions, market) for r in rows):
        raise ValueError("Unverified combined HNL")
    for row in market:
        for field, _ in CURRENCIES.values():
            eligible = {r["institution_code"]: r[f"{field}_monthly"] for r in institutions
                        if r["report_date"] == row["report_date"] and r[f"{field}_monthly"] is not None}
            if (row[f"{field}_monthly"] != exact_sum(eligible.values())
                    or row[f"{field}_contributing_codes"] != ";".join(sorted(eligible))):
                raise ValueError(f"Market-to-institutions reconciliation failed at {row['report_date']} / {field}")


def run(current, september_reference, baseline, output):
    if output.exists():
        raise FileExistsError(output)
    original = json.loads(ORIGINAL_REGISTRY.read_text())
    sources = [
        bundle(current), bundle(september_reference, "cnbs-2026-09-observed"),
        bundle(baseline, original["snapshot_id"]),
    ]
    if sources[1][2]["sha256"] != SEPTEMBER_REFERENCE_HASH or sources[2][2]["sha256"] != original["raw_sha256"]:
        raise ValueError("Historical snapshot digest did not match the registered reference")
    policy = json.loads(POLICY.read_text())
    details = [detail_rows(rows, policy) for _, rows, _ in sources]
    identifier, _, info = sources[0]
    valid_dates = [r["report_date"] for r in details[0] if r["report_date"]]
    institutions = institution_rows(details[0], identifier)
    market = market_rows(institutions, min(valid_dates), info["last_report_date"], identifier)
    validate(institutions, market)
    coverage = coverage_rows(institutions, market[-1]["report_date"])
    quality = quality_report(details[0], institutions, market, coverage)
    quality["october_2026_all_resource_rows"] = info["october_2026_rows"]
    quality["october_2026_automobile_rows_by_code"] = dict(Counter(r["currency_code"] for r in details[0] if r["report_date"] == OCTOBER))
    quality["market_partial_coverage_months"] = {
        field: sum(f"{field}:partial_reporter_coverage" in r["quality_flags"] for r in market)
        for field, _ in CURRENCIES.values()
    }
    quality["unrecognized_currency_rows"] = sum(r["saldo_derivation_status"] == "blocked_unexpected_currency_classification" for r in details[0])
    quality["same_key_comparison_against_october_3"] = compare_snapshots(
        [r for r in sources[0][1] if in_scope(r)], [r for r in sources[2][1] if in_scope(r)]
    )
    reconciliations = {source[0]: reconciliation(rows) for source, rows in zip(sources, details)}
    reference = reconciliations[sources[1][0]]
    amounts = [money(reference[label]["september_increment_raw_units"]) for label in ("Nacional", "Extranjera", "arithmetic_sum_unverified_unit")]
    if amounts != ["154462843.97", "14265140.62", "168727984.59"]:
        raise ValueError("September reference does not reproduce")
    if info["sha256"] == sources[1][2]["sha256"] and reconciliations[identifier] != reference:
        raise ValueError("Identical input vintages did not produce identical reconciliation")
    reconciliation_rows = [
        dict(row, source_snapshot=source[0]) for source, rows in zip(sources, details)
        for row in rows if row["report_date"] in SEPTEMBER_DATES
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary:
        staging = Path(temporary) / "dataset"
        staging.mkdir()
        write_csv(staging / "institution_monthly.csv", institutions)
        write_csv(staging / "market_monthly.csv", market)
        write_csv(staging / "institution_coverage.csv", coverage)
        write_csv(staging / "source_monthly_audit.csv", details[0], DERIVED_COLUMNS)
        write_csv(staging / "september_reconciliation.csv", reconciliation_rows, [*DERIVED_COLUMNS, "source_snapshot"])
        write_json(staging / "quality.json", quality)
        write_json(staging / "september_reconciliation.json", json.loads(json.dumps(reconciliations, default=str)))
        write_json(staging / "provenance.json", {
            "sources": [source[2] for source in sources],
            "national_policy_sha256": checksum(POLICY.read_bytes()),
            "original_v1_v2_snapshot_registry_sha256": checksum(ORIGINAL_REGISTRY.read_bytes()),
            "implementation_sha256": {path.name: checksum(path.read_bytes()) for path in sorted(V3.glob("*.py")) if not path.name.startswith("test_")},
            "output_sha256": {path.name: checksum(path.read_bytes()) for path in sorted(staging.iterdir())},
        })
        staging.rename(output)
    print(f"{len(institutions)} institution-months / {len(market)} market months, {market[0]['report_date']} to {market[-1]['report_date']}")
    print(json.dumps(quality["passes_history_screen"], ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", required=True, type=Path)
    parser.add_argument("--september-reference", required=True, type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    run(args.current, args.september_reference, args.baseline, args.output)
