"""Run the pinned V3 models experiment without accessing CNBS or changing Phase 1."""
import argparse
import csv
import json
import math
import platform
from collections import Counter
from datetime import datetime
from importlib.metadata import version
from pathlib import Path
from statistics import fmean, stdev
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

from ingestion.cnbs import checksum
from research.forecasting.audit import add_months
from research.forecasting.monitoring.src.evaluation import frozen_references, verify_evaluation
from research.forecasting.v3.models.evaluation import (
    DEVELOPMENT_RELEASE, accuracy, comparable_models, empirical, index, metric_table, selections,
)
from research.forecasting.v3.models.fit import HORIZON, SPEC, fit_all
from research.forecasting.v3.models.hierarchy import hierarchy, hierarchy_matched, hierarchy_summary, leaves, roster_text
from research.forecasting.v3.models.inputs import (
    CUTOFF, HERE, KINDS, MARKET, PROTOCOL, ROOT, SCENARIOS, UNITS, availability_date, eligible_end, records, verify_inputs,
)

MONITOR = ROOT / "research/forecasting/monitoring/results/2026-10-18-retained-oct03-r2"
TZ = ZoneInfo("America/Tegucigalpa")


def write_csv(path, rows):
    rows = list(rows)
    if not rows:
        raise ValueError(f"No rows to write: {path.name}")
    columns = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def identity_names(names, code, end):
    if code == MARKET:
        return "Mercado reportado CNBS"
    options = [month for month, value in names[code].items() if value and month <= end]
    return names[code][max(options)] if options else ""


def enrich(row, names, snapshot, execution):
    end = row["latest_allowed_observation"]
    lag = row["scenario"] == "lag_aware"
    actual, point = row.get("actual"), row["point"]
    target, origin = row["target"], row["origin"]
    completed = execution.date().isoformat()
    target_start = target[:7] + "-01"
    real_timing = ("BACKTEST" if row["phase"] != "future" else
                   "RETROSPECTIVE_COMPLETED_AT_EXECUTION" if target < completed else
                   "TARGET_MONTH_IN_PROGRESS_AT_EXECUTION" if target_start <= completed else
                   "FUTURE_TARGET_AT_EXECUTION")
    return dict(row, institution_name=identity_names(names, row["code"], end),
                unit=UNITS[row["series"]], snapshot_id=snapshot["snapshot_id"],
                snapshot_obtained_utc=snapshot["download_timestamp"],
                observation_origin=origin, actual_execution_local=execution.isoformat(),
                target_simulated_availability=availability_date(target),
                simulated_decision_date=origin if lag else None,
                information_assumption=("SIMULATED_PUBLICATION_LAG_AS_OF_DECISION" if lag else
                                        "REPORTING_CUTOFF_ASSUMES_CURRENT_MONTH_KNOWN"),
                execution_target_relation=real_timing,
                signed_error=point - actual if actual is not None else None,
                absolute_error=abs(point - actual) if actual is not None else None)


def profile(panel, names):
    rows = []
    for kind, series in panel.items():
        for code, values in sorted(series.items()):
            valid = [float(v) for v in values.values() if v is not None]
            abs_mean = fmean(abs(x) for x in valid) if valid else 0
            dev = stdev(valid) if len(valid) >= 2 else None
            rows.append(dict(
                series=kind, code=code, institution_name=identity_names(names, code, CUTOFF), unit=UNITS[kind],
                first_date=min(values), last_date=max(values), observed_n=len(valid),
                unavailable_n=len(values) - len(valid), negative_n=sum(x < 0 for x in valid),
                minimum=min(valid, default=None), maximum=max(valid, default=None),
                mean=fmean(valid) if valid else None, standard_deviation=dev,
                sd_over_mean_absolute_value=dev / abs_mean if dev is not None and abs_mean >= .01 else None,
                names=" | ".join(sorted(set(names[code].values()) - {""})) if code != MARKET else "",
            ))
    return rows


def final_direct(rows, selection, selection_report, failures, names, details, snapshot, execution):
    lookup = {(r["series"], r["code"], r["scenario"], r["target"], r["model"]): r for r in rows
              if r["phase"] == "future"}
    statuses = {(r["series"], r["code"], r["scenario"]): r["selection_status"]
                for r in selection_report}
    missing = index((r for r in failures if r["origin"] == CUTOFF), ("series", "code", "scenario", "model"))
    output = []
    for key, model in selection.items():
        kind, code, scenario = key
        end = eligible_end(CUTOFF, scenario)
        expected = roster_text(leaves(kind, details, end)) if code == MARKET else ""
        scope = ("PROVISIONAL_REPORTED_CLASSES_ONLY" if kind == "Combinado" and code == MARKET else
                 "CNBS_REPORTING_ROSTER" if code == MARKET else
                 "PROVISIONAL_BOTH_CLASSES_REQUIRED" if kind == "Combinado" else "INSTITUTION")
        for h in range(1, HORIZON + 1):
            target = add_months(CUTOFF, h)
            found = lookup.get((*key, target, model))
            if found:
                row = dict(found, forecast_status="AVAILABLE")
                row["latest_eligible_history"] = found["training_n"]
            else:
                current = [r for r in missing.get((*key, model), [])
                           if r["status"] != "TARGET_MODEL_INPUT_UNAVAILABLE" or r["detail"] == target]
                reason = current[0] if current else {}
                row = dict(series=kind, code=code, scenario=scenario, origin=CUTOFF, target=target,
                           horizon=h, model=model, point=None, actual=None, phase="future",
                           latest_allowed_observation=end, training_start=reason.get("training_start"),
                           training_n=reason.get("training_n"), training_gap_months=reason.get("training_gap_months"),
                           latest_training_simulated_availability=reason.get("latest_training_simulated_availability"),
                           forecast_status=reason.get("status", "NO_SELECTED_FORECAST"), failure_detail=reason.get("detail", ""),
                           interval_status="NO_POINT_FORECAST", lower_80=None, upper_80=None, lower_95=None, upper_95=None)
            row.update(forecast_scope=scope, roster=expected, selection_status=statuses[key],
                       research_status="EXPLORATORY_RETAINED_VINTAGE")
            output.append(enrich(row, names, snapshot, execution))
    return output


def hierarchy_choice(summary):
    output = []
    for kind in KINDS:
        for scenario in SCENARIOS:
            selection = [r for r in summary if r["series"] == kind and r["scenario"] == scenario
                         and r["code"] == MARKET and r["phase"] == "confirmation"
                         and r["unique_targets"] >= 3 and r["origins"] >= 5]
            if len(selection) == 3:
                best = min(r["mae"] for r in selection)
                order = ["top_down", "bottom_up", "reconciled"]
                chosen = next(m for m in order if any(r["method"] == m and r["mae"] <= best * 1.01 for r in selection))
                status = "EXPLORATORY_MATCHED_CONFIRMATION_SELECTION"
            else:
                chosen, status = "direct", "DIRECT_REFERENCE_NO_MATCHED_HIERARCHY_SELECTION"
            output.append(dict(series=kind, scenario=scenario, recommended_method=chosen, status=status,
                               confirmation_matched_targets=selection[0]["unique_targets"] if selection else 0))
    return output


def final_market(direct, hierarchical, recommendations):
    result = []
    matches = {(r["series"], r["scenario"], r["target"], r["model"]): r
               for r in hierarchical if r["phase"] == "future" and r["code"] == MARKET}
    methods = {(r["series"], r["scenario"]): r for r in recommendations}
    for candidate in (r for r in direct if r["code"] == MARKET):
        recipe = methods[candidate["series"], candidate["scenario"]]
        method = recipe["recommended_method"]
        if method == "direct":
            result.append(dict(candidate, market_method=method, market_method_status=recipe["status"]))
            continue
        point = matches.get((candidate["series"], candidate["scenario"], candidate["target"], method))
        if point is None:
            result.append(dict(candidate, model=None, point=None, lower_80=None, upper_80=None, lower_95=None, upper_95=None,
                               market_method=method, market_method_status=recipe["status"],
                               forecast_status="SELECTED_HIERARCHY_METHOD_UNAVAILABLE",
                               interval_status="NO_POINT_FORECAST", calibration_n=0))
        else:
            result.append(dict(point, market_method=method, market_method_status=recipe["status"],
                               forecast_scope=point["scope_status"], forecast_status="AVAILABLE",
                               underlying_direct_model=candidate["model"]))
    return result


def load_fit_cache(path, snapshot):
    cache = json.loads(path.read_text())
    if cache["source_sha256"] != snapshot["sha256"] or any(
        checksum((HERE / path).read_bytes()) != digest for path, digest in cache["inputs"].items()
    ) or set(cache["inputs"]) != {"fit.py", "inputs.py", "protocol.json"}:
        raise ValueError("Fit cache is stale")
    return cache["series"]


def execute(output, evidence_root, workers, cache=None):
    if output.exists():
        raise FileExistsError(output)
    snapshot = verify_inputs(evidence_root)
    verify_evaluation(MONITOR)
    frozen = frozen_references()
    panel, names, _, details, observations = records()
    batches = load_fit_cache(cache, snapshot) if cache is not None else fit_all(panel, workers)
    predictions, failures, warnings = ([r for batch in batches for r in batch[i]] for i in range(3))
    keys = [(kind, code, scenario) for kind in KINDS for code in sorted(panel[kind]) for scenario in SCENARIOS]
    choice, choice_rows = selections(predictions, keys)
    # Post-development periods only issue selections after the latest
    # development outcome can be known under the lagged policy.
    fit_rows = [r for r in predictions if r["phase"] == "development" or r["origin"] >= DEVELOPMENT_RELEASE]
    empirical(fit_rows)
    historical = [r for r in fit_rows if r["phase"] != "future"]
    hierarchical, attempts, sensitivity = hierarchy(fit_rows, choice, panel, details)
    empirical(hierarchical, ("series", "code", "scenario", "model", "horizon", "roster"))
    matched_methods = hierarchy_summary(hierarchical)
    methods = hierarchy_choice(matched_methods)
    execution = datetime.now(TZ)
    direct = final_direct(fit_rows, choice, choice_rows, failures, names, details, snapshot, execution)
    hierarchy_rows = [enrich(r, names, snapshot, execution) for r in hierarchical]
    market = final_market(direct, hierarchy_rows, methods)
    heldout = [r for r in historical if r["model"] == choice[(r["series"], r["code"], r["scenario"])]
               and r["phase"] in {"confirmation", "evaluation"}]
    profiles = profile(panel, names)
    interval_fields = ("series", "code", "scenario", "phase", "model", "horizon")
    interval_metrics = [
        dict(method_family=method, **row)
        for method, entries in (("independent", historical), ("hierarchical", hierarchical))
        for row in metric_table((r for r in entries if r["phase"] in {"confirmation", "evaluation"}), interval_fields)
    ]
    comparisons = comparable_models(historical)
    tables = {
        "experimental_observations.csv": observations,
        "coverage_and_volatility.csv": profiles,
        "model_selection.csv": choice_rows,
        "institution_model_comparison.csv": [r for r in comparisons if r["code"] != MARKET],
        "market_model_comparison.csv": [r for r in comparisons if r["code"] == MARKET],
        "backtest_predictions.csv": [enrich(r, names, snapshot, execution) for r in historical],
        "metrics_by_horizon.csv": metric_table(historical, ("series", "code", "scenario", "phase", "model", "horizon")),
        "interval_coverage.csv": interval_metrics,
        "metrics_selected_models.csv": metric_table(heldout, ("series", "code", "scenario", "phase", "model")),
        "forecasts_by_institution.csv": [r for r in direct if r["code"] != MARKET],
        "direct_market_forecasts.csv": [r for r in direct if r["code"] == MARKET],
        "market_forecasts.csv": market,
        "hierarchy_predictions.csv": hierarchy_rows,
        "hierarchy_comparison_matched.csv": matched_methods,
        "hierarchy_metrics_by_horizon_matched.csv": hierarchy_matched(hierarchical),
        "hierarchy_coverage_and_exclusions.csv": attempts,
        "hierarchy_selection.csv": methods,
        "hierarchy_sensitivity.csv": sensitivity,
        "fit_failures_and_exclusions.csv": failures,
        "fit_warnings.csv": warnings,
    }
    from research.forecasting.v3.models.report import render, plots
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        folder = Path(temp) / "run"
        folder.mkdir()
        for filename, entries in tables.items():
            write_csv(folder / filename, entries)
        render(folder, tables, snapshot, execution)
        plots(folder, tables)
        if frozen_references() != frozen:
            raise ValueError("Frozen V1/V2 references changed during experiment")
        verify_evaluation(MONITOR)
        path_hash = lambda path: checksum(path.read_bytes())
        manifest = dict(
            experiment=PROTOCOL["id"], base_commit=PROTOCOL["base_commit"], execution_local=execution.isoformat(),
            cutoff=CUTOFF, network_used=False, phase1_snapshot=snapshot,
            protocol=PROTOCOL, four_model_specs={key: SPEC[key]
                                                 for key in ("models", "holt_winters", "sarima")},
            version_info=dict(python=platform.python_version(), platform=platform.platform(),
                              **{p: version(p) for p in ["numpy", "scipy", "pandas", "statsmodels", "matplotlib"]}),
            execution_backend="VERIFIED_LOCAL_FIT_CACHE" if cache else "LOCAL_FIT",
            fitted_from_cache_sha256=path_hash(cache) if cache else None,
            phase1_provenance_sha256=path_hash(HERE.parent / "data/provenance.json"),
            immutable_v1_v2_sha256=frozen,
            approach_references={
                "hierarchical_forecasting": "https://otexts.robjhyndman.com/fpp3/reconciliation.html",
                "covariance_based_reconciliation_reference": "https://robjhyndman.com/papers/MinT.pdf",
            },
            model_source_sha256={str(f.relative_to(ROOT)): path_hash(f) for f in sorted(HERE.iterdir())
                                 if f.is_file() and f.suffix in {".py", ".json"}},
            output_sha256={str(f.relative_to(folder)): path_hash(f) for f in sorted(folder.rglob("*")) if f.is_file()},
            row_counts={name: len(rows) for name, rows in tables.items()},
            fit_attempt_exclusions=Counter(r["status"] for r in failures),
        )
        (folder / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        folder.rename(output)
    print(json.dumps(dict(result=str(output), rows={name: len(rows) for name, rows in tables.items()}), indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--fit-cache", type=Path, help="Reuse verified local fits of the same script, protocol and input receipt.")
    args = parser.parse_args()
    execute(args.output, args.evidence_root, args.workers, args.fit_cache)


if __name__ == "__main__":
    main()
