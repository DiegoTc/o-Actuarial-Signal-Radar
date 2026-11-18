"""Serve the local interval-calibration release without running the research."""
import json
import math
from functools import lru_cache
from pathlib import Path

from dashboard.forecast import (ROOT, MARKET, SCENARIOS, VALUES, V3, Forecast,
                                ForecastArtifactError, ForecastInstitutionNotFound,
                                ForecastQueryError, checked, csv_rows, options, release, signature)

ROUTE = "/api/forecast/v3/uncertainty"
FOLDER = "research/forecasting/v3/uncertainty/results/september-2026-intervals-v1"
MANIFEST_SHA = "4c9800429a4d331e2e6918f182da0416b8ea5817d60ba5c3b2e47c2fda6fe074"
TABLES = ("metrics.csv", "matched_metrics.csv", "confirmation_gate.csv", "interval_predictions.csv")
METHODS = ("empirical", "conformal", "block_bootstrap", "adaptive")
COUNTS = ("n_eligible", "n_intervals", "target_months", "origins", "unique_calibration_errors",
          "unique_calibration_months", "min_calibration_n", "max_calibration_n", "lower_violations", "upper_violations")
MEASURES = ("coverage", "coverage_error_pp", "mean_width", "median_width", "score", "pct_no_interval",
            "lower_violation_rate", "upper_violation_rate")


def num(value, cast=float):
    if not value:
        return None
    result = cast(value)
    if not math.isfinite(result):
        raise ForecastArtifactError("Invalid interval statistic")
    return result


def summary(row):
    return {"method": row["method"], "level": int(row["level"]),
            "sample": row.get("footprint") or row["comparison"],
            **{k: num(row[k], int) for k in COUNTS},
            **{k: num(row[k]) for k in MEASURES}}


@lru_cache(maxsize=2)
def load(directory, _signature):
    manifest = json.loads(checked(directory / "manifest.json", MANIFEST_SHA))
    tables = {}
    for name in TABLES:
        records = csv_rows(checked(directory / name, manifest["artifact_sha256"][name]))
        if len(records) != manifest["row_counts"][name]:
            raise ForecastArtifactError("Calibration CSV count mismatch")
        tables[name] = records
    return manifest, tables


class ForecastUncertainty:
    def __init__(self, root=ROOT):
        self.root = Path(root)

    def get(self, query):
        q = options(query, ("series", "scenario", "code", "horizon", "preview_horizon", "method"))
        series = q.get("series", "Nacional")
        scenario = q.get("scenario", SCENARIOS[0])
        code = q.get("code", MARKET)
        horizon = q.get("horizon", "0")
        preview_horizon = q.get("preview_horizon", "1")
        method = q.get("method", METHODS[0])
        if (series not in VALUES or scenario not in SCENARIOS or method not in METHODS
                or horizon not in "0 1 2 3 4 5 6 7".split() or preview_horizon not in "1 2 3 4 5 6 7".split()):
            raise ForecastQueryError("Unsupported uncertainty filters")
        if code != MARKET:
            _, frozen = release(self.root, V3)
            if not any(r["code"] == code for r in Forecast.catalog(frozen)):
                raise ForecastInstitutionNotFound(code)
        directory = self.root / FOLDER
        manifest, tables = load(directory, signature(directory / name for name in ("manifest.json", *TABLES)))

        def select(name, **extra):
            filters = dict(series=series, scenario=scenario, code=code, **extra)
            return [r for r in tables[name] if all(r[k] == v for k, v in filters.items())]

        overview = select("metrics.csv", horizon=horizon, phase="evaluation")
        matched = select("matched_metrics.csv", horizon=horizon, phase="evaluation")
        gates = select("confirmation_gate.csv")
        preview = {}
        for row in select("interval_predictions.csv", horizon=preview_horizon, phase="evaluation", method=method):
            comparable = row["comparable"] == "True"
            date = row["target"]
            data = preview.setdefault(date, dict(date=date, observed=num(row["actual"]) if comparable else None,
                                                 point=num(row["point"]) if comparable else None, band80=None, band95=None))
            if comparable and row["lower"]:
                data[f"band{row['level']}"] = [num(row["lower"]), num(row["upper"])]
        return dict(schema_version=1, protocol=manifest["protocol"], observation_cutoff=manifest["observation_cutoff"],
                    unit=VALUES[series][1], status="AVAILABLE" if overview else "INSUFFICIENT_DATA",
                    overview=[summary(r) for r in overview],
                    matched=[summary(r) for r in matched if r["n_intervals"] != "0"],
                    confirmation=[{k:r[k] for k in ("method", "level", "confirmation_status", "reasons")} for r in gates],
                    preview=[preview[date] for date in sorted(preview)])
