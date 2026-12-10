"""Construct auditable observation series from the immutable V3 Phase 1 outputs."""
import csv
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from ingestion.cnbs import checksum
from preprocessing.availability import availability_date
from research.forecasting.audit import ROOT, add_months
from research.forecasting.v3.series import exact_sum, month_ends

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
PROTOCOL = json.loads((HERE / "protocol.json").read_text())
CUTOFF = PROTOCOL["observation_cutoff"]
SCENARIOS = ("reporting_cutoff", "lag_aware")
KINDS = ("Nacional", "Extranjera", "Combinado")
UNITS = dict(zip(KINDS, ("HNL", PROTOCOL["foreign_unit"], PROTOCOL["combined_unit"])))
MARKET = "MERCADO"
START = "2018-01-31"


def split_codes(row, field):
    return frozenset(filter(None, row[field].split(";")))


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def verify_inputs(evidence_root):
    evidence = json.loads((HERE.parent / "evidence.json").read_text())
    provenance = json.loads((DATA / "provenance.json").read_text())
    files = {DATA / file: digest for file, digest in provenance["output_sha256"].items()}
    files.update({HERE.parent / file: digest for file, digest in provenance["implementation_sha256"].items()})
    for group in evidence["retained_source_files"].values():
        files.update({evidence_root / file: digest for file, digest in group.items()})
    for file, digest in files.items():
        if checksum(file.read_bytes()) != digest:
            raise ValueError(f"Source integrity failure: {file}")
    snapshot = provenance["sources"][0]
    if snapshot["last_report_date"] != CUTOFF or snapshot["october_2026_rows"]:
        raise ValueError("Experiment requires the frozen September 2026 cutoff")
    return snapshot


def amount(value):
    return Decimal(value) if value else None


def paired(a, b):
    return exact_sum([a, b]) if a is not None and b is not None else None


def records():
    rows = read_csv(DATA / "institution_monthly.csv")
    markets = read_csv(DATA / "market_monthly.csv")
    if any(row["combined_monthly_HNL"] for row in rows + markets):
        raise ValueError("Phase 1 combined HNL must remain blank")
    result = {kind: defaultdict(dict) for kind in KINDS}
    names = defaultdict(dict)
    published = []
    for row in rows:
        code, month = row["institution_code"], row["report_date"]
        names[code][month] = row["institution_name"]
        values = [amount(row[field]) for field in ("national_monthly", "foreign_monthly")]
        for kind, value in zip(KINDS, [*values, paired(*values)]):
            result[kind][code][month] = value
        published.append(dict(level="institution", report_date=month, institution_code=code,
                              institution_name=row["institution_name"], national_monthly=values[0],
                              foreign_monthly=values[1], paired_provisional=paired(*values),
                              combined_status=("PROVISIONAL_HNL_EQUIVALENT" if paired(*values) is not None
                                               else "COMPONENT_MISSING_OR_BLOCKED"), quality_flags=row["quality_flags"],
                              source_snapshot=row["source_snapshot"]))
    rosters = {kind: {} for kind in KINDS}
    details = {}
    for row in markets:
        month = row["report_date"]
        summary = {}
        for field, kind in [("national", "Nacional"), ("foreign", "Extranjera")]:
            reported = split_codes(row, f"{field}_reported_codes")
            contributing = split_codes(row, f"{field}_contributing_codes")
            missing = split_codes(row, f"{field}_missing_since_prior_month")
            # A recorded departure is still ambiguous at the first missing period.
            # The missing month remains unusable. Later rosters describe observed reporting.
            complete = bool(reported) and reported == contributing and not missing
            value = amount(row[f"{field}_monthly"]) if complete else None
            result[kind][MARKET][month] = value
            rosters[kind][month] = reported
            summary[kind] = (value, reported, contributing, missing)
        n, nr, nc, nm = summary["Nacional"]
        f, fr, fc, fm = summary["Extranjera"]
        provisional = paired(n, f)
        result["Combinado"][MARKET][month] = provisional
        # The combined parent has class-specific leaves. An institution paired
        # series requires both classes and cannot represent a single-class leaf.
        rosters["Combinado"][month] = nr | fr
        details[month] = summary
        published.append(dict(level="reported_market", report_date=month, institution_code=MARKET,
                              institution_name="Mercado reportado CNBS", national_monthly=n,
                              foreign_monthly=f, paired_provisional=provisional,
                              combined_status=("PROVISIONAL_REPORTED_CLASSES_ONLY" if provisional is not None
                                               else "COMPONENT_MISSING_OR_BLOCKED"), quality_flags=row["quality_flags"],
                              source_snapshot=row["source_snapshot"],
                              national_reporters=";".join(sorted(nr)), foreign_reporters=";".join(sorted(fr)),
                              national_contributors=";".join(sorted(nc)), foreign_contributors=";".join(sorted(fc)),
                              national_missing_since_prior=";".join(sorted(nm)), foreign_missing_since_prior=";".join(sorted(fm))))
    return result, dict(names), rosters, details, published


def eligible_end(origin, scenario):
    if scenario == "reporting_cutoff":
        return origin
    if scenario != "lag_aware":
        raise ValueError("Unknown scenario")
    end = origin
    while availability_date(end) > origin:
        end = add_months(end, -1)
    return end


def prefix(values, end, *, allow_gaps):
    """Return a prefix ending at the eligible boundary, with no gap filling."""
    if values.get(end) is None:
        return []
    first = min(values)
    rows = [(month, values.get(month)) for month in month_ends(first, end)]
    if not allow_gaps:
        last_missing = max((i for i, (_, value) in enumerate(rows) if value is None), default=-1)
        rows = rows[last_missing + 1:]
    return rows


def phase(target):
    return next((name for name, (first, last) in PROTOCOL["phases_by_target"].items()
                 if first <= target <= last), None)
