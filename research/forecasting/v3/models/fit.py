"""Adapt the frozen four model specifications for origin-pinned V3 inputs."""
import json
import math
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX

from research.forecasting.audit import add_months
from research.forecasting.robustness.core import innovations, month_index, seasonal_effect, trend
from research.forecasting.v3.models.inputs import (
    CUTOFF, MARKET, PROTOCOL, ROOT, SCENARIOS, availability_date, eligible_end, month_ends, phase, prefix,
)

SPEC = json.loads((ROOT / PROTOCOL["model_specifications_source"]).read_text())
MODELS = SPEC["models"]
HORIZON = PROTOCOL["horizon"]
MIN_HISTORY = PROTOCOL["minimum_history"]
SCALE = 1e6
TREND_SPEC = {"window": 12, "trend_method": "rolling_median", "seasonal_method": "median", "lookback": 6}
TREND_CONFIG = {"minimum_trend_fraction": 0.75, "minimum_seasonal_history": 2}


def fit(model, rows, targets):
    by_date = {month: float(value) for month, value in rows if value is not None}
    if model == "seasonal_naive":
        return [by_date.get(add_months(target, -12)) for target in targets], []
    if model == "trend_seasonality":
        history = [dict(report_date=month, value=value, availability_date=availability_date(month))
                   for month, value in by_date.items()]
        residuals = innovations(history, TREND_SPEC, TREND_CONFIG)
        floor = month_index(rows[-1][0]) - 11
        recent = [r for r in history if month_index(r["report_date"]) >= floor]
        if len(recent) < 9:
            raise ValueError("INSUFFICIENT_TERMINAL_TREND")
        points = []
        for target in targets:
            try:
                season, _, _ = seasonal_effect(residuals, target, TREND_SPEC, TREND_CONFIG)
                points.append(trend(recent, target, TREND_SPEC["trend_method"]) + season)
            except ValueError:
                points.append(None)
        return points, []
    y = np.array([np.nan if x is None else float(x) / SCALE for _, x in rows])
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        if model == "holt_winters":
            if np.isnan(y).any():
                raise ValueError("HOLT_WINTERS_REQUIRES_CONTIGUOUS_HISTORY")
            result = ExponentialSmoothing(y, **SPEC["holt_winters"], initialization_method="estimated", use_boxcox=False).fit(
                optimized=True, remove_bias=False, method="L-BFGS-B", minimize_kwargs={"options": {"maxiter": 2000}})
            if not result.mle_retvals.get("success", False):
                raise ValueError("HOLT_WINTERS_NONCONVERGENCE")
            points = result.forecast(len(targets))
        elif model == "sarima":
            settings = SPEC["sarima"]
            result = SARIMAX(y, order=tuple(settings["order"]), seasonal_order=tuple(settings["seasonal_order"]),
                             trend=settings["trend"], enforce_stationarity=True, enforce_invertibility=True).fit(
                disp=False, maxiter=settings["maxiter"])
            if not result.mle_retvals.get("converged", False):
                raise ValueError("SARIMA_NONCONVERGENCE")
            points = result.forecast(len(targets))
        else:
            raise ValueError(f"Unknown model {model}")
    if not np.isfinite(points).all():
        raise ValueError("NONFINITE_FORECAST")
    return [float(p) * SCALE for p in points], sorted({str(w.message) for w in caught})


def training(values, code, end, model):
    gaps = code == MARKET and model != "holt_winters"
    return prefix(values, end, allow_gaps=gaps)


def forecast_one(task):
    kind, code, values = task
    cached = {}
    predictions, failures, diagnostic = [], [], []
    first_origin = PROTOCOL["first_decision_origin"]
    for origin in month_ends(first_origin, CUTOFF):
        for scenario in SCENARIOS:
            end = eligible_end(origin, scenario)
            targets = [(h, add_months(origin, h)) for h in range(1, HORIZON + 1)]
            future = origin == CUTOFF
            targets = [(h, t) for h, t in targets if future or phase(t)]
            if not targets:
                continue
            feature_date = availability_date(end)
            for model in MODELS:
                rows = training(values, code, end, model)
                n = sum(value is not None for _, value in rows)
                common = dict(series=kind, code=code, scenario=scenario, origin=origin, model=model,
                              latest_allowed_observation=end, latest_training_simulated_availability=feature_date,
                              training_start=rows[0][0] if rows else None, training_n=n,
                              training_gap_months=len(rows) - n)
                if n < MIN_HISTORY:
                    failures.append(dict(common, status=("TRAINING_CUTOFF_MISSING_OR_BLOCKED" if not rows
                                                         else "INSUFFICIENT_DATA"), detail=""))
                    continue
                # Fitting is a function of the eligible prefix only. Share the
                # result across scenarios that reach the same observation end.
                fit_key = (end, model)
                if fit_key not in cached:
                    generated = list(month_ends(add_months(end, 1), add_months(end, HORIZON + 3)))
                    try:
                        values_out, warnings_out = fit(model, rows, generated)
                        cached[fit_key] = (dict(zip(generated, values_out)), warnings_out, None)
                    except (ValueError, RuntimeError, np.linalg.LinAlgError, FloatingPointError, OverflowError, ZeroDivisionError) as exc:
                        cached[fit_key] = ({}, [], str(exc))
                points, notices, error = cached[fit_key]
                if error is not None:
                    failures.append(dict(common, status="MODEL_FIT_FAILED", detail=error))
                    continue
                if notices:
                    diagnostic.append(dict(common, warnings=" | ".join(notices)))
                for h, target in targets:
                    estimate = points.get(target)
                    if estimate is None or not math.isfinite(estimate):
                        failures.append(dict(common, status="TARGET_MODEL_INPUT_UNAVAILABLE", detail=target))
                        continue
                    actual = values.get(target)
                    predictions.append(dict(
                        common, target=target, horizon=h, steps_from_training=month_index(target) - month_index(end),
                        phase="future" if future else phase(target), target_simulated_availability=availability_date(target),
                        point=estimate, actual=float(actual) if actual is not None else None,
                        actual_status=("OBSERVED" if actual is not None else
                                       "AFTER_SNAPSHOT_CUTOFF" if target > CUTOFF else "MISSING_OR_BLOCKED"),
                    ))
    return predictions, failures, diagnostic


def fit_all(series, workers):
    tasks = [(kind, code, values) for kind, panel in series.items() for code, values in sorted(panel.items())]
    if workers == 1:
        return list(map(forecast_one, tasks))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(forecast_one, tasks))
