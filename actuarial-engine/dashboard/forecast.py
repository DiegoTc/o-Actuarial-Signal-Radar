"""Read-only API over allowlisted, integrity-checked forecast releases."""
import calendar
import csv
import hashlib
import io
import json
import math
from datetime import date
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
V3 = "research/forecasting/v3/models/results/september-2026"
V1 = "research/forecasting/results/2026-10-18-v1"
V2 = "research/forecasting/robustness/results/2026-10-18-v2"
MONITOR = "research/forecasting/monitoring/results/2026-10-18-retained-oct03-r2"
RELEASES = {
    V3: ("6d76801540a0894b65fa2c319f704b454a8de8549c709fcdb5427d8919565d11", "output_sha256", (
        "experimental_observations.csv", "direct_market_forecasts.csv", "forecasts_by_institution.csv",
        "metrics_selected_models.csv", "coverage_and_volatility.csv", "model_selection.csv",
        "hierarchy_comparison_matched.csv", "hierarchy_coverage_and_exclusions.csv",
    )),
    V1: ("4fa2bba9eb327f8768a3f8f5a43af4bf4a9d8afd48a9dc5be8888ff745071353", "artifact_sha256", (
        "all_model_forecasts.csv", "training_series.csv", "model_comparison.csv",
    )),
    V2: ("f408f17cdde4293138f29e290d494ff5b87138a831d370a2867cfe6fcec3b5ae", "artifact_sha256", (
        "comparison.csv", "METHODOLOGY.md",
    )),
    MONITOR: ("178bd326040f16d3f8e894f9d85add31d825a6df212f57e01db4cb86581f9726", "artifact_sha256", (
        "forecast_monitoring.csv",
    )),
}
V1_METHOD = "research/forecasting/METHODOLOGY.md"
V1_METHOD_SHA = "4c6573b888e1cc47ce14f5bca24314801797edf2595533e51ff3d334515223e4"
ROUTES = frozenset({
    "/api/forecast/v3/metadata", "/api/forecast/v3/market", "/api/forecast/v3/institutions",
    "/api/forecast/v3/institution", "/api/forecast/v3/comparison", "/api/forecast/legacy",
})
VALUES = {"Nacional": ("national_monthly", "HNL"), "Extranjera": ("foreign_monthly", "CNBS_PUBLISHED_UNIT_UNVERIFIED"),
          "Combinado": ("paired_provisional", "PROVISIONAL_HNL_EQUIVALENT")}
SCENARIOS = ("reporting_cutoff", "lag_aware")
METHODS = ("top_down", "bottom_up", "reconciled")
MARKET = "MERCADO"


class ForecastArtifactError(ValueError):
    """Missing, corrupted or incompatible frozen release."""


class ForecastQueryError(ValueError):
    """Unsupported endpoint parameters."""


class ForecastInstitutionNotFound(KeyError):
    """Institution code absent from the frozen catalogue."""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def deployment_files():
    return {V1_METHOD, *(f"{root}/{name}" for root, (_, _, names) in RELEASES.items()
                         for name in ("manifest.json", *names))}


def checked(path, digest):
    data = path.read_bytes()
    if sha(data) != digest:
        raise ForecastArtifactError("Forecast checksum mismatch")
    return data


def csv_rows(raw):
    stream = io.StringIO(raw.decode("utf-8-sig"), newline="")
    reader = csv.DictReader(stream, strict=True)
    columns = reader.fieldnames
    if not columns or not all(columns) or len(columns) != len(set(columns)):
        raise ForecastArtifactError("Invalid forecast CSV columns")
    rows = list(reader)
    if not rows or any(None in row or None in row.values() for row in rows):
        raise ForecastArtifactError("Invalid forecast CSV records")
    return rows


def signature(paths):
    return tuple((stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
                 for stat in (path.stat() for path in paths))


@lru_cache(maxsize=8)
def _release(root, folder, _signature):
    directory = root / folder
    digest, hash_key, names = RELEASES[folder]
    manifest = json.loads(checked(directory / "manifest.json", digest))
    artifacts = {}
    for name in names:
        raw = checked(directory / name, manifest[hash_key][name])
        artifacts[name] = csv_rows(raw) if name.endswith(".csv") else raw.decode("utf-8")
        expected = manifest.get("row_counts", {}).get(name)
        if expected is not None and len(artifacts[name]) != expected:
            raise ForecastArtifactError("Forecast CSV count mismatch")
    return manifest, artifacts


def release(root, folder):
    directory = root / folder
    paths = [directory / name for name in ("manifest.json", *RELEASES[folder][2])]
    try:
        return _release(root, folder, signature(paths))
    except (OSError, KeyError, ValueError, TypeError, csv.Error) as exc:
        raise ForecastArtifactError("Frozen forecast artifacts are unavailable") from exc


def verify_bundle(root=ROOT):
    for folder in RELEASES:
        release(root, folder)
    checked(root / V1_METHOD, V1_METHOD_SHA)


def number(row, key, cast=float):
    raw = row[key]
    if raw == "":
        return None
    value = cast(raw)
    if not math.isfinite(value):
        raise ForecastArtifactError("Invalid forecast number")
    return value


def month_end(raw):
    value = date.fromisoformat(raw)
    if value.isoformat() != raw or value.day != calendar.monthrange(value.year, value.month)[1]:
        raise ForecastArtifactError("Invalid forecast month-end")
    return raw


def list_field(row, key):
    return row[key].split(";") if row[key] else []


def intervals(row, suffix=""):
    bands = {}
    for level in (80, 95):
        lower, upper = (number(row, f"{edge}_{level}{suffix}") for edge in ("lower", "upper"))
        if (lower is None) != (upper is None) or lower is not None and lower > upper:
            raise ForecastArtifactError("Invalid forecast interval")
        bands[str(level)] = [lower, upper] if lower is not None else None
    if bands["80"] and bands["95"] and not (bands["95"][0] <= bands["80"][0] <= bands["80"][1] <= bands["95"][1]):
        raise ForecastArtifactError("Invalid forecast interval nesting")
    return bands


def metrics(row):
    if row is None:
        return None
    return {**{k: number(row, k, int) for k in ("n", "origins", "unique_targets", "interval_n_80", "interval_n_95")},
            **{k: number(row, k) for k in ("mae", "rmse", "wape_pct", "bias", "absolute_bias", "bias_pct", "coverage_80", "coverage_95")},
            **{k: month_end(row[k]) if row[k] else None for k in ("first_target", "last_target")}}


def options(query, allowed):
    if set(query) - set(allowed) or any(len(v) != 1 or not v[0] for v in query.values()):
        raise ForecastQueryError("Invalid forecast query")
    return {key: value[0] for key, value in query.items()}


class Forecast:
    def __init__(self, root=ROOT):
        self.root = Path(root)

    def get(self, path, query):
        if path == "/api/forecast/legacy":
            return legacy(self.root, options(query, ("model", "scenario")))
        action = path.rsplit("/", 1)[-1]
        q = options(query, ("series", "scenario", "code") if action == "institution" else
                    ("series", "scenario") if action in ("market", "comparison") else ())
        series, scenario = q.get("series", "Nacional"), q.get("scenario", SCENARIOS[0])
        if series not in VALUES or scenario not in SCENARIOS:
            raise ForecastQueryError("Unsupported forecast series or scenario")
        manifest, files = release(self.root, V3)
        if action == "metadata":
            return self.metadata(manifest, files)
        catalog = self.catalog(files)
        if action == "institutions":
            return {"schema_version": 1, "institutions": catalog}
        if action == "comparison":
            return self.comparison(files, series, scenario)
        code = q.get("code") if action == "institution" else MARKET
        if code is None:
            raise ForecastQueryError("Institution code required")
        if action == "institution" and not any(x["code"] == code for x in catalog):
            raise ForecastInstitutionNotFound(code)
        return self.series(manifest, files, series, scenario, code)

    @staticmethod
    def metadata(manifest, files):
        snapshot = manifest["phase1_snapshot"]
        dates = sorted({month_end(r["target"]) for r in files["direct_market_forecasts.csv"]})
        return dict(schema_version=1, experiment=manifest["experiment"], execution=manifest["execution_local"],
                    observation_cutoff=month_end(manifest["cutoff"]), targets=dates,
                    snapshot={k: snapshot[k] for k in ("snapshot_id", "sha256", "download_timestamp")},
                    currencies=[dict(series=k, unit=v[1]) for k, v in VALUES.items()], scenarios=SCENARIOS,
                    validation_status="EXPLORATORY_RETAINED_VINTAGE",
                    warnings=["POINT_IN_TIME_NOT_VALIDATED", "INTERVALS_EXPLORATORY", "REPORTING_PANEL_NOT_LEGAL_ROSTER",
                              "FOREIGN_UNIT_UNVERIFIED", "COMBINED_SERIES_PROVISIONAL"])

    @staticmethod
    def catalog(files):
        return [dict(code=row["code"], name=row["institution_name"], first=row["first_date"], last=row["last_date"])
                for row in files["coverage_and_volatility.csv"] if row["series"] == "Nacional" and row["code"] != MARKET]

    @staticmethod
    def series(manifest, files, series, scenario, code):
        field, unit = VALUES[series]
        market = code == MARKET
        def selected(row):
            return (row["series"], row["scenario"], row["code"]) == (series, scenario, code)

        history = []
        for row in files["experimental_observations.csv"]:
            if row["institution_code"] != code:
                continue
            item = dict(date=month_end(row["report_date"]), value=number(row, field),
                        quality_flags=list_field(row, "quality_flags"), name=row["institution_name"] or None)
            if market:
                sides = ("national", "foreign") if series == "Combinado" else (
                    "national" if series == "Nacional" else "foreign",)
                item["coverage"] = {side: {k: list_field(row, f"{side}_{k}")
                                           for k in ("reporters", "contributors", "missing_since_prior")} for side in sides}
            history.append(item)
        profile = next(r for r in files["coverage_and_volatility.csv"] if (r["series"], r["code"]) == (series, code))
        candidates = files["direct_market_forecasts.csv" if market else "forecasts_by_institution.csv"]
        forecast = [dict(date=month_end(r["target"]), value=number(r, "point"), model=r["model"],
                         interval=intervals(r), interval_status=r["interval_status"], status=r["forecast_status"],
                         timing=r["execution_target_relation"], horizon=number(r, "horizon", int),
                         simulated_availability=r["target_simulated_availability"], calibration_n=number(r, "calibration_n", int))
                    for r in candidates if selected(r)]
        origin = next(r for r in candidates if selected(r))
        evaluation = next((r for r in files["metrics_selected_models.csv"] if selected(r) and r["phase"] == "evaluation"), None)
        choice = next(r for r in files["model_selection.csv"] if selected(r) and r["selected"] == "True")
        latest = max((r["date"] for r in history if r["value"] is not None), default=None)
        fit_available = any(row["value"] is not None for row in forecast)
        return dict(schema_version=1, series=series, unit=unit, scenario=scenario, code=code,
                    name=profile["institution_name"], scope=origin["forecast_scope"],
                    cutoff=manifest["cutoff"], last_observed=latest, execution=manifest["execution_local"],
                    training_cutoff=month_end(origin["latest_allowed_observation"]),
                    training_start=month_end(origin["training_start"]) if origin["training_start"] else None,
                    training_n=number(origin, "training_n", int), training_gaps=number(origin, "training_gap_months", int),
                    eligible=fit_available, model=choice["model"] if fit_available else None,
                    eligibility_status="AVAILABLE" if fit_available else origin["forecast_status"],
                    selection_status=choice["selection_status"], roster=list_field(origin, "roster"),
                    profile={**{k: number(profile, k, int) for k in ("observed_n", "unavailable_n", "negative_n")},
                             "first_date": profile["first_date"], "last_date": profile["last_date"],
                             "names": profile["names"].split(" | ") if profile["names"] else []},
                    evaluation=metrics(evaluation), history=sorted(history, key=lambda r: r["date"]),
                    forecasts=sorted(forecast, key=lambda r: r["date"]))

    @staticmethod
    def comparison(files, series, scenario):
        def relevant(row, phase):
            return (row["series"], row["scenario"], row["phase"]) == (series, scenario, phase)
        rows = {r["method"]: r for r in files["hierarchy_comparison_matched.csv"]
                if relevant(r, "evaluation") and r["code"] == MARKET}
        footprint = ("n", "origins", "unique_targets", "first_target", "last_target")
        ok = set(rows) == set(METHODS) and all(
            tuple(rows[method][f] for f in footprint) == tuple(rows[METHODS[0]][f] for f in footprint)
            for method in METHODS) and number(rows[METHODS[0]], "n", int) > 0
        missing = sorted({leaf for r in files["hierarchy_coverage_and_exclusions.csv"]
                          if relevant(r, "future") and r["method"] == "bottom_up"
                          for leaf in list_field(r, "missing_leaves")})
        return dict(schema_version=1, scenario=scenario, series=series, unit=VALUES[series][1],
                    status="MATCHED_EVALUATION" if ok else "INSUFFICIENT_INSTITUTIONAL_COVERAGE", missing_leaves=missing,
                    methods=[dict(method=k, **metrics(rows[k])) for k in METHODS] if ok else [])


def legacy(root, query):
    manifest, files = release(root, V1)
    _, v2 = release(root, V2)
    _, monitoring = release(root, MONITOR)
    model = query.get("model", manifest["selected_model"])
    scenario = query.get("scenario", SCENARIOS[0])
    forecasts = files["all_model_forecasts.csv"]
    models = list(dict.fromkeys(r["model"] for r in forecasts))
    if model not in models or scenario not in SCENARIOS:
        raise ForecastQueryError("Unsupported original forecast model or scenario")
    selected = [r for r in forecasts if (r["model"], r["timing"]) == (model, scenario)]
    archive = {r["report_date"]: r for r in monitoring["forecast_monitoring.csv"]}
    return dict(schema_version=1, unit="HNL", scenario=scenario, model=model,
                recommended_model=manifest["selected_model"], models=models,
                cutoff=selected[0]["origin_report_cutoff"], training_cutoff=selected[0]["training_cutoff"],
                execution=manifest["execution_completed_utc"],
                history=[dict(date=month_end(r["report_date"]), value=number(r, "value"))
                         for r in files["training_series.csv"]],
                forecasts=[dict(date=month_end(r["report_date"]), value=number(r, "point_forecast_HNL"),
                                interval=intervals(r, "_HNL"), observed=number(archive[r["report_date"]], "observed_value_HNL"),
                                timing=archive[r["report_date"]]["target_timing_category"])
                           for r in selected],
                method_v1=checked(root / V1_METHOD, V1_METHOD_SHA).decode("utf-8"), method_v2=v2["METHODOLOGY.md"],
                comparison_v1=[dict(model=r["model"], split=r["split"], n=number(r, "n", int), mae=number(r, "MAE_HNL"))
                               for r in files["model_comparison.csv"] if r["timing"] == scenario],
                comparison_v2=[dict(model=r["candidate"], n=number(r, "n", int), mae=number(r, "MAE_HNL"))
                               for r in v2["comparison.csv"]])
