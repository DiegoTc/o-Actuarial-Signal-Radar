"""Explicit local CNBS update and evaluation of the frozen V3 forecast."""
import argparse
import fcntl
import json
import math
import re
import shutil
import sys
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, localcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

from dashboard.forecast import ROOT, V3, VALUES, checked, intervals, release, sha
from ingestion.cnbs import KEY, write_json
from preprocessing.availability import availability_date
from preprocessing.semantics import exact_difference
from research.forecasting.monitoring.src.snapshots import compare_raw
from research.forecasting.v3.series import FX_FLAG, detail_rows, exact_sum, in_scope, institution_rows, market_rows, valid_period
from research.forecasting.v3.sources import SOURCE_URL, acquire, read_snapshot

DEFAULT_STORE = ROOT / ".local/forecast-v3-monitoring"
SNAPSHOT_FILES = ("siniestros.csv", "receipt.json", "dataset.metadata.json")
CLASSES = {"Nacional": "national", "Extranjera": "foreign"}
MIN_PERCENT_DENOMINATOR = Decimal("0.01")
HONDURAS = ZoneInfo("America/Tegucigalpa")


def official_periods(prepared):
    return {r["report_date"] for r in prepared if valid_period(r["report_date"])}


def read_folder(folder):
    rows, receipt = read_snapshot(*(folder / name for name in SNAPSHOT_FILES))
    if not official_periods(rows):
        raise ValueError("Snapshot contains no official month-end")
    return rows, dict(receipt, last_report_date=max(official_periods(rows)))


def retain(folder, destination, receipt):
    """Publish one immutable copy per raw hash and verify reuse."""
    if destination.exists():
        _, previous = read_folder(destination)
        if previous["sha256"] != receipt["sha256"]:
            raise ValueError("Existing content-addressed snapshot mismatch")
        return
    with TemporaryDirectory(dir=destination.parent) as temporary:
        staged = Path(temporary) / "snapshot"
        staged.mkdir()
        for name in SNAPSHOT_FILES:
            shutil.copyfile(folder / name, staged / name)
        _, replay = read_folder(staged)
        if replay["sha256"] != receipt["sha256"]:
            raise ValueError("Snapshot changed during retention")
        staged.rename(destination)


def codes(row, key):
    return row[key].split(";") if row[key] else []


def observation_panels(prepared, snapshot):
    policy = json.loads((ROOT / "config/cnbs_semantics.json").read_text())
    details = detail_rows(prepared, policy)
    institutions = institution_rows(details, snapshot["sha256"])
    if not institutions:
        raise ValueError("Official snapshot contains no scoped institution observations")
    market = market_rows(institutions, institutions[0]["report_date"], snapshot["last_report_date"], snapshot["sha256"])
    panel = {}
    for row in [*institutions, *market]:
        date_ = row["report_date"]
        code = row.get("institution_code", "MERCADO")
        components, coverage = {}, {}
        for kind, field in CLASSES.items():
            value = row[f"{field}_monthly"]
            if code == "MERCADO":
                reported = codes(row, f"{field}_reported_codes")
                contributing = codes(row, f"{field}_contributing_codes")
                missing = codes(row, f"{field}_missing_since_prior_month")
                blocked = codes(row, f"{field}_blocked_codes")
                coverage[kind] = dict(reported=reported, contributing=contributing, missing=missing, blocked=blocked)
                if not reported or missing or blocked or reported != contributing:
                    value = None
            components[kind] = value
        for series in VALUES:
            kinds = tuple(CLASSES) if series == "Combinado" else (series,)
            amounts = [components[kind] for kind in kinds]
            value = None if any(amount is None for amount in amounts) else exact_sum(amounts)
            excluded_prefix = "foreign:" if series == "Nacional" else "national:" if series == "Extranjera" else None
            flags = [flag for flag in row["quality_flags"].split(";") if flag
                     and (excluded_prefix is None or not flag.startswith(excluded_prefix))
                     and (series != "Nacional" or flag != FX_FLAG)]
            panel[date_, code, series] = dict(
                date=date_, code=code, series=series, name=row.get("institution_name", "Mercado reportado CNBS"),
                value=value, national=components["Nacional"], foreign=components["Extranjera"],
                quality_flags=flags,
                coverage={kind: coverage[kind] for kind in kinds if kind in coverage},
            )
    return panel


def semantic_changes(previous_dir, next_dir, previous_sha, next_sha, previous_rows, current_rows):
    if previous_sha == next_sha:
        return []
    changes, _ = compare_raw((next_dir / "siniestros.csv").read_bytes(), (previous_dir / "siniestros.csv").read_bytes())
    ambiguous = {tuple(item[k] for k in KEY) for item in changes if item["change_type"] == "AMBIGUOUS_KEY"}
    if ambiguous:
        def evidence(rows):
            groups = defaultdict(Counter)
            for row in rows:
                key = tuple(row[k] for k in KEY)
                if key in ambiguous:
                    groups[key][(row["saldo"], row["institution"], row["currency"])] += 1
            return groups

        old, new = evidence(previous_rows), evidence(current_rows)
        changes = [item for item in changes if item["change_type"] != "AMBIGUOUS_KEY"
                   or old[tuple(item[k] for k in KEY)] != new[tuple(item[k] for k in KEY)]]
    for item in changes:
        before, after = item["baseline_saldo"], item["current_saldo"]
        item["balance_delta"] = (
            str(exact_difference(Decimal(after), Decimal(before))) if before and after else None
        )
        item["in_forecast_scope"] = in_scope(item) and item["currency_code"] in ("1", "2")
    return changes


def monthly_changes(before, after, previous_last):
    changes = []
    for key in sorted(set(before) | set(after)):
        old, new = before.get(key), after.get(key)
        # Isolate revisions by classification. Combined retains both components
        # even when their revisions offset in the combined amount.
        if old is not None and new is not None:
            fields = ("value", "name", "quality_flags", "coverage")
            if key[2] == "Combinado":
                fields += ("national", "foreign")
            if all(old[field] == new[field] for field in fields):
                continue
        old_value = old["value"] if old else None
        new_value = new["value"] if new else None
        source = new or old
        changes.append(dict(date=key[0], code=key[1], series=key[2], name=source["name"],
                            classification="NEW_PERIOD" if key[0] > previous_last else "HISTORICAL_REVISION",
                            previous_value=old_value, current_value=new_value,
                            difference=exact_difference(new_value, old_value) if old_value is not None and new_value is not None else None,
                            previous_coverage=old["coverage"] if old else None, current_coverage=new["coverage"] if new else None,
                            previous_flags=old["quality_flags"] if old else None, current_flags=new["quality_flags"] if new else None,
                            amount_changed=old_value != new_value))
    return changes


def outcome(frozen, observation, official_dates, checked_on):
    month, code, series = (frozen[k] for k in ("target", "code", "series"))
    point = Decimal(frozen["point"]) if frozen["point"] else None
    observed = observation["value"] if observation else None
    bands = intervals(frozen)
    raw_bands = {level: tuple(Decimal(frozen[f"{side}_{level}"]) for side in ("lower", "upper")) if band else None
                 for level, band in bands.items()}
    official = month in official_dates
    actual_roster = None
    if code == "MERCADO" and observation:
        actual_roster = sorted(f"{kind}:{code}" for kind, group in observation["coverage"].items()
                               for code in group["contributing"])
    expected = sorted(codes(frozen, "roster")) if code == "MERCADO" else None
    if point is None:
        status = "NO_FROZEN_FORECAST"
    elif not official:
        status = "PENDING_PUBLICATION"
    elif observed is None:
        status = "OBSERVATION_MISSING_OR_BLOCKED"
    elif expected is not None and (not expected or actual_roster != expected):
        status = "NONCOMPARABLE_COHORT"
    else:
        status = "EVALUATED"
    error = exact_difference(point, observed) if status == "EVALUATED" else None
    with localcontext() as context:
        context.prec = 50
        percentage = abs(error) * 100 / abs(observed) if error is not None and abs(observed) >= MIN_PERCENT_DENOMINATOR else None
    available = availability_date(month)
    return dict(date=month, code=code, series=series, name=frozen["institution_name"], scenario=frozen["scenario"],
                model=frozen["model"] if point is not None else None, timing=frozen["execution_target_relation"],
                unit=frozen["unit"], point=point, observed=observed, published=official,
                national=observation["national"] if observation else None, foreign=observation["foreign"] if observation else None,
                status=status, signed_error=error, absolute_error=abs(error) if error is not None else None,
                error_pct=percentage, interval=bands, simulated_availability=available,
                eligible_under_simulated_lag=official and available <= checked_on,
                inside_80=raw_bands["80"][0] <= observed <= raw_bands["80"][1] if error is not None and raw_bands["80"] else None,
                inside_95=raw_bands["95"][0] <= observed <= raw_bands["95"][1] if error is not None and raw_bands["95"] else None,
                expected_roster=expected, actual_roster=actual_roster,
                quality_flags=observation["quality_flags"] if observation else [])


def safe_json(value):
    if isinstance(value, Decimal):
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("Nonfinite observation")
        return number
    if isinstance(value, (list, tuple)):
        return [safe_json(v) for v in value]
    if isinstance(value, dict):
        return {k: safe_json(v) for k, v in value.items()}
    return value


def build_version(panel, prepared, receipt, frozen, previous, deltas, raw_changes, baseline=False):
    official_dates = official_periods(prepared)
    checked_on = datetime.fromisoformat(receipt["download_timestamp"]).astimezone(HONDURAS).date().isoformat()
    evaluations = [outcome(r, panel.get((r["target"], r["code"], r["series"])), official_dates, checked_on) for r in frozen]
    return safe_json(dict(
        schema_version=1, snapshot=receipt, previous_snapshot=previous, baseline=baseline,
        official_dates=sorted(official_dates), rows=evaluations, observations=list(panel.values()),
        raw_changes=raw_changes, monthly_changes=deltas,
        counts=dict(Counter(r["status"] for r in evaluations)),
    ))


def publish(store, name, version):
    path = store / "versions" / f"{name}.json"
    if path.exists():
        if json.loads(path.read_bytes()) != version:
            raise ValueError("Evaluation version already exists with different data")
    else:
        write_json(path, version)
    return dict(id=name, sha256=sha(path.read_bytes()), snapshot_sha256=version["snapshot"]["sha256"],
                date=version["snapshot"]["download_timestamp"], last_official=version["snapshot"]["last_report_date"],
                counts=version["counts"], revisions=sum(x["classification"] == "HISTORICAL_REVISION" for x in version["monthly_changes"]))


def update(store=DEFAULT_STORE, baseline=None, downloader=acquire):
    manifest, artifacts = release(ROOT, V3)
    frozen = artifacts["direct_market_forecasts.csv"] + artifacts["forecasts_by_institution.csv"]
    store.mkdir(parents=True, exist_ok=True)
    for folder in ("snapshots", "checks", "versions"):
        (store / folder).mkdir(exist_ok=True)
    state_file = store / "state.json"
    with (store / "update.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if state_file.exists():
            state = json.loads(state_file.read_bytes())
            version = state["versions"][-1]
            checked(store / "versions" / f"{version['id']}.json", version["sha256"])
        else:
            if baseline is None:
                raise ValueError("First update requires --baseline pointing to the retained V3 September snapshot")
            prepared, retained = read_folder(baseline)
            pin = manifest["phase1_snapshot"]
            if (retained["sha256"], retained["metadata_sha256"], retained["download_timestamp"]) != (
                pin["sha256"], pin["metadata_sha256"], pin["download_timestamp"]
            ):
                raise ValueError("Baseline must match the frozen V3 source receipt")
            prior_dir = store / "snapshots" / retained["sha256"]
            retain(baseline, prior_dir, retained)
            panel = observation_panels(prepared, retained)
            initial = build_version(panel, prepared, retained, frozen, None, [], [], True)
            # A crash after publishing, before the pointer was written, leaves a
            # valid private file. Recover the identical baseline without replacing it.
            initial_path = store / "versions" / "baseline-september-2026.json"
            if initial_path.exists() and json.loads(initial_path.read_bytes()) != initial:
                raise ValueError("Baseline evaluation already exists with different content")
            initial_meta = (dict(id="baseline-september-2026", sha256=sha(initial_path.read_bytes()),
                                 snapshot_sha256=retained["sha256"], date=retained["download_timestamp"],
                                 last_official=retained["last_report_date"], counts=initial["counts"], revisions=0)
                            if initial_path.exists() else publish(store, "baseline-september-2026", initial))
            state = dict(schema_version=1, latest=None, versions=[initial_meta], latest_snapshot=retained["sha256"])
            write_json(state_file, state)
        prior_dir = store / "snapshots" / state["latest_snapshot"]
        prior_rows, prior = read_folder(prior_dir)
        if prior["sha256"] != state["latest_snapshot"]:
            raise ValueError("Previous snapshot failed content-address validation")
        with TemporaryDirectory(dir=store) as incoming:
            candidate = downloader(Path(incoming))
            prepared, receipt = read_folder(candidate)
            digest = receipt["sha256"]
            next_dir = store / "snapshots" / digest
            release_id = receipt["snapshot_id"]
            if not re.fullmatch(r"cnbs-[A-Za-z0-9-]+", release_id):
                raise ValueError("Invalid acquisition receipt ID")
            check_dir = store / "checks" / release_id
            repeated = json.loads((check_dir / "summary.json").read_bytes()) if check_dir.exists() else None
            if repeated is not None and state["latest"] == repeated:
                if repeated["snapshot_sha256"] != digest:
                    raise ValueError("Repeated receipt disagrees with recorded check")
                return repeated
            last_time = state["latest"]["date"] if state["latest"] else prior["download_timestamp"]
            if datetime.fromisoformat(receipt["download_timestamp"]) <= datetime.fromisoformat(last_time):
                raise ValueError("An older acquisition cannot replace the current snapshot")
            retain(candidate, next_dir, receipt)
            raw = semantic_changes(prior_dir, next_dir, prior["sha256"], digest, prior_rows, prepared)
            same_bytes = prior["sha256"] == digest
            deltas = []
            if raw:
                previous_panel = observation_panels(prior_rows, prior)
                current_panel = observation_panels(prepared, receipt)
                deltas = monthly_changes(previous_panel, current_panel, prior["last_report_date"])
            new_periods = sorted(official_periods(prepared) - official_periods(prior_rows))
            removed_periods = sorted(official_periods(prior_rows) - official_periods(prepared))
            changed = bool(deltas or new_periods or removed_periods or any(r["in_forecast_scope"] for r in raw))
            previous_version = state["versions"][-1]["id"]
            counts = {}
            if changed:
                current_panel = observation_panels(prepared, receipt) if not raw else current_panel
                evaluation = build_version(current_panel, prepared, receipt, frozen, prior["sha256"], deltas, raw)
                item = publish(store, release_id, evaluation)
                state["versions"].append(item)
                counts = item["counts"]
            latest = dict(
                date=receipt["download_timestamp"], snapshot_sha256=digest, previous_snapshot_sha256=prior["sha256"],
                check_id=release_id, source_url=SOURCE_URL, metadata_sha256=receipt["metadata_sha256"],
                last_official=receipt["last_report_date"], new_periods=new_periods, removed_periods=removed_periods,
                status=("IDENTICAL_BYTES" if same_bytes else "UPDATED_OBSERVATIONS" if changed else
                        "DIFFERENT_BYTES_WITHOUT_FORECAST_CHANGES"),
                raw_changes=len(raw), scoped_raw_changes=sum(r["in_forecast_scope"] for r in raw),
                monthly_changes=len(deltas), new_usable_observations=sum(
                    x["classification"] == "NEW_PERIOD" and x["current_value"] is not None for x in deltas),
                historical_revisions=sum(x["classification"] == "HISTORICAL_REVISION" for x in deltas),
                evaluation_counts=counts, previous_evaluation=previous_version, current_evaluation=state["versions"][-1]["id"],
            )
            if repeated is not None:
                if repeated != latest:
                    raise ValueError("Immutable check differs from recovered update")
            else:
                with TemporaryDirectory(dir=store / "checks") as temporary:
                    check = Path(temporary) / "check"
                    check.mkdir()
                    for name in SNAPSHOT_FILES[1:]:
                        shutil.copyfile(candidate / name, check / name)
                    write_json(check / "summary.json", latest)
                    write_json(check / "raw_changes.json", safe_json(raw))
                    check.rename(check_dir)
            state.update(latest=latest, latest_snapshot=digest)
            write_json(state_file, state)
            return latest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, help="Retained September snapshot directory, required on the first run")
    parser.add_argument("--store", type=Path, default=DEFAULT_STORE)
    args = parser.parse_args()
    try:
        result = update(args.store, args.baseline)
    except (OSError, ValueError, KeyError) as exc:
        print(f"No se pudo completar la consulta CNBS: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
